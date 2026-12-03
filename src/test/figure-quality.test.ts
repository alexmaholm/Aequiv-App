import { describe, expect, it } from "vitest";
import { EXERCISES } from "@/lib/exercises";
import type { Point } from "@/lib/poseMotion";
import { bendSin, deg, framesOf, T } from "./figureChecks";

const all = EXERCISES.map(framesOf);

/**
 * Named exceptions to the elbow check, each with its reason. An arm that works out at the side
 * moves towards the viewer, where a side view cannot show which way the elbow bends; such arms are
 * normally listed in the scene's `depth`. Chins cannot be: their hands stay on the bar, and only an
 * arm outside `depth` is held there.
 */
const SIDEWAYS_ARMS: [RegExp, string][] = [
  [/chins/i, "the elbows drive down at the sides while the hands hang from the bar"],
];
const sin = (d: number) => Math.sin((d * Math.PI) / 180);

describe("figurens kvalitet i alla övningar", () => {
  it("inget knä böjer bakåt mer än 15°, i någon övning", () => {
    const bad = new Set<string>();
    for (const { name, view, face, frames } of all) {
      if (view !== "side") continue;
      frames.forEach((p) => {
        for (const [kn, ft] of [
          ["kn", "ft"],
          ["kn2", "ft2"],
        ] as const) {
          if (bendSin(p.hip, p[kn], p[ft]) * face < -sin(15)) bad.add(`${name} ${kn}`);
        }
      });
    }
    expect([...bad]).toEqual([]);
  });

  it("ingen armbåge böjer bakåt mer än 25°, i någon övning", () => {
    const bad = new Set<string>();
    for (const { name, view, face, frames, sc } of all) {
      if (view !== "side" || SIDEWAYS_ARMS.some(([re]) => re.test(name))) continue;
      const depth: readonly string[] = sc.depth ?? [];
      for (const [el, ha] of [
        ["el", "ha"],
        ["el2", "ha2"],
      ] as const) {
        // An arm moving towards or away from the viewer cannot be measured in the picture.
        if (depth.includes(el) || depth.includes(ha)) continue;
        if (frames.some((p) => -bendSin(p.sh, p[el], p[ha]) * face < -sin(25)))
          bad.add(`${name} ${el}`);
      }
    }
    expect([...bad]).toEqual([]);
  });

  it("ingen led vrider sig mer än 40° mellan två lägen 1/20 repetition isär", () => {
    const segments = [
      ["hip", "kn"],
      ["kn", "ft"],
      ["hip", "kn2"],
      ["kn2", "ft2"],
      ["sh", "el"],
      ["el", "ha"],
      ["sh", "el2"],
      ["el2", "ha2"],
      ["hip", "sh"],
      ["sh", "head"],
    ] as const;
    const angle = (p: Point, q: Point) => Math.atan2(q[1] - p[1], q[0] - p[0]);
    const bad = new Set<string>();
    for (const { name, frames } of all) {
      for (let i = 1; i < frames.length; i++) {
        for (const [p, q] of segments) {
          let d = Math.abs(
            angle(frames[i]![p], frames[i]![q]) - angle(frames[i - 1]![p], frames[i - 1]![q]),
          );
          if (d > Math.PI) d = 2 * Math.PI - d;
          if (deg(d) > 40) bad.add(`${name} ${p}-${q} t=${T[i]}`);
        }
      }
    }
    expect([...bad]).toEqual([]);
  });

  it("ingen led hamnar mer än 1 enhet under golvet", () => {
    const joints = ["head", "kn", "kn2", "ft", "ft2", "ha", "ha2"] as const;
    const low = new Set<string>();
    for (const { name, sc, frames } of all) {
      const floor = sc.floorAt ?? 91;
      for (const f of frames)
        for (const j of joints) if (f[j][1] > floor + 1) low.add(`${name} ${j}`);
    }
    expect([...low]).toEqual([]);
  });

  it("en fot eller hand i golvet glider inte", () => {
    const joints = ["ft", "ft2", "ha", "ha2"] as const;
    const sliding = new Set<string>();
    for (const { name, frames } of all) {
      const first = frames[0]!;
      const last = frames[frames.length - 1]!;
      for (const j of joints) {
        const p0 = first[j];
        const p1 = last[j];
        if (p0[1] < 86 || p1[1] < 86 || Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1.5) continue;
        if (frames.some((f) => Math.hypot(f[j][0] - p0[0], f[j][1] - p0[1]) > 1)) {
          sliding.add(`${name} ${j}`);
        }
      }
    }
    expect([...sliding]).toEqual([]);
  });

  it("nacken böjs högst 45°", () => {
    const bent = new Set<string>();
    for (const { name, frames } of all) {
      for (const f of frames) {
        const a = Math.atan2(f.sh[1] - f.hip[1], f.sh[0] - f.hip[0]);
        const b = Math.atan2(f.head[1] - f.sh[1], f.head[0] - f.sh[0]);
        let d = Math.abs(a - b);
        if (d > Math.PI) d = 2 * Math.PI - d;
        if (deg(d) > 45) bent.add(name);
      }
    }
    expect([...bent]).toEqual([]);
  });
});
