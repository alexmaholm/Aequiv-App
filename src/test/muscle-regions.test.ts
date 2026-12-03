import { describe, expect, it } from "vitest";
import { patternFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { regionsFor } from "@/lib/muscleRegions";

const of = (name: string) => {
  const ex = EXERCISES.find((e) => e.name === name);
  if (!ex) throw new Error(`saknar övningen ${name}`);
  return regionsFor(ex, patternFor(ex));
};

describe("muskler som lyser i övningsdemon", () => {
  it("visar bröst, triceps och axlar i bänkpress", () => {
    expect(of("Bänkpress")).toEqual(expect.arrayContaining(["chest", "triceps", "delts"]));
  });
  it("skiljer på armcurl och bencurl", () => {
    expect(of("Hantelcurls med hammersgrepp")).toEqual(
      expect.arrayContaining(["biceps", "forearms"]),
    );
    expect(of("Bencurl")).toContain("hamstrings");
    expect(of("Bencurl")).not.toContain("biceps");
  });
  it("visar baksida lår, säte och övre rygg i marklyft", () => {
    expect(of("Marklyft")).toEqual(expect.arrayContaining(["hamstrings", "glutes", "upperBack"]));
  });
  it("hittar axlar, sneda bukmuskler, vader och insida lår", () => {
    expect(of("Sidolyft")).toContain("delts");
    expect(of("Shrugs")).toContain("upperBack");
    expect(of("Ryska twist")).toContain("obliques");
    expect(of("Tåhävningar")).toContain("calves");
    expect(of("Adduktormaskin")).toContain("adductors");
  });
  it("ger varje övning minst en muskel", () => {
    for (const ex of EXERCISES) expect(regionsFor(ex, patternFor(ex)).length).toBeGreaterThan(0);
  });
});
