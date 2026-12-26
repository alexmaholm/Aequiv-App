import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Workout } from "@/lib/balans";
import type { WatchSnapshot } from "@/lib/watchEvents";

const native = vi.hoisted(() => ({
  queue: [] as { seq: number; json: string }[],
  sent: [] as string[],
  onEvents: () => {},
  status: vi.fn(async () => ({ available: true })),
  start: vi.fn(async (_: { json: string }) => {}),
  scheduleRest: vi.fn(async () => {}),
  cancelRest: vi.fn(async () => {}),
}));

vi.mock("@capacitor/core", () => ({
  Capacitor: {
    getPlatform: () => "ios",
    isPluginAvailable: () => true,
    isNativePlatform: () => true,
  },
  registerPlugin: () => ({
    status: native.status,
    start: native.start,
    scheduleRest: native.scheduleRest,
    cancelRest: native.cancelRest,
    send: async ({ json }: { json: string }) => void native.sent.push(json),
    pending: async () => ({
      events: native.queue.map((e) => e.json),
      last: native.queue.at(-1)?.seq ?? 0,
    }),
    ack: async ({ seq }: { seq: number }) => {
      native.queue = native.queue.filter((e) => e.seq > seq);
    },
    addListener: async (_: string, cb: () => void) => {
      native.onEvents = cb;
    },
  }),
}));

const workout: Workout = {
  id: "w1",
  date: "2026-12-26",
  title: "Pass",
  kind: "styrka",
  durationMin: 45,
  status: "planerat",
  exercises: [{ name: "Knäböj", sets: 2, reps: 5, weightKg: 100, restSec: 120, done: false }],
};
const fromWatch = (seq: number, event: object) =>
  native.queue.push({ seq, json: JSON.stringify({ seq, workoutId: "w1", ...event }) });
const doneSet = { type: "set", exercise: 0, name: "Knäböj", set: 0, reps: 5, kg: 100, done: true };
const lastStart = () => JSON.parse(native.start.mock.lastCall![0].json) as WatchSnapshot;
const lastSent = () => JSON.parse(native.sent.at(-1)!) as WatchSnapshot;

async function setup() {
  vi.resetModules();
  const balans = await import("@/lib/balans");
  const rest = await import("@/lib/rest");
  const watch = await import("@/lib/watch");
  balans.update((s) => ({ ...s, workouts: [workout] }));
  watch.startWatch();
  await watch.drainWatch();
  const current = () => balans.getState().workouts[0]!;
  return { balans, rest, watch, current };
}

/** The native copy is kept a few seconds after saving, see ACK_DELAY_MS. */
const later = () => vi.advanceTimersByTimeAsync(5000);

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  vi.restoreAllMocks();
  localStorage.clear();
  native.queue = [];
  native.sent = [];
  native.scheduleRest.mockClear();
  native.cancelRest.mockClear();
});

describe("Apple Watch bridge", () => {
  it("saves the watch's set, then confirms it and tells the watch", async () => {
    const { watch, current } = await setup();
    await watch.startOnWatch(current());
    fromWatch(10, doneSet);
    await watch.drainWatch();
    expect(current().exercises[0]!.log![0]!.done).toBe(true);
    expect(native.queue).toHaveLength(1);
    expect(lastSent().ack).toBe(10);
    await later();
    expect(native.queue).toEqual([]);
    expect(lastSent().exercises[0]!.rows[0]!.done).toBe(true);
  });

  it("never sends the set back without its confirmation", async () => {
    const { watch, current } = await setup();
    await watch.startOnWatch(current());
    fromWatch(10, doneSet);
    await watch.drainWatch();
    const early = native.sent
      .map((j) => JSON.parse(j) as WatchSnapshot)
      .filter((s) => s.exercises[0]!.rows[0]!.done && s.ack < 10);
    expect(early).toEqual([]);
  });

  it("keeps the change when the phone could not save, and saves it next time", async () => {
    const { watch, balans } = await setup();
    fromWatch(10, doneSet);
    const full = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("QuotaExceededError");
    });
    await watch.drainWatch();
    expect(native.queue).toHaveLength(1);
    full.mockRestore();
    await watch.drainWatch();
    await later();
    expect(native.queue).toEqual([]);
    const stored = JSON.parse(localStorage.getItem("balans:v1")!) as { workouts: Workout[] };
    expect(stored.workouts[0]!.exercises[0]!.log![0]!.done).toBe(true);
    expect(balans.getState().workouts[0]!.watchSeq).toBe(10);
  });

  it("sends changes made on the phone with a rising number", async () => {
    const { watch, balans, current } = await setup();
    await watch.startOnWatch(current());
    const edit = (title: string) =>
      balans.update((s) => ({ ...s, workouts: s.workouts.map((w) => ({ ...w, title })) }));
    edit("A");
    const a = lastSent();
    edit("B");
    expect(lastSent().title).toBe("B");
    expect(lastSent().rev).toBeGreaterThan(a.rev);
  });

  it("sends a finished workout once and then lets go of it", async () => {
    const { watch, balans, current } = await setup();
    await watch.startOnWatch(current());
    balans.update((s) => ({
      ...s,
      workouts: s.workouts.map((w) => ({ ...w, status: "klart" as const })),
    }));
    expect(lastSent().status).toBe("klart");
    const count = native.sent.length;
    balans.update((s) => ({ ...s, workouts: s.workouts.map((w) => ({ ...w, note: "x" })) }));
    expect(native.sent).toHaveLength(count);
  });

  it("does not send a workout that is only open on the phone", async () => {
    const { balans } = await setup();
    balans.update((s) => ({ ...s, workouts: s.workouts.map((w) => ({ ...w, title: "Ny" })) }));
    expect(native.sent).toEqual([]);
  });

  it("notifies on the phone for a rest started there, not for one started on the watch", async () => {
    const { watch, rest } = await setup();
    rest.setActiveRest(rest.restFor("w1", 0, 90));
    expect(native.scheduleRest).toHaveBeenCalledTimes(1);
    const endsAt = Date.now() + 60_000;
    fromWatch(11, { type: "rest", exercise: 0, endsAt });
    await watch.drainWatch();
    expect(rest.getActiveRest()).toEqual({ workoutId: "w1", exercise: 0, endsAt });
    expect(native.scheduleRest).toHaveBeenCalledTimes(1);
    expect(native.cancelRest).toHaveBeenCalled();
  });

  it("stops sending when the watch drops the workout, and keeps the sets", async () => {
    const { watch, balans, current } = await setup();
    await watch.startOnWatch(current());
    fromWatch(10, doneSet);
    fromWatch(11, { type: "stop", startId: lastStart().startId });
    await watch.drainWatch();
    const count = native.sent.length;
    balans.update((s) => ({ ...s, workouts: s.workouts.map((w) => ({ ...w, title: "Ny" })) }));
    expect(native.sent).toHaveLength(count);
    expect(current().exercises[0]!.log![0]!.done).toBe(true);
    expect(current().status).toBe("planerat");
  });

  it("keeps sets for a workout that is not on the phone yet, and saves them when it is", async () => {
    const { watch, balans, current } = await setup();
    const at = Date.now();
    balans.update((s) => ({ ...s, workouts: [] }));
    fromWatch(at, doneSet);
    await watch.drainWatch();
    await later();
    expect(native.queue).toHaveLength(1);
    balans.update((s) => ({ ...s, workouts: [workout] }));
    await later();
    expect(current().exercises[0]!.log![0]!.done).toBe(true);
    expect(native.queue).toEqual([]);
  });

  it("lets go of old sets for a workout that is gone", async () => {
    const { watch, balans } = await setup();
    balans.update((s) => ({ ...s, workouts: [] }));
    fromWatch(Date.now() - 8 * 24 * 60 * 60 * 1000, doneSet);
    await watch.drainWatch();
    await later();
    expect(native.queue).toEqual([]);
  });

  it("ignores a late stop from before the workout was started again", async () => {
    const { watch, balans, current } = await setup();
    await watch.startOnWatch(current());
    const first = lastStart().startId;
    await watch.startOnWatch(current());
    expect(lastStart().startId).toBeGreaterThan(first);
    fromWatch(10, { type: "stop", startId: first });
    await watch.drainWatch();
    balans.update((s) => ({ ...s, workouts: s.workouts.map((w) => ({ ...w, title: "Ny" })) }));
    expect(lastSent().title).toBe("Ny");
  });

  it("lets the notification and the watch give the signal when the rest runs out", async () => {
    const { watch, rest, current } = await setup();
    await watch.startOnWatch(current());
    rest.setActiveRest(rest.restFor("w1", 0, 90));
    const count = native.sent.length;
    rest.setActiveRest(null, "expired");
    expect(native.cancelRest).not.toHaveBeenCalled();
    expect(native.sent).toHaveLength(count);
  });

  it("does not bring back a skipped rest while the native copy is still there", async () => {
    const { watch, rest } = await setup();
    fromWatch(11, { type: "rest", exercise: 0, endsAt: Date.now() + 60_000 });
    await watch.drainWatch();
    rest.setActiveRest(null);
    await watch.drainWatch();
    expect(rest.getActiveRest()).toBeNull();
  });
});
