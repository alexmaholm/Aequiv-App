import { describe, expect, it } from "vitest";
import { sceneFor, VARIANTS } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { faceOf, torsoHorizontal, viewOf } from "@/lib/figurePose";

type Scene = ReturnType<typeof sceneFor>["sc"];

const scene = (name: string) => {
  const ex = EXERCISES.find((e) => e.name === name);
  if (!ex) throw new Error(`saknar övningen ${name}`);
  return sceneFor(ex).sc;
};
const poses = (sc: Partial<Pick<Scene, "a" | "b" | "mid">>) => [sc.a, sc.mid, sc.b];
const flatPose = (sc: Scene) => poses(sc).find((p) => p && torsoHorizontal(p));

/** Which way the drawn chest faces in the first horizontal pose, as the figure draws it. */
function drawnChest(sc: Scene): "up" | "down" | null {
  const p = flatPose(sc);
  if (!p) return null;
  const face = faceOf(sc.a, sc.b, sc.chest, sc.mid);
  const L = Math.hypot(p.sh[0] - p.hip[0], p.sh[1] - p.hip[1]);
  const u = [(p.sh[0] - p.hip[0]) / L, (p.sh[1] - p.hip[1]) / L] as const;
  // The front of a body part is drawn on the side of [-face·u.y, face·u.x] (figureKit.frame).
  const ny = face * u[0];
  return ny < 0 ? "up" : "down";
}

describe("bröstets riktning i övningarna", () => {
  it("varje sidovy med vågrät bål anger chest", () => {
    const missing = EXERCISES.filter((ex) => {
      const sc = sceneFor(ex).sc;
      return (sc.view ?? viewOf(sc.a, sc.b)) === "side" && !!flatPose(sc) && !sc.chest;
    }).map((ex) => `${ex.name} (${sceneFor(ex).pat})`);
    expect(missing).toEqual([]);
  });

  it("de åtta vända övningarna ligger åt rätt håll", () => {
    const want = {
      Superman: "down",
      "Superman med armlyft": "down",
      "Ryggresning på golvet": "down",
      "Kroksrodd med hantlar": "down",
      "Reverse hyper": "down",
      Ringrodd: "up",
      "Ringrodd med fötterna upp": "up",
      Simning: "down",
    } as const;
    const wrong = Object.entries(want)
      .filter(([name, chest]) => drawnChest(scene(name)) !== chest)
      .map(([name]) => `${name}: ${drawnChest(scene(name))}`);
    expect(wrong).toEqual([]);
  });

  it("texten och chest säger samma sak", () => {
    const wrong = EXERCISES.flatMap((ex) => {
      const sc = sceneFor(ex).sc;
      const text = [ex.name, ...sc.labels].join(" ");
      const want = /på magen|bröstet mot bänken/i.test(text)
        ? "down"
        : /på rygg(?![a-zåäö])/i.test(text)
          ? "up"
          : null;
      return want && sc.chest !== want
        ? [`${ex.name}: ${sc.chest ?? "saknas"}, ska vara ${want}`]
        : [];
    });
    expect(wrong).toEqual([]);
  });

  it("en variant med egna liggande poser anger chest själv", () => {
    // A front view (the side plank) is drawn without a facing, so it needs no chest.
    const missing = VARIANTS.filter(
      ([, , v]) => v.view !== "front" && poses(v).some((p) => p && torsoHorizontal(p)) && !v.chest,
    ).map(([re, name]) => `${name} ${re}`);
    expect(missing).toEqual([]);
  });
});
