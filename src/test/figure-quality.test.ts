import { describe, expect, it } from "vitest";
import { EXERCISES } from "@/lib/exercises";
import { bendSin, framesOf } from "./figureChecks";

const all = EXERCISES.map(framesOf);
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
});
