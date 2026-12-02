import { describe, expect, it } from "vitest";
import { BODY_REGIONS, muscleSentence, targetMuscles } from "@/lib/exercises";

describe("muskler som dagens pass tränar", () => {
  it("tar muskelgruppen från övningsbanken", () => {
    expect(targetMuscles([{ name: "Armhävningar" }])).toContain("bröst");
  });
  it("lyser upp hela kroppen för helkroppsövningar och hoppar över okända övningar", () => {
    expect(targetMuscles([{ name: "Burpees" }])).toEqual(BODY_REGIONS);
    expect(targetMuscles([{ name: "Min egen övning" }])).toEqual([]);
  });
  it("skriver musklerna som en mening", () => {
    expect(muscleSentence(["bröst", "bål", "ben"])).toBe("bröst, bål och ben");
    expect(muscleSentence(["rygg"])).toBe("rygg");
  });
});
