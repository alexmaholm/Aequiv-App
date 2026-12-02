import { describe, expect, it } from "vitest";
import { interpolatePose, type Point } from "@/lib/poseMotion";

const dist = (p: Point, q: Point) => Math.hypot(q[0] - p[0], q[1] - p[1]);

describe("rörelse mellan två ställningar", () => {
  const down = {
    hip: [50, 55] as Point,
    sh: [50, 27] as Point,
    el: [50, 41] as Point,
    ha: [50, 55] as Point,
  };
  const up = {
    hip: [50, 55] as Point,
    sh: [50, 27] as Point,
    el: [50, 13] as Point,
    ha: [50, -1] as Point,
  };

  it("träffar båda ändlägena exakt", () => {
    expect(interpolatePose(down, up, 0).ha).toEqual(down.ha);
    const end = interpolatePose(down, up, 1).ha;
    expect(end[0]).toBeCloseTo(50);
    expect(end[1]).toBeCloseTo(-1);
  });

  it("behåller armens längd hela vägen, även vid ett halvt varv", () => {
    for (const t of [0.25, 0.5, 0.75]) {
      const p = interpolatePose(down, up, t, { el: -1, ha: -1 });
      expect(dist(p.sh, p.el)).toBeCloseTo(14, 5);
      expect(dist(p.el, p.ha)).toBeCloseTo(dist(down.el, down.ha), 5);
    }
  });

  it("väljer riktning vid ett halvt varv efter hinten", () => {
    const fwd = interpolatePose(down, up, 0.5, { el: -1 }).el;
    const back = interpolatePose(down, up, 0.5, { el: 1 }).el;
    expect(Math.sign(fwd[0] - 50)).toBe(-Math.sign(back[0] - 50));
  });
});
