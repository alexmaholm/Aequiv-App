import { describe, expect, it } from "vitest";
import { FLOOR_Y, interpolatePose, poseAt, type Point } from "@/lib/poseMotion";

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

describe("en arm eller ett ben som står still i änden", () => {
  it("böjer åt samma håll som det läge där den är mest böjd", () => {
    // Straight arm at the start, bent elbow at the end, the hand planted on a bar.
    // The start leans a hair the other way, as a drawn "straight" arm often does.
    const a = { sh: [50, 30] as Point, el: [50.1, 43] as Point, ha: [50, 56] as Point };
    const b = { sh: [52, 42] as Point, el: [38, 49] as Point, ha: [50, 56] as Point };
    const side = (p: typeof a) =>
      Math.sign(
        (p.ha[0] - p.sh[0]) * (p.el[1] - p.sh[1]) - (p.ha[1] - p.sh[1]) * (p.el[0] - p.sh[0]),
      );
    for (const t of [0.25, 0.5, 0.75]) expect(side(interpolatePose(a, b, t))).toBe(side(b));
  });
});

describe("vridriktning", () => {
  it("följer scenens riktning för en led som vrider sig mer än 90°", () => {
    // The shoulder turns 120° around the hip; the short way is clockwise on screen.
    const a = { hip: [0, 0] as Point, sh: [10, 0] as Point };
    const b = { hip: [0, 0] as Point, sh: [-5, 8.66] as Point };
    expect(interpolatePose(a, b, 0.5).sh[1]).toBeGreaterThan(0);
    expect(interpolatePose(a, b, 0.5, { sh: -1 }).sh[1]).toBeLessThan(0);
  });
});

describe("golvet", () => {
  // A lunge step: the hip drops while the front foot moves forward along the floor.
  const a = { hip: [50, 55] as Point, kn: [51, 73] as Point, ft: [50, 91] as Point };
  const b = { hip: [50, 68] as Point, kn: [66.9, 74.2] as Point, ft: [73.3, 91] as Point };
  const T = Array.from({ length: 21 }, (_, i) => i / 20);
  const lerp = (x: number, y: number, t: number) => x + (y - x) * t;

  it("en fot som kliver längs golvet går inte under det och benet behåller sin längd", () => {
    // Turning around hip and knee alone, the foot's path dips under the floor halfway.
    expect(Math.max(...T.map((t) => interpolatePose(a, b, t).ft[1]))).toBeGreaterThan(FLOOR_Y + 1);
    for (const t of T) {
      const p = poseAt({ a, b }, t);
      expect(p.ft[1]).toBeLessThanOrEqual(FLOOR_Y + 1e-9);
      expect(dist(p.hip, p.kn)).toBeCloseTo(lerp(dist(a.hip, a.kn), dist(b.hip, b.kn), t), 6);
      expect(dist(p.kn, p.ft)).toBeCloseTo(lerp(dist(a.kn, a.ft), dist(b.kn, b.ft), t), 6);
      // The knee still bends forward, as in both end poses.
      const bend =
        (p.kn[0] - p.hip[0]) * (p.ft[1] - p.hip[1]) - (p.kn[1] - p.hip[1]) * (p.ft[0] - p.hip[0]);
      expect(bend).toBeGreaterThanOrEqual(0);
    }
  });

  it("följer scenens egen golvnivå", () => {
    const raised = poseAt({ a, b, floorAt: 80 }, 0.5);
    expect(raised.ft[1]).toBeLessThanOrEqual(80 + 1e-9);
  });

  it("ett ben som lyfts upp på golvet böjer åt samma håll som det mest böjda ändläget", () => {
    // Knee clearly forward at the start, a hair backwards at the end, the foot stepping back.
    const a2 = { hip: [46, 58] as Point, kn: [56, 72] as Point, ft: [52, 91] as Point };
    const b2 = { hip: [46, 58] as Point, kn: [40, 74] as Point, ft: [36, 91] as Point };
    const bend = (p: typeof a2) =>
      (p.kn[0] - p.hip[0]) * (p.ft[1] - p.hip[1]) - (p.kn[1] - p.hip[1]) * (p.ft[0] - p.hip[0]);
    const lifted = T.filter((t) => interpolatePose(a2, b2, t).ft[1] > FLOOR_Y);
    expect(lifted.length).toBeGreaterThan(0);
    for (const t of lifted) expect(bend(poseAt({ a: a2, b: b2 }, t)), `t=${t}`).toBeGreaterThan(0);
  });
});
