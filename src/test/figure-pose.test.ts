import { describe, expect, it } from "vitest";
import { sceneFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { faceOf, facingOf, farJoint, torsoHorizontal, viewOf } from "@/lib/figurePose";
import type { Point } from "@/lib/poseMotion";
import { bendSin } from "./figureChecks";

const scene = (name: string) => {
  const ex = EXERCISES.find((e) => e.name === name);
  if (!ex) throw new Error(`saknar övningen ${name}`);
  return sceneFor(ex).sc;
};

describe("figurens vy och riktning", () => {
  it("ser framifrån där armar eller ben är speglade", () => {
    expect(viewOf(scene("Jumping jacks").a)).toBe("front");
    expect(viewOf(scene("Sidolyft").a)).toBe("front");
    expect(viewOf(scene("Knäböj").a)).toBe("side");
    expect(viewOf(scene("Bänkpress").a)).toBe("side");
    // Legs split front to back (running, lunges) are a side view, not a front view.
    expect(viewOf(scene("Höga knän").a, scene("Höga knän").b)).toBe("side");
    expect(viewOf(scene("Utfallssteg").a, scene("Utfallssteg").b)).toBe("side");
    expect(viewOf(scene("Sidoutfall").a, scene("Sidoutfall").b)).toBe("front");
  });
  it("vänder figuren dit knät visar, även när den är ritad åt vänster", () => {
    for (const n of ["Knäböj", "Bänkpress", "Armhävningar"]) {
      const sc = scene(n);
      expect(facingOf(sc.a, sc.b)).toBe(1);
    }
    for (const n of ["Dips", "Bencurl", "Ringrodd"]) {
      const sc = scene(n);
      expect(facingOf(sc.a, sc.b)).toBe(-1);
    }
  });
});

describe("bröstets riktning", () => {
  type Pose = Parameters<typeof faceOf>[0];
  const lying: Pose = {
    head: [20, 70],
    sh: [30, 70],
    hip: [55, 70],
    kn: [70, 60],
    ft: [80, 91],
    el: [30, 60],
    ha: [30, 50],
  };

  it("ser att bålen är vågrät när den ligger, inte när den står", () => {
    expect(torsoHorizontal(lying)).toBe(true);
    expect(torsoHorizontal(scene("Knäböj").a)).toBe(false);
  });
  it("på rygg med huvudet åt vänster vänds bröstet uppåt", () => {
    expect(faceOf(lying, lying, "up")).toBe(1);
    expect(faceOf(lying, lying, "down")).toBe(-1);
  });
  it("på mage med huvudet åt höger vänds bröstet nedåt", () => {
    const mirrored = Object.fromEntries(
      Object.entries(lying).map(([k, [x, y]]) => [k, [100 - x, y]]),
    ) as Pose;
    expect(faceOf(mirrored, mirrored, "down")).toBe(1);
    expect(faceOf(mirrored, mirrored, "up")).toBe(-1);
  });
  it("tar riktningen från mellanläget när bara det ligger ner", () => {
    const a = scene("Knäböj").a;
    expect(faceOf(a, a, "up", lying)).toBe(1);
  });
  it("utan chest, eller utan vågrät bål, används facingOf", () => {
    const { a, b } = scene("Knäböj");
    expect(faceOf(a, b)).toBe(facingOf(a, b));
    expect(faceOf(a, b, "down")).toBe(facingOf(a, b));
  });
});

describe("den bortre leden", () => {
  it("det bortre knät böjer åt samma håll som det främre", () => {
    const hip: Point = [50, 55];
    const kn: Point = [51, 73];
    const ft: Point = [50, 91];
    const kn2 = farJoint(hip, kn, ft);
    const ft2: Point = [ft[0] - 3, ft[1]];
    expect(Math.sign(bendSin(hip, kn2, ft2))).toBe(Math.sign(bendSin(hip, kn, ft)));
    expect(kn2[1]).toBe(73);
  });
  it("den bortre armbågen böjer åt samma håll som den främre", () => {
    const sh: Point = [50, 27];
    const el: Point = [52, 41];
    const ha: Point = [53, 55];
    const el2 = farJoint(sh, el, ha);
    const ha2: Point = [ha[0] - 3, ha[1]];
    expect(Math.sign(bendSin(sh, el2, ha2))).toBe(Math.sign(bendSin(sh, el, ha)));
  });
});
