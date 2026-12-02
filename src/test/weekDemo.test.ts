import { describe, expect, it } from "vitest";
import { DEMO_DAYS, demoTone, demoTrained } from "@/lib/weekDemo";
import type { Muscle } from "@/lib/exercises";

const FRONT: Muscle[] = ["axlar", "bröst", "armar", "bål", "ben"];

describe("exempelveckan på startskärmen", () => {
  it("följer appens regel: vila, återhämtar, redo", () => {
    expect(demoTone("ben", 0)).toBe("vila");
    expect(demoTone("ben", 1)).toBe("snart");
    expect(demoTone("ben", 2)).toBe("redo");
    expect(demoTone("ben", 4)).toBe("vila");
  });
  it("slutar i balans: allt är redo på söndagen", () => {
    expect(FRONT.every((m) => demoTone(m, DEMO_DAYS.length - 1) === "redo")).toBe(true);
    expect(demoTrained(6)).toEqual([]);
  });
});
