import { describe, expect, it } from "vitest";
import { macroTargets, type Profile } from "@/lib/balans";

const base: Profile = {
  name: "",
  goal: "vanor",
  equipment: ["ingen"],
  days: [0, 2],
  sessionMin: 30,
  hideCalories: false,
  waterGoal: 8,
};

describe("målbaserade dagsmål", () => {
  it("bygga muskler ger +250 kcal och 2,0 g protein/kg", () => {
    const t = macroTargets({ ...base, nutritionFocus: "muskler" }, 80);
    expect(t.kcal).toBe(2730);
    expect(t.protein).toBe(160);
  });
  it("forma kroppen ger snällt underskott på 300 kcal och 2,2 g protein/kg", () => {
    const t = macroTargets({ ...base, nutritionFocus: "forma" }, 80);
    expect(t.kcal).toBe(2180);
    expect(t.protein).toBe(176);
  });
  it("forma kroppen går aldrig under 1 500 kcal", () => {
    expect(macroTargets({ ...base, nutritionFocus: "forma" }, 45).kcal).toBe(1500);
  });
  it("goda vanor ger energibalans och 1,4 g protein/kg", () => {
    const t = macroTargets({ ...base, nutritionFocus: "balans" }, 80);
    expect(t.kcal).toBe(2480);
    expect(t.protein).toBe(112);
  });
});
