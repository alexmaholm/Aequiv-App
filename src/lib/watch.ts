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

/** The workout running on the watch. PRO is decided at the start and kept for the whole workout. */
interface Session {
  workoutId: string;
  pro: boolean;
}

let started = false;
let draining: Promise<void> | null = null;
let drainAgain = false;
let applying = false;
let lastSent: Workout | null = null;
let rev = 0;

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

function snapshotJson(w: Workout, pro: boolean): string {
  rev = Math.max(Date.now(), rev + 1);
  const rest = getActiveRest();
  return JSON.stringify(
    buildSnapshot(w, {
      rev,
      ack: Number(localStorage.getItem(ACK_KEY) ?? 0),
      pro,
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
    if (lastSent) void bridge.send({ json: snapshotJson({ ...lastSent, status: "klart" }, false) });
    writeSession(null);
    return;
  }
  if (w === lastSent && !force) return;
  lastSent = w;
  void bridge.send({ json: snapshotJson(w, session.pro) }).catch(report("Kunde inte skicka"));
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
  applying = true;
  try {
    const saved = update((s) => ({
      ...s,
      workouts: applyWatchEvents(s.workouts, events, Date.now()),
    }));
    // Not saved: the changes stay with the native side and are tried again next time.
    if (!saved) return;
    localStorage.setItem(ACK_KEY, String(last));
    await bridge.ack({ seq: last });
    applyRest(events);
  } finally {
    applying = false;
  }
  const stopped = events.some((e) => e.type === "stop" && e.workoutId === readSession()?.workoutId);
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
    if (document.visibilityState === "visible") void drainWatch();
  });
  subscribeState(() => sendWorkout());
  subscribeRest((source) => {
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
  void drainWatch();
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
  writeSession({ workoutId: w.id, pro });
  lastSent = w;
  await bridge.start({ json: snapshotJson(w, pro), kind: w.kind, pro });
}
