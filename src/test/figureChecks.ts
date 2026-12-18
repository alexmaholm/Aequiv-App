import { sceneFor } from "@/components/ExerciseDemo";
import type { ExercisePreset } from "@/lib/exercises";
import { faceOf, viewOf } from "@/lib/figurePose";
import { poseAt, type Point } from "@/lib/poseMotion";

/** 21 moments of a repetition, 0 to 1 in steps of 0.05. */
export const T: number[] = Array.from({ length: 21 }, (_, i) => Math.round(i * 5) / 100);

export const deg = (rad: number) => (rad * 180) / Math.PI;

/**
 * The sine of the bend at `joint`, signed: positive when the limb turns clockwise on screen from
 * root to end. Multiplied by the figure's facing, a knee bending the natural way is positive.
 */
export function bendSin(root: Point, joint: Point, end: Point): number {
  const u: Point = [joint[0] - root[0], joint[1] - root[1]];
  const v: Point = [end[0] - joint[0], end[1] - joint[1]];
  const L = Math.hypot(u[0], u[1]) * Math.hypot(v[0], v[1]);
  return L > 0 ? (u[0] * v[1] - u[1] * v[0]) / L : 0;
}

/** Every joint of an exercise's figure at each moment in T, as the demo draws it. */
export function framesOf(ex: ExercisePreset) {
  const { sc, pat } = sceneFor(ex);
  const view: "side" | "front" = sc.view ?? viewOf(sc.a, sc.b);
  const face = faceOf(sc.a, sc.b, sc.chest, sc.mid);
  const frames = T.map((t) => poseAt(sc, t));
  return { name: ex.name, pat: pat as string, sc, view, face, frames };
}
