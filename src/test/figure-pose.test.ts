import { describe, expect, it } from "vitest";
import { sceneFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { facingOf, viewOf } from "@/lib/figurePose";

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
