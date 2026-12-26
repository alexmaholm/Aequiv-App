import { describe, expect, it } from "vitest";
import { normalizeState, type Exercise, type SetEntry, type Workout } from "@/lib/balans";
import { bestLifts } from "@/lib/coachTelemetry";
import { muscleRecovery } from "@/lib/exercises";
import {
  finishWorkout,
  improvements,
  lastWeight,
  needsDoneSets,
  strengthHistory,
  trackedExercises,
  weekReport,
  withRows,
  workoutVolume,
} from "@/lib/progress";

const NAME = "Bänkpress med skivstång";
const set = (kg: number, done: boolean, type?: SetEntry["type"]): SetEntry => ({
  kg,
  reps: 5,
  done,
  type,
});
const ex = (...rows: SetEntry[]): Exercise =>
  withRows({ name: NAME, reps: 5, restSec: 90, done: false }, rows);
const w = (id: string, date: string, e: Exercise[], status: Workout["status"] = "klart") =>
  ({ id, date, title: id, kind: "styrka", durationMin: 30, exercises: e, status }) as Workout;

describe("only done sets count", () => {
  // 60 kg was lifted. 100 kg was planned but never done, and 120 kg was a warm-up entry.
  const a = w("a", "2026-12-20", [ex(set(60, true), set(100, false), set(120, true, "warmup"))]);

  it("in records, volume, history and the week report", () => {
    expect(workoutVolume(a)).toBe(300);
    expect(strengthHistory(NAME, [a])).toEqual([{ date: "2026-12-20", kg: 60 }]);
    expect(weekReport([a], ["2026-12-20"]).topLift?.kg).toBe(60);
    expect(bestLifts([a])).toEqual([{ name: NAME, kg: 60, reps: 5 }]);
    expect(lastWeight(NAME, "x", [a])).toBe(60);
  });

  it("in improvements", () => {
    const skipped = w("b", "2026-12-22", [ex(set(60, true), set(80, false))]);
    expect(improvements(skipped, [a, skipped])).toEqual([]);
    const better = w("c", "2026-12-22", [ex(set(65, true))]);
    expect(improvements(better, [a, better])).toEqual([{ name: NAME, diffKg: 5 }]);
  });

  it("an exercise that was skipped is not tracked and does not tire the muscle", () => {
    const none = w("d", "2026-12-22", [ex(set(60, false))]);
    expect(trackedExercises([none])).toEqual([]);
    expect(Object.values(muscleRecovery([none], "2026-12-22")).every((d) => d === undefined)).toBe(
      true,
    );
  });
});

describe("finishing a workout", () => {
  const planned = w("p", "2026-12-28", [ex(set(60, false))], "planerat");

  it("asks when nothing is ticked off, and can tick off everything", () => {
    expect(needsDoneSets(planned)).toBe(true);
    const done = finishWorkout(planned, "2026-12-26", true);
    expect(done.exercises[0]!.done).toBe(true);
    expect(needsDoneSets({ ...planned, exercises: [ex(set(60, true))] })).toBe(false);
    expect(needsDoneSets({ ...planned, exercises: [] })).toBe(false); // e.g. a rest day
  });

  it("moves a future workout to today but keeps an earlier day", () => {
    expect(finishWorkout(planned, "2026-12-26").date).toBe("2026-12-26");
    expect(finishWorkout({ ...planned, date: "2026-12-24" }, "2026-12-26").date).toBe("2026-12-24");
  });
});

it("the last weight is always the latest by date", () => {
  const s = normalizeState({
    body: [
      { date: "2026-12-20", weight: 70 },
      { date: "2026-12-01", weight: 90 },
    ],
  });
  expect(s.body.at(-1)?.weight).toBe(70);
});
