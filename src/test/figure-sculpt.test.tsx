import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { FrontBody } from "@/components/FrontFigure";
import { HumanBody } from "@/components/HumanFigure";
import type { J, P } from "@/components/figureKit";
import { EXERCISES } from "@/lib/exercises";
import type { Region } from "@/lib/muscleRegions";
import { framesOf } from "./figureChecks";
import { distanceTo, inside, outlineGroup, pathPoints } from "./svgShapes";

const ALL: Region[] = [
  "chest",
  "upperBack",
  "lats",
  "delts",
  "biceps",
  "triceps",
  "forearms",
  "abs",
  "obliques",
  "glutes",
  "quads",
  "hamstrings",
  "calves",
  "adductors",
];
const SIDE: Record<J, P> = {
  head: [50, 15],
  sh: [50, 27],
  hip: [50, 55],
  kn: [50, 73],
  ft: [50, 91],
  kn2: [50, 73],
  ft2: [47, 91],
  el: [52, 41],
  ha: [53, 55],
  el2: [49, 41],
  ha2: [50, 55],
};
const FRONT: Record<J, P> = {
  head: [50, 15],
  sh: [50, 27],
  hip: [50, 55],
  el: [57.5, 40.5],
  ha: [60.5, 52.5],
  el2: [42.5, 40.5],
  ha2: [39.5, 52.5],
  kn: [53, 73],
  ft: [53.6, 90],
  kn2: [47, 73],
  ft2: [46.4, 90],
};

const side = (a = SIDE, face: 1 | -1 = 1, regions: Region[] = []) =>
  renderToStaticMarkup(
    <svg>
      <HumanBody a={a} face={face} regions={regions} t={1} grip="fist" />
    </svg>,
  );
const front = (back = false, regions: Region[] = []) =>
  renderToStaticMarkup(
    <svg>
      <FrontBody
        a={FRONT}
        regions={regions}
        t={1}
        grip="open"
        armSide={1}
        legSide={1}
        back={back}
      />
    </svg>,
  );
/** The definition curves: each path marked data-def, as the points it passes through. */
const defsOf = (html: string) =>
  [...html.matchAll(/<path [^>]*data-def=""[^>]*>/g)].map((m) =>
    pathPoints(/ d="([^"]+)"/.exec(m[0])![1]!),
  );

describe("en skulpterad kropp", () => {
  it("kroppen har muskelgränser i ljuset, från sidan, framifrån och bakifrån", () => {
    expect(defsOf(side()).length).toBeGreaterThanOrEqual(8);
    expect(defsOf(front()).length).toBeGreaterThanOrEqual(8);
    expect(defsOf(front(true)).length).toBeGreaterThanOrEqual(8);
  });

  it("muskelgränserna är mjuka skuggor och ljus, inte streck", () => {
    // Every definition curve lies in a blurred group, as the light over the body does.
    const html = side();
    const blurred = [...html.matchAll(/<g filter="url\(#[^"]*blur\)">(.*?)<\/g>/g)]
      .map((m) => m[1]!)
      .join("");
    const all = [...html.matchAll(/<path [^>]*data-def=""[^>]*>/g)].map((m) => m[0]);
    expect(all.length).toBeGreaterThan(0);
    for (const p of all) expect(blurred).toContain(p);
  });

  it("muskelgränserna håller sig inne i kroppen i varje övning från sidan", () => {
    const wrong: string[] = [];
    let checked = 0;
    for (const { name, face, frames, view } of EXERCISES.map(framesOf)) {
      if (view !== "side") continue;
      for (const i of [0, 10, 20]) {
        const html = side(frames[i]!, face);
        const parts = outlineGroup(html);
        for (const def of defsOf(html)) {
          checked++;
          const out = def.find(
            (q) => !parts.some((poly) => inside(q, poly) || distanceTo(q, poly) <= 0.3),
          );
          if (out) wrong.push(`${name} @${i}: ${out.map((v) => v.toFixed(1)).join(",")}`);
        }
      }
    }
    expect(checked).toBeGreaterThan(1000);
    expect(wrong.slice(0, 5)).toEqual([]);
  }, 30_000);

  it("figuren använder temats färger, i ljust och mörkt tema", () => {
    const theme = /^(var\(|color-mix\(|url\(#|none$|#000$|#fff$|rgba\(0,0,0,)/;
    for (const html of [side(SIDE, 1, ALL), front(false, ALL), front(true, ALL)]) {
      const colours = [...html.matchAll(/ (?:fill|stroke)="([^"]+)"/g)].map((m) => m[1]!);
      expect(colours.filter((c) => !theme.test(c))).toEqual([]);
    }
  });

  it("håller sig inom budgeten så att animationen flyter på en iPhone", () => {
    const count = (html: string) => ({
      elements: (html.match(/<[a-zA-Z]/g) ?? []).length,
      filters: (html.match(/ filter="/g) ?? []).length,
    });
    const s = count(side(SIDE, 1, ALL));
    expect(s.filters).toBeLessThanOrEqual(30);
    expect(s.elements).toBeLessThanOrEqual(432);
    for (const html of [front(false, ALL), front(true, ALL)]) {
      const f = count(html);
      expect(f.filters).toBeLessThanOrEqual(36);
      expect(f.elements).toBeLessThanOrEqual(448);
    }
  });
});
