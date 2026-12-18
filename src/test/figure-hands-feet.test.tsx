import { render } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ExerciseDemo } from "@/components/ExerciseDemo";
import { FrontBody } from "@/components/FrontFigure";
import { HumanBody } from "@/components/HumanFigure";
import { SOLE, type J, type P } from "@/components/figureKit";
import { EXERCISES } from "@/lib/exercises";
import { framesOf } from "./figureChecks";
import { distanceTo, inside, outlineGroup, subpaths } from "./svgShapes";

const byName = (n: string) => EXERCISES.find((e) => e.name === n)!;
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
/** Paths carrying a marker attribute, as the points they pass through. */
const marked = (html: string, attr: string) =>
  [...html.matchAll(new RegExp(`<path [^>]*${attr}=""[^>]*>`, "g"))].map((m) =>
    subpaths(/ d="([^"]+)"/.exec(m[0])![1]!).flat(),
  );

describe("händer som greppar och fötter i skor", () => {
  it("stången går genom näven, inte genom handleden", () => {
    const wrong: string[] = [];
    for (const name of ["Bänkpress", "Marklyft", "Latsdrag", "Bicepscurls"]) {
      const { face, frames, view } = framesOf(byName(name));
      expect(view, name).toBe("side");
      for (const i of [0, 10, 20]) {
        const a = frames[i]!;
        const html = renderToStaticMarkup(
          <svg>
            <HumanBody a={a} face={face} regions={[]} t={0} grip="fist" />
          </svg>,
        );
        // The hand is the ninth outline; the gear is drawn at the hand joint.
        const fist = outlineGroup(html)[8]!;
        const depth = distanceTo(a.ha, fist);
        if (!inside(a.ha, fist) || depth < 1.2) wrong.push(`${name} @${i}: ${depth.toFixed(2)}`);
      }
    }
    expect(wrong).toEqual([]);
  });

  it("handen sluter sig om hantelns handtag, med fingrarna framför det", () => {
    const { container, unmount } = render(<ExerciseDemo ex={byName("Bicepscurls")} still={0.5} />);
    const bell = container.querySelector('[data-gear="dumbbell"]');
    const grip = container.querySelector("[data-grip]");
    expect(bell).not.toBeNull();
    expect(grip).not.toBeNull();
    // Drawn after the dumbbell, the fist lies over its handle.
    expect(bell!.compareDocumentPosition(grip!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    unmount();
  });

  it("skon har en sula som står på golvet", () => {
    const html = renderToStaticMarkup(
      <svg>
        <HumanBody a={SIDE} face={1} regions={[]} t={0} grip="open" />
      </svg>,
    );
    const soles = marked(html, "data-sole");
    expect(soles).toHaveLength(2);
    for (const sole of soles) {
      const lowest = Math.max(...sole.map(([, y]) => y));
      expect(Math.abs(lowest - (91 + SOLE))).toBeLessThanOrEqual(0.1);
    }
  });

  it("framifrån har skorna sulor", () => {
    const html = renderToStaticMarkup(
      <svg>
        <FrontBody a={FRONT} regions={[]} t={0} grip="open" armSide={1} legSide={1} />
      </svg>,
    );
    expect(marked(html, "data-sole")).toHaveLength(2);
  });
});
