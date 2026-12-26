import { z } from "zod";
import { touch, type Exercise, type SetEntry, type Workout } from "@/lib/balans";
import { EXERCISES, isDumbbell } from "@/lib/exercises";
import { setLabels, setRows, withRows } from "@/lib/progress";

/**
 * Changes from the Apple Watch and the copy of the workout sent to it.
 *
 * A change says what a set is now, never "toggle", and carries a rising number. The workout remembers
 * the last number applied to it, so a change that arrives twice or late never counts twice.
 * The Swift side of this contract is ios/App/AequivWatch/WorkoutModel.swift.
 */

const MAX_SETS = 50;
const amount = z.number().nonnegative().max(100_000);
const base = { seq: z.number().int().positive(), workoutId: z.string().min(1) };
const place = z.number().int().nonnegative().max(200);

const eventSchema = z.discriminatedUnion("type", [
  z.object({
    ...base,
    type: z.literal("set"),
    exercise: place,
    name: z.string().min(1).max(200),
    set: z
      .number()
      .int()
      .nonnegative()
      .max(MAX_SETS - 1),
    reps: amount.optional(),
    timeSec: amount.optional(),
    kg: amount.optional(),
    done: z.boolean(),
  }),
  z.object({
    ...base,
    type: z.literal("rest"),
    exercise: place,
    // Swift leaves out empty values, so a skipped rest arrives without a time.
    endsAt: z.number().nonnegative().nullable().default(null),
  }),
  z.object({ ...base, type: z.literal("finish"), minutes: z.number().int().min(1).max(600) }),
  z.object({ ...base, type: z.literal("stop"), startId: z.number().int().nonnegative() }),
]);

export type WatchEvent = z.infer<typeof eventSchema>;
type SetEvent = Extract<WatchEvent, { type: "set" }>;

export interface WatchRest {
  exercise: number;
  endsAt: number;
}

export interface WatchSnapshot {
  rev: number;
  ack: number;
  /** Changes each time the user presses start, so a stop only ends the start it belongs to. */
  startId: number;
  workoutId: string;
  title: string;
  kind: Workout["kind"];
  status: Workout["status"];
  pro: boolean;
  rest: WatchRest | null;
  exercises: {
    name: string;
    restSec: number;
    timed: boolean;
    showKg: boolean;
    perHand: boolean;
    rows: {
      label: string;
      reps?: number | undefined;
      timeSec?: number | undefined;
      kg?: number | undefined;
      done: boolean;
    }[];
  }[];
}

/** Reads changes stored by the phone's native side. Broken ones are dropped, the rest sorted by number. */
export function parseEvents(raw: string[]): WatchEvent[] {
  return raw
    .flatMap((json) => {
      try {
        const parsed = eventSchema.safeParse(JSON.parse(json));
        return parsed.success ? [parsed.data] : [];
      } catch {
        return [];
      }
    })
    .sort((a, b) => a.seq - b.seq);
}

function applySet(w: Workout, ev: SetEvent): Workout {
  // Exercises have no id: trust the place when the name matches, otherwise look the name up.
  const at =
    w.exercises[ev.exercise]?.name === ev.name
      ? ev.exercise
      : w.exercises.findIndex((e) => e.name === ev.name);
  const target: Exercise =
    at >= 0
      ? w.exercises[at]!
      : { name: ev.name, restSec: 60, done: false, reps: ev.reps, timeSec: ev.timeSec, log: [] };
  const rows = setRows(target);
  const missing = Array.from({ length: Math.max(0, ev.set + 1 - rows.length) }, (): SetEntry => ({
    reps: ev.reps,
    timeSec: ev.timeSec,
    kg: ev.kg,
    done: false,
  }));
  const next = withRows(
    target,
    [...rows, ...missing].map((r, i) =>
      i === ev.set
        ? {
            ...r,
            reps: ev.reps ?? r.reps,
            timeSec: ev.timeSec ?? r.timeSec,
            kg: ev.kg ?? r.kg,
            done: ev.done,
          }
        : r,
    ),
  );
  return {
    ...w,
    exercises: at >= 0 ? w.exercises.map((e, i) => (i === at ? next : e)) : [...w.exercises, next],
  };
}

function applyOne(w: Workout, ev: WatchEvent): Workout {
  if (ev.type === "set") return applySet(w, ev);
  if (ev.type === "finish" && w.status !== "klart")
    return { ...w, status: "klart", durationMin: ev.minutes };
  return w;
}

export function applyWatchEvents(
  workouts: Workout[],
  events: WatchEvent[],
  now: number,
): Workout[] {
  const ordered = [...events].sort((a, b) => a.seq - b.seq);
  return workouts.map((w) => {
    const fresh = ordered.filter((e) => e.workoutId === w.id && e.seq > (w.watchSeq ?? 0));
    if (fresh.length === 0) return w;
    return touch({ ...fresh.reduce(applyOne, w), watchSeq: fresh[fresh.length - 1]!.seq }, now);
  });
}

/** The copy of the workout shown on the watch. */
export function buildSnapshot(
  w: Workout,
  o: { rev: number; ack: number; startId: number; pro: boolean; rest: WatchRest | null },
): WatchSnapshot {
  return {
    rev: o.rev,
    ack: o.ack,
    startId: o.startId,
    workoutId: w.id,
    title: w.title,
    kind: w.kind,
    status: w.status,
    pro: o.pro,
    rest: o.rest,
    exercises: w.exercises.map((e) => {
      const rows = setRows(e);
      const labels = setLabels(rows);
      const timed = !e.reps && !!e.timeSec;
      const bodyweight = EXERCISES.find((x) => x.name === e.name)?.track === "reps";
      return {
        name: e.name,
        restSec: e.restSec,
        timed,
        showKg: !timed && (!bodyweight || rows.some((r) => !!r.kg)),
        perHand: isDumbbell(e.name),
        rows: rows.map((r, i) => ({
          label: labels[i]!,
          reps: r.reps,
          timeSec: r.timeSec,
          kg: r.kg,
          done: r.done,
        })),
      };
    }),
  };
}
