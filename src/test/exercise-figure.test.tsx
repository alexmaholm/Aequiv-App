import { render } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { ExerciseDemo, sceneFor } from "@/components/ExerciseDemo";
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

describe("stegtexten under figuren", () => {
  // jsdom lays out no text: give every glyph a width, as the browser would.
  const width = 3;
  beforeAll(() => {
    Object.defineProperty(SVGElement.prototype, "getComputedTextLength", {
      configurable: true,
      value(this: SVGElement) {
        return (
          (this.textContent ?? "").length * width * (Number(this.getAttribute("font-size")) / 6.5)
        );
      },
    });
  });
  afterAll(() => {
    delete (SVGElement.prototype as { getComputedTextLength?: unknown }).getComputedTextLength;
  });

  const label = (name: string) => {
    const { container, unmount } = render(
      <ExerciseDemo ex={EXERCISES.find((e) => e.name === name)!} still={0} />,
    );
    const text = [...container.querySelectorAll("text")].find(
      (t) => t.textContent === sceneFor(EXERCISES.find((e) => e.name === name)!).sc.labels[0],
    )!;
    const size = Number(text.getAttribute("font-size"));
    unmount();
    return size;
  };

  it("en lång text krymper så att den ryms inom figurens bredd", () => {
    const name = "Rear delt cuff flyes";
    const text = sceneFor(EXERCISES.find((e) => e.name === name)!).sc.labels[0];
    const size = label(name);
    expect(text.length * width * (size / 6.5)).toBeLessThanOrEqual(92);
  });

  it("en kort text behåller sin storlek", () => {
    expect(label("Clamshells")).toBe(6.5);
  });

  it("mäter färdigt fast webbläsarens bredd inte är exakt proportionell mot storleken", () => {
    // A browser rounds glyph widths, so every measurement differs a little; this must not loop.
    let calls = 0;
    Object.defineProperty(SVGElement.prototype, "getComputedTextLength", {
      configurable: true,
      value(this: SVGElement) {
        calls += 1;
        const len = (this.textContent ?? "").length * width;
        return len * (Number(this.getAttribute("font-size")) / 6.5) + (calls % 2) * 0.3;
      },
    });
    expect(() => label("Rear delt cuff flyes")).not.toThrow();
    expect(calls).toBeLessThan(5);
  });
});
