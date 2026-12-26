import { Capacitor, registerPlugin, type PluginListenerHandle } from "@capacitor/core";
import { getState, subscribeState, update, type Workout } from "@/lib/balans";
import { getActiveRest, setActiveRest, subscribeRest } from "@/lib/rest";
import { isPro } from "@/lib/tiers";
import { applyWatchEvents, buildSnapshot, parseEvents, type WatchEvent } from "@/lib/watchEvents";

/**
 * Apple Watch as a remote control for the workout open on the phone. The phone owns the workout.
 *
 * iOS pauses this code while the phone is locked, so the native side (ios/App/App/WatchLink.swift)
 * stores what the watch sends. It is read here when the app wakes, and removed there only after the
 * workout has been saved.
 */

interface WatchBridge {
  status(): Promise<{ available: boolean }>;
  start(o: { json: string; kind: Workout["kind"]; pro: boolean }): Promise<void>;
  send(o: { json: string }): Promise<void>;
  /** `last` is the highest number stored, also counting changes that cannot be read. */
  pending(): Promise<{ events: string[]; last: number }>;
  ack(o: { seq: number }): Promise<void>;
  /** `onWatch`: the workout also runs on the watch, which then gives the signal if it is connected. */
  scheduleRest(o: { endsAt: number; onWatch: boolean }): Promise<void>;
  cancelRest(): Promise<void>;
  addListener(name: "events", cb: () => void): Promise<PluginListenerHandle>;
}

const bridge = registerPlugin<WatchBridge>("WatchBridge");
const isSupported = () =>
  Capacitor.getPlatform() === "ios" && Capacitor.isPluginAvailable("WatchBridge");

const SESSION_KEY = "aequiv:watch";
const ACK_KEY = "aequiv:watch-ack";
const REV_KEY = "aequiv:watch-rev";
/** The web view writes storage to disk a moment after it is set. The native copy is kept until then. */
const ACK_DELAY_MS = 3000;
/** How long sets wait for a workout that is missing here, e.g. until the user signs in after a reinstall. */
const HOLD_MS = 7 * 24 * 60 * 60 * 1000;

/** The workout running on the watch. PRO is decided at the start and kept for the whole workout. */
interface Session {
  workoutId: string;
  pro: boolean;
  startId: number;
}

let started = false;
let draining: Promise<void> | null = null;
let drainAgain = false;
let applying = false;
let lastSent: Workout | null = null;
/** Highest number read from the native side. */
let seen = 0;
let held = new Set<string>();

function readSession(): Session | null {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY) ?? "null") as Session | null;
  } catch {
    return null;
  }
}
function writeSession(s: Session | null): void {
  if (s) localStorage.setItem(SESSION_KEY, JSON.stringify(s));
  else localStorage.removeItem(SESSION_KEY);
}

const report = (what: string) => (error: unknown) => console.warn(`[watch] ${what}`, error);

const stored = (key: string) => Number(localStorage.getItem(key) ?? 0);
let rev = 0;

function snapshotJson(w: Workout, session: Session): string {
  // Stored, because the watch ignores lower numbers even if the phone's clock is set back.
  rev = Math.max(Date.now(), rev + 1, stored(REV_KEY) + 1);
  try {
    localStorage.setItem(REV_KEY, String(rev));
  } catch {
    // Storage full: the number still rises while the app is open.
  }
  const rest = getActiveRest();
  return JSON.stringify(
    buildSnapshot(w, {
      rev,
      ack: stored(ACK_KEY),
      startId: session.startId,
      pro: session.pro,
      rest:
        rest && rest.workoutId === w.id && rest.endsAt > Date.now()
          ? { exercise: rest.exercise, endsAt: rest.endsAt }
          : null,
    }),
  );
}

function sendWorkout(force = false): void {
  if (applying) return;
  const session = readSession();
  if (!session) return;
  const w = getState().workouts.find((x) => x.id === session.workoutId);
  if (!w) {
    // The data was cleared: end the workout on the watch as well.
    if (lastSent)
      void bridge.send({ json: snapshotJson({ ...lastSent, status: "klart" }, session) });
    writeSession(null);
    return;
  }
  if (w === lastSent && !force) return;
  lastSent = w;
  void bridge.send({ json: snapshotJson(w, session) }).catch(report("Kunde inte skicka"));
  if (w.status === "klart") writeSession(null);
}

function applyRest(events: WatchEvent[]): void {
  const last = events.filter((e) => e.type === "rest" || e.type === "finish").at(-1);
  if (!last) return;
  if (last.type === "rest" && last.endsAt !== null && last.endsAt > Date.now())
    setActiveRest(
      { workoutId: last.workoutId, exercise: last.exercise, endsAt: last.endsAt },
      "watch",
    );
  else if (getActiveRest()?.workoutId === last.workoutId) setActiveRest(null, "watch");
}

async function drainOnce(): Promise<void> {
  const { events: raw, last } = await bridge.pending();
  if (raw.length === 0) return;
  const events = parseEvents(raw);
  const known = new Set(getState().workouts.map((w) => w.id));
  const waiting = events.filter((e) => !known.has(e.workoutId) && e.seq > Date.now() - HOLD_MS);
  held = new Set(waiting.map((e) => e.workoutId));
  // Numbers are confirmed up to a limit, so everything after a waiting change waits with it.
  const done = waiting.length > 0 ? waiting[0]!.seq - 1 : last;
  applying = true;
  try {
    const saved = update((s) => ({
      ...s,
      workouts: applyWatchEvents(s.workouts, events, Date.now()),
    }));
    // Not saved: the changes stay with the native side and are tried again next time.
    if (!saved) return;
    localStorage.setItem(ACK_KEY, String(Math.max(done, stored(ACK_KEY))));
    setTimeout(
      () => void bridge.ack({ seq: done }).catch(report("Kunde inte bekräfta")),
      ACK_DELAY_MS,
    );
    applyRest(events.filter((e) => e.seq > seen));
    seen = Math.max(seen, last);
  } finally {
    applying = false;
  }
  const session = readSession();
  const stopped = events.some(
    (e) => e.type === "stop" && e.workoutId === session?.workoutId && e.startId === session.startId,
  );
  if (stopped) writeSession(null);
  sendWorkout(true);
}

/** Reads what the watch has sent and saves it. Runs one at a time. */
export function drainWatch(): Promise<void> {
  if (draining) {
    drainAgain = true;
    return draining;
  }
  draining = (async () => {
    do {
      drainAgain = false;
      await drainOnce();
    } while (drainAgain);
  })()
    .catch(report("Kunde inte läsa klockans ändringar"))
    .finally(() => {
      draining = null;
    });
  return draining;
}

export function startWatch(): void {
  if (started || !isSupported()) return;
  started = true;
  void bridge.addListener("events", () => void drainWatch());
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") void drainWatch().then(() => sendWorkout(true));
  });
  subscribeState(() => {
    sendWorkout();
    if (!applying && getState().workouts.some((w) => held.has(w.id))) void drainWatch();
  });
  subscribeRest((source) => {
    if (source === "expired") return;
    const rest = getActiveRest();
    const call =
      rest && source === "phone"
        ? bridge.scheduleRest({
            endsAt: rest.endsAt,
            onWatch: readSession()?.workoutId === rest.workoutId,
          })
        : bridge.cancelRest();
    void call.catch(report("Kunde inte ändra vilonotisen"));
    sendWorkout(true);
  });
  void drainWatch().then(() => sendWorkout(true));
}

/** True when a paired Apple Watch has Aequiv installed. */
export async function watchAvailable(): Promise<boolean> {
  if (!isSupported()) return false;
  try {
    return (await bridge.status()).available;
  } catch {
    return false;
  }
}

/** Sends the workout to the watch and opens the watch app. Throws if the watch app could not be opened. */
export async function startOnWatch(w: Workout): Promise<void> {
  const pro = isPro(getState());
  const startId = Math.max(Date.now(), (readSession()?.startId ?? 0) + 1);
  const session = { workoutId: w.id, pro, startId };
  writeSession(session);
  lastSent = w;
  await bridge.start({ json: snapshotJson(w, session), kind: w.kind, pro });
}
