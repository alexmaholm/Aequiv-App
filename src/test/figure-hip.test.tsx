import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { HumanBody } from "@/components/HumanFigure";
import { EXERCISES } from "@/lib/exercises";
import type { Point } from "@/lib/poseMotion";
import { framesOf } from "./figureChecks";

type Pose = ReturnType<typeof framesOf>["frames"][number];

/**
 * The near body's outlines as the side figure draws them, in its order: torso, neck, head, thigh,
 * shin, foot, upper arm, forearm, hand. Each outline is the points its curve passes through.
 */
const drawn = new Map<Pose, Point[][]>();
function outlines(a: Pose, face: 1 | -1): Point[][] {
  const known = drawn.get(a);
  if (known) return known;
  const html = renderToStaticMarkup(
    <svg>
      <HumanBody a={a} face={face} regions={[]} t={0} grip="open" />
    </svg>,
  );
  const group = /stroke="rgba\(0,0,0,0\.32\)"[^>]*>(.*?)<\/g>/.exec(html)![1]!;
  const parts = [...group.matchAll(/ d="([^"]+)"/g)].map((m) => {
    const n = (m[1]!.match(/-?\d+(?:\.\d+)?/g) ?? []).map(Number);
    // "M x y", then "C c1 c2 p" per segment: the curve passes through every p.
    const pts: Point[] = [[n[0]!, n[1]!]];
    for (let i = 2; i + 5 < n.length; i += 6) pts.push([n[i + 4]!, n[i + 5]!]);
    return pts;
  });
  drawn.set(a, parts);
  return parts;
}

// Each check draws every side-view figure at 21 moments (about 6000 drawings, shared between
// the checks), which takes longer than a unit test's default 5 s on a busy machine.
const SWEEP = 30_000;

const inside = (q: Point, poly: Point[]) => {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i]!;
    const [xj, yj] = poly[j]!;
    if (yi > q[1] !== yj > q[1] && q[0] < ((xj - xi) * (q[1] - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
};
const unit = (p: Point, q: Point): Point => {
  const L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
  return [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
};
const dot = (u: Point, v: Point) => u[0] * v[0] + u[1] * v[1];
/** How far the hip bends: 0 standing straight, 90° sitting. */
const hipBend = (a: Pose) => {
  const u = unit(a.sh, a.hip);
  const v = unit(a.hip, a.kn);
  return (Math.abs(Math.atan2(u[0] * v[1] - u[1] * v[0], dot(u, v))) * 180) / Math.PI;
};

/** The farthest the torso reaches past the hip joint outside the near thigh: the buttocks. */
function buttReach(a: Pose, face: 1 | -1) {
  const [torso, , , thigh] = outlines(a, face);
  const down = unit(a.sh, a.hip);
  let reach = 0;
  for (const q of torso!) {
    const v: Point = [q[0] - a.hip[0], q[1] - a.hip[1]];
    if (dot(v, down) >= 0 && !inside(q, thigh!)) reach = Math.max(reach, Math.hypot(v[0], v[1]));
  }
  return reach;
}

// Standing straight: the knee right under the hip.
const STANDING = {
  head: [50, 15],
  sh: [50, 27],
  hip: [50, 55],
  kn: [50, 73],
  ft: [50, 91],
  kn2: [50, 73],
  ft2: [47, 91],
  el: [52, 41],
  ha: [53, 55],
  el2: [49, 41],
  ha2: [50, 55],
} as Pose;

const sideViews = EXERCISES.map(framesOf).filter((f) => f.view === "side");

describe("höften från sidan: rumpan följer låret", () => {
  it("figuren ritar nio delar på den nära sidan, i samma ordning", () => {
    expect(outlines(STANDING, 1)).toHaveLength(9);
  });

  it(
    "rumpan sticker inte ut längre från höftleden än när man står, hur höften än böjs",
    () => {
      // A bent hip may stretch the buttocks out at most a tenth beyond the standing figure's.
      const limit = buttReach(STANDING, 1) * 1.1;
      const wrong = sideViews.flatMap(({ name, face, frames }) => {
        const worst = Math.max(...frames.map((a) => buttReach(a, face)));
        return worst > limit ? [`${name}: ${worst.toFixed(2)}`] : [];
      });
      expect(wrong).toEqual([]);
    },
    SWEEP,
  );

  it(
    "med böjd höft slutar låret vid höftleden och skär inte genom rumpan",
    () => {
      // At 90° or more the thigh's rounded top reaches at most a quarter of its thickness (12)
      // behind the hip joint, so its edge reads as the fold under the buttocks.
      const wrong = sideViews.flatMap(({ name, face, frames }) =>
        frames
          .filter((a) => hipBend(a) >= 90)
          .flatMap((a) => {
            const thigh = outlines(a, face)[3]!;
            const along = unit(a.hip, a.kn);
            const behind = -Math.min(
              ...thigh.map((q) => dot([q[0] - a.hip[0], q[1] - a.hip[1]], along)),
            );
            return behind > 3 ? [`${name}: ${behind.toFixed(2)}`] : [];
          })
          .slice(0, 1),
      );
      expect(wrong).toEqual([]);
    },
    SWEEP,
  );
});
