import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { FrontBody } from "@/components/FrontFigure";
import { HumanBody } from "@/components/HumanFigure";
import type { J, P } from "@/components/figureKit";
import { EXERCISES } from "@/lib/exercises";
import type { Region } from "@/lib/muscleRegions";
import { framesOf } from "./figureChecks";
import { distanceTo, inside, pathPoints, subpaths } from "./svgShapes";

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

// Standing, seen from the side and (arms a little out) from the front.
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

const side = (regions: Region[], t = 1, a = SIDE, face: 1 | -1 = 1) => (
  <svg>
    <HumanBody a={a} face={face} regions={regions} t={t} grip="fist" />
  </svg>
);
const front = (regions: Region[], extra: Partial<Parameters<typeof FrontBody>[0]> = {}) => (
  <svg>
    <FrontBody a={FRONT} regions={regions} t={1} grip="open" armSide={1} legSide={1} {...extra} />
  </svg>
);
/** Static markup parsed into a detached element: much faster than mounting, for sweeps. */
const dom = (el: ReactElement) => {
  const div = document.createElement("div");
  div.innerHTML = renderToStaticMarkup(el);
  return div;
};
/** The muscle's own shapes: paths filled by the muscle's colour class, sharp (no blur). */
const crispOf = (g: Element) =>
  [...g.querySelectorAll("path")].filter(
    (p) => !p.closest("clipPath") && !p.hasAttribute("filter") && !p.hasAttribute("fill"),
  );
const count = (html: string) => ({
  elements: (html.match(/<[a-zA-Z]/g) ?? []).length,
  filters: (html.match(/ filter="/g) ?? []).length,
});

describe("arbetande muskler", () => {
  it("en arbetande muskel är en skarp form i musklens färg", () => {
    const { container } = render(side(["quads"]));
    const groups = [...container.querySelectorAll('[data-muscle="quads"]')];
    expect(groups).toHaveLength(2);
    for (const g of groups) {
      expect(g.classList.contains("fill-coral")).toBe(true);
      expect(crispOf(g).length).toBeGreaterThan(0);
    }
  });

  it("muskeln har ljus och skugga över sig och fibrer längs sig", () => {
    const { container } = render(side(["quads"]));
    const g = container.querySelector('[data-muscle="quads"]')!;
    const shade = [...g.querySelectorAll("path")].find((p) =>
      /^url\(#.*mshade\)$/.test(p.getAttribute("fill") ?? ""),
    );
    expect(shade).toBeDefined();
    const fibres = g.querySelector("[data-fibers]");
    expect(subpaths(fibres?.getAttribute("d") ?? "").length).toBeGreaterThanOrEqual(2);
  });

  it("fibrerna ligger inne i muskeln i varje övning från sidan", () => {
    const wrong: string[] = [];
    let checked = 0;
    for (const { name, face, frames, view } of EXERCISES.map(framesOf)) {
      if (view !== "side") continue;
      for (const i of [0, 10, 20]) {
        const html = dom(side(["quads", "biceps"], 1, frames[i]!, face));
        for (const g of html.querySelectorAll("[data-muscle]")) {
          const poly = pathPoints(crispOf(g)[0]!.getAttribute("d")!);
          const fibres = pathPoints(g.querySelector("[data-fibers]")!.getAttribute("d")!);
          const out = fibres.find((q) => !inside(q, poly) && distanceTo(q, poly) > 0.35);
          if (out) wrong.push(`${name} ${g.getAttribute("data-muscle")} @${i}`);
          checked++;
        }
      }
    }
    expect(checked).toBeGreaterThan(1000);
    expect(wrong.slice(0, 5)).toEqual([]);
  }, 30_000);

  it("muskeln lyser starkare i slutet av repetitionen", () => {
    const opacity = (t: number) => {
      const { container, unmount } = render(side(["biceps"], t));
      const near = [...container.querySelectorAll('[data-muscle="biceps"]')].at(-1)!;
      const o = Number(near.getAttribute("opacity"));
      unmount();
      return o;
    };
    expect(opacity(1)).toBeGreaterThan(opacity(0));
  });

  it("bortre sidans muskel lyser svagare än den nära", () => {
    const { container } = render(side(["quads"]));
    // The far side is drawn first, behind the body.
    const [far, near] = [...container.querySelectorAll('[data-muscle="quads"]')];
    expect(Number(far!.getAttribute("opacity"))).toBeLessThan(
      Number(near!.getAttribute("opacity")),
    );
  });

  it("framifrån är magen sex rutor och bröstet två muskler", () => {
    const { container } = render(front(["abs", "chest"]));
    expect(container.querySelectorAll('[data-muscle="abs"] [data-block]')).toHaveLength(6);
    expect(container.querySelectorAll('[data-muscle="chest"] [data-block]')).toHaveLength(2);
  });

  it("kroppskartan behåller sina färger, och en dold muskel döljer hela sin form", () => {
    const paint = (r: Region) =>
      r === "chest"
        ? "fill-amber opacity-90"
        : r === "quads"
          ? "fill-primary opacity-0"
          : undefined;
    const { container } = render(front([], { paint }));
    expect(container.querySelector('[data-muscle="chest"]')!.getAttribute("class")).toBe(
      "fill-amber opacity-90",
    );
    const quads = [...container.querySelectorAll('[data-muscle="quads"]')];
    expect(quads).toHaveLength(2);
    for (const g of quads) expect(g.getAttribute("class")).toBe("fill-primary opacity-0");
    expect(container.querySelector('[data-muscle="biceps"]')).toBeNull();
    // Light, shade and fibres sit inside the group that carries the class, so opacity-0 hides them.
    const shading = [...container.querySelectorAll("path")].filter(
      (p) => (p.getAttribute("fill") ?? "").includes("mshade") || p.hasAttribute("data-fibers"),
    );
    expect(shading.length).toBeGreaterThan(0);
    expect(shading.every((p) => p.closest("[data-muscle]"))).toBe(true);
  });

  it("bakifrån har ryggen sina muskler", () => {
    const paint = (r: Region) =>
      ["lats", "upperBack", "glutes"].includes(r) ? "fill-coral" : undefined;
    const { container } = render(front([], { paint, back: true }));
    for (const r of ["lats", "upperBack", "glutes"])
      expect(crispOf(container.querySelector(`[data-muscle="${r}"]`)!).length).toBeGreaterThan(0);
  });

  it("håller sig inom budgeten så att animationen flyter på en iPhone", () => {
    const s = count(renderToStaticMarkup(side(ALL)));
    expect(s.filters).toBeLessThanOrEqual(30);
    expect(s.elements).toBeLessThanOrEqual(432);
    const f = count(renderToStaticMarkup(front(ALL)));
    expect(f.filters).toBeLessThanOrEqual(36);
    expect(f.elements).toBeLessThanOrEqual(448);
  });
});
