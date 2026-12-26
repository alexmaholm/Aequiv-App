import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BodyFigure } from "@/components/BodyFigure";
import { BACK, FRONT, TONE, anatomyOf, type Tone } from "@/lib/bodyMap";
import type { Muscle } from "@/lib/exercises";

describe("muskelkartans kropp", () => {
  it("varje muskelgrupp i en vy lyser på minst en muskel i den vyn", () => {
    for (const r of FRONT) expect(anatomyOf("front", r.m).length).toBeGreaterThan(0);
    for (const r of BACK) expect(anatomyOf("back", r.m).length).toBeGreaterThan(0);
  });

  it("varje muskelgrupp har minst en yta på kroppen, och varje yta hör till en grupp", () => {
    for (const regions of [FRONT, BACK]) {
      const draw = (tone: (m: Muscle) => Tone) =>
        renderToStaticMarkup(createElement(BodyFigure, { regions, tone }));
      for (const r of regions)
        expect(
          draw((m) => (m === r.m ? "vila" : "ny")),
          r.m,
        ).toContain(TONE.vila.fill);
      expect(draw(() => "vila")).not.toContain(TONE.ny.fill);
    }
  });

  it("ingen muskel hör till två grupper", () => {
    for (const [view, list] of [
      ["front", FRONT],
      ["back", BACK],
    ] as const) {
      const all = list.flatMap((r) => anatomyOf(view, r.m));
      expect(new Set(all).size).toBe(all.length);
    }
  });

  it("baksidan visar rygg, säte och baksida lår, framsidan bröst och mage", () => {
    expect(anatomyOf("back", "rygg")).toEqual(expect.arrayContaining(["upperBack", "lats"]));
    expect(anatomyOf("back", "rumpa")).toContain("glutes");
    expect(anatomyOf("back", "ben")).toContain("hamstrings");
    expect(anatomyOf("front", "bröst")).toContain("chest");
    expect(anatomyOf("front", "bål")).toContain("abs");
  });
});
