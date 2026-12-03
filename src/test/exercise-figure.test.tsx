import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ExerciseDemo } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";

describe("övningsfiguren", () => {
  it("ritar varje övning, från start till topp, utan trasig geometri", () => {
    const bad: string[] = [];
    for (const ex of EXERCISES) {
      for (const t of [0, 0.5, 1]) {
        const html = renderToStaticMarkup(<ExerciseDemo ex={ex} still={t} />);
        if (html.includes("NaN")) bad.push(`${ex.name} @${t}: NaN`);
        if (!html.includes("rgba(0,0,0,0.32)")) bad.push(`${ex.name} @${t}: ingen figur`);
      }
    }
    expect(bad).toEqual([]);
  }, 120_000);
});
