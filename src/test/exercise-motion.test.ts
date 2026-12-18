import { describe, expect, it } from "vitest";
import { sceneFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { interpolatePose, PARENT, type Point } from "@/lib/poseMotion";

const len = (p: Point, q: Point) => Math.hypot(q[0] - p[0], q[1] - p[1]);

describe("övningsanimationer", () => {
  it("ingen kroppsdel krymper eller växer mitt i rörelsen, i någon övning", () => {
    const bad: string[] = [];
    for (const ex of EXERCISES) {
      const { sc } = sceneFor(ex);
      const a = sc.a as Record<string, Point>;
      const b = sc.b as Record<string, Point>;
      const mid = sc.mid as Record<string, Point> | undefined;
      for (const t of [0.25, 0.5, 0.75]) {
        const m = (
          mid
            ? t < 0.5
              ? interpolatePose(a, mid, t * 2, sc.turn, sc.depth)
              : interpolatePose(mid, b, (t - 0.5) * 2, sc.turn, sc.depth)
            : interpolatePose(a, b, t, sc.turn, sc.depth)
        ) as Record<string, Point>;
        for (const [j, parent] of Object.entries(PARENT)) {
          if (!a[j] || !a[parent] || sc.depth?.includes(j as never)) continue;
          const la = len(a[parent]!, a[j]!);
          const lb = len(b[parent]!, b[j]!);
          const lmid = mid ? len(mid[parent]!, mid[j]!) : la;
          const lm = len(m[parent]!, m[j]!);
          // Between a and the halfway pose, or between it and b: within the lengths it passes.
          if (lm < Math.min(la, lb, lmid) * 0.99 || lm > Math.max(la, lb, lmid) * 1.01)
            bad.push(`${ex.name} ${j}`);
        }
      }
    }
    expect(bad).toEqual([]);
  });
});
