import { describe, expect, it } from "vitest";
import { applyWatchEvents, buildSnapshot, parseEvents, type WatchEvent } from "@/lib/watchEvents";
import type { Workout } from "@/lib/balans";
import { setRows } from "@/lib/progress";
import fixture from "../../ios/App/AequivWatch/Fixtures/snapshot.json";

const workout = (): Workout => ({
  id: "w1",
  date: "2026-12-26",
  title: "Överkropp",
  kind: "styrka",
  durationMin: 45,
  status: "planerat",
  exercises: [
    {
      name: "Bänkpress",
      restSec: 90,
      done: false,
      log: [
        { reps: 10, kg: 40, done: true, type: "warmup" },
        { reps: 8, kg: 62.5, done: false },
      ],
    },
    { name: "Plankan", sets: 2, timeSec: 40, restSec: 45, done: false },
  ],
});

const set = (o: Partial<Extract<WatchEvent, { type: "set" }>> = {}): WatchEvent => ({
  seq: 10,
  workoutId: "w1",
  type: "set",
  exercise: 0,
  name: "Bänkpress",
  set: 1,
  reps: 9,
  kg: 65,
  done: true,
  ...o,
});
const apply = (events: WatchEvent[], w = workout()) => applyWatchEvents([w], events, 1000)[0]!;
const row = (w: Workout, e: number, s: number) => setRows(w.exercises[e]!)[s];

describe("applyWatchEvents", () => {
  it("logs the set with the values from the watch", () => {
    const w = apply([set()]);
    expect(row(w, 0, 1)).toMatchObject({ reps: 9, kg: 65, done: true });
    expect(w.exercises[0]!.done).toBe(true);
    expect(w.watchSeq).toBe(10);
    expect(w.updatedAt).toBe(1000);
  });

  it("gives the same result when a change arrives twice", () => {
    const once = apply([set()]);
    expect(applyWatchEvents([once], [set()], 2000)[0]).toBe(once);
  });

  it("does not tick a set again that was unticked on the phone after the watch change", () => {
    const w = apply([set()]);
    const unticked: Workout = {
      ...w,
      exercises: w.exercises.map((e, i) =>
        i === 0 ? { ...e, log: setRows(e).map((r) => ({ ...r, done: false })) } : e,
      ),
    };
    expect(row(apply([set()], unticked), 0, 1)!.done).toBe(false);
  });

  it("applies changes in number order", () => {
    const w = apply([set({ seq: 12, done: false, reps: 7 }), set({ seq: 11 })]);
    expect(row(w, 0, 1)).toMatchObject({ reps: 7, done: false });
  });

  it("finds the exercise by name when its place has changed", () => {
    const w = apply([set({ exercise: 1 })]);
    expect(row(w, 0, 1)!.done).toBe(true);
    expect(w.exercises[1]!.done).toBe(false);
  });

  it("adds an exercise that no longer exists instead of losing the set", () => {
    const w = apply([set({ name: "Hantelpress", set: 0 })]);
    expect(w.exercises).toHaveLength(3);
    expect(w.exercises[2]).toMatchObject({ name: "Hantelpress", done: true });
    expect(row(w, 2, 0)).toMatchObject({ reps: 9, kg: 65, done: true });
  });

  it("puts back a set that was removed on the phone", () => {
    const w = apply([set({ set: 3 })]);
    expect(setRows(w.exercises[0]!)).toHaveLength(4);
    expect(row(w, 0, 2)!.done).toBe(false);
    expect(row(w, 0, 3)!.done).toBe(true);
  });

  it("logs timed sets without touching reps", () => {
    const w = apply([
      set({ exercise: 1, name: "Plankan", set: 0, reps: undefined, kg: undefined, timeSec: 50 }),
    ]);
    expect(row(w, 1, 0)).toMatchObject({ timeSec: 50, done: true });
    expect(row(w, 1, 0)!.reps).toBeUndefined();
  });

  it("finishes the workout with the real duration, but leaves a finished one alone", () => {
    const end: WatchEvent = { seq: 20, workoutId: "w1", type: "finish", minutes: 52 };
    expect(apply([end])).toMatchObject({ status: "klart", durationMin: 52 });
    expect(apply([end], { ...workout(), status: "klart" }).durationMin).toBe(45);
  });

  it("leaves other workouts alone", () => {
    const list = [workout()];
    expect(applyWatchEvents(list, [set({ workoutId: "okänt" })], 1000)[0]).toBe(list[0]);
  });
});

describe("parseEvents", () => {
  it("keeps valid changes in number order and drops broken ones", () => {
    const raw = [
      JSON.stringify(set({ seq: 5 })),
      "{trasig",
      JSON.stringify(set({ seq: 4 })),
      JSON.stringify(set({ seq: 6, reps: -1 })),
      JSON.stringify(set({ seq: 7, set: 50 })),
      JSON.stringify({ ...set({ seq: 8 }), kg: "tung" }),
      JSON.stringify({ seq: 9, workoutId: "w1", type: "okänd" }),
    ];
    expect(parseEvents(raw).map((e) => e.seq)).toEqual([4, 5]);
  });
});

it("reads a skipped rest sent without a time", () => {
  const raw = JSON.stringify({ seq: 1, workoutId: "w1", type: "rest", exercise: 0 });
  expect(parseEvents([raw])[0]).toMatchObject({ type: "rest", endsAt: null });
});

describe("buildSnapshot", () => {
  it("matches the fixture the watch app is tested against", () => {
    const snap = buildSnapshot(workout(), {
      rev: 7,
      ack: 3,
      startId: 5,
      pro: false,
      rest: { exercise: 0, endsAt: 1000 },
    });
    expect(JSON.parse(JSON.stringify(snap))).toEqual(fixture);
  });
});
