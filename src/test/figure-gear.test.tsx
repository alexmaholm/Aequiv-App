import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ExerciseDemo } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";

const show = (name: string, still = 0.5) => {
  const ex = EXERCISES.find((e) => e.name === name);
  expect(ex, name).toBeDefined();
  return render(<ExerciseDemo ex={ex!} still={still} />);
};
const before = (a: Element, b: Element) =>
  (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0;

describe("utrustningen", () => {
  it("skivstångens viktskiva har kant och nav", () => {
    const { container, unmount } = show("Bänkpress");
    const near = container.querySelector('[data-gear="barbell"]');
    expect(near).not.toBeNull();
    expect(near!.querySelectorAll("ellipse").length).toBeGreaterThanOrEqual(3);
    unmount();
  });

  it("den bortre viktskivan ligger bakom kroppen, den närmre framför handen", () => {
    const { container, unmount } = show("Bänkpress");
    const far = container.querySelector('[data-gear="barbell-far"]')!;
    const figure = container.querySelector("[data-figure]")!;
    const grip = container.querySelector("[data-grip]")!;
    const near = container.querySelector('[data-gear="barbell"]')!;
    expect(far).not.toBeNull();
    expect(grip).not.toBeNull();
    expect(before(far, figure)).toBe(true);
    expect(before(figure, grip)).toBe(true);
    expect(before(grip, near)).toBe(true);
    unmount();
  });

  it("hanteln har två formade huvuden", () => {
    const { container, unmount } = show("Axelpress med hantlar");
    expect(container.querySelectorAll('[data-gear="dumbbell"] [data-head]')).toHaveLength(2);
    unmount();
  });

  it("bänkens ben står på golvet", () => {
    const { container, unmount } = show("Bänkpress");
    const legs = [...container.querySelectorAll("[data-leg]")];
    expect(legs.length).toBeGreaterThanOrEqual(2);
    for (const leg of legs) {
      const bottom = Number(leg.getAttribute("y")) + Number(leg.getAttribute("height"));
      expect(Math.abs(bottom - 93)).toBeLessThanOrEqual(0.5);
    }
    unmount();
  });

  it("kabeltornet har trissa och viktmagasin", () => {
    const { container, unmount } = show("Latsdrag");
    expect(container.querySelector("[data-pulley]")).not.toBeNull();
    expect(container.querySelectorAll("[data-plate]")).toHaveLength(6);
    unmount();
  });
});
