import { describe, expect, it } from "vitest";
import { interpolatePose, poseAt, type Point } from "@/lib/poseMotion";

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

  it("håller en hand som står på golvet stilla medan axeln rör sig", () => {
    const top = {
      hip: [45, 72] as Point,
      sh: [70, 65] as Point,
      el: [70, 78] as Point,
      ha: [70, 91] as Point,
    };
    const low = {
      hip: [45, 80] as Point,
      sh: [70, 81] as Point,
      el: [62, 86] as Point,
      ha: [70, 91] as Point,
    };
    for (const t of [0.25, 0.5, 0.75]) {
      const p = interpolatePose(top, low, t);
      expect(p.ha[0]).toBeCloseTo(70, 1);
      expect(p.ha[1]).toBeCloseTo(91, 1);
    }
  });
});

describe("läget vid en tidpunkt", () => {
  const a = { hip: [50, 55] as Point, sh: [50, 27] as Point };
  const mid = { hip: [45, 60] as Point, sh: [55, 33] as Point };
  const b = { hip: [40, 66] as Point, sh: [60, 40] as Point };
  it("går från a via mellanläget till b", () => {
    expect(poseAt({ a, b, mid }, 0)).toEqual(a);
    expect(poseAt({ a, b, mid }, 0.5)).toEqual(mid);
    expect(poseAt({ a, b, mid }, 1)).toEqual(b);
    expect(poseAt({ a, b, mid }, 0.25)).toEqual(interpolatePose(a, mid, 0.5));
    expect(poseAt({ a, b, mid }, 0.75)).toEqual(interpolatePose(mid, b, 0.5));
  });
  it("utan mellanläge går den rakt från a till b", () => {
    expect(poseAt({ a, b }, 0.3)).toEqual(interpolatePose(a, b, 0.3));
  });
});
