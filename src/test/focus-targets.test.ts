import { describe, expect, it } from "vitest";
import { macroTargets, restingKcal, type Profile } from "@/lib/balans";

const base: Profile = {
  name: "",
  goal: "vanor",
  equipment: ["ingen"],
  days: [0, 2],
  sessionMin: 30,
  hideCalories: false,
  waterGoal: 8,
};

const FOCUSES = ["muskler", "forma", "energi", "balans"] as const;
const WEIGHTS = [31, 40, 45, 55, 70, 85, 100, 120, 150];
const t = (nutritionFocus: (typeof FOCUSES)[number], w: number) =>
  macroTargets({ ...base, nutritionFocus }, w);

describe("målbaserade dagsmål", () => {
  it("vilobehovet är medelvärdet av Henrys ekvationer", () => {
    // 70 kg: män 6,624 MJ och kvinnor 5,749 MJ
    expect(Math.round(restingKcal(70))).toBe(1479);
  });
  it("muskler ger överskott, forma underskott och 1,8 respektive 2,0 g protein/kg", () => {
    expect(t("muskler", 70).kcal).toBeGreaterThan(t("balans", 70).kcal + 300);
    expect(t("forma", 70).kcal).toBeLessThan(t("balans", 70).kcal - 300);
    expect(t("muskler", 70).protein).toBe(126);
    expect(t("forma", 60).protein).toBe(120);
    expect(t("balans", 70).protein).toBe(98);
  });
  it.each(WEIGHTS)("forma är alltid ett underskott men aldrig under vilobehovet (%i kg)", (w) => {
    expect(t("forma", w).kcal).toBeLessThan(t("balans", w).kcal);
    expect(t("forma", w).kcal).toBeGreaterThan(restingKcal(w));
    expect(t("forma", w).kcal).toBeGreaterThanOrEqual(1200);
  });
  it("mer träning ger gradvis mer energi", () => {
    const kcal = (days: number[], sessionMin: number) =>
      macroTargets({ ...base, days, sessionMin, nutritionFocus: "balans" }, 80).kcal;
    expect(kcal([], 30)).toBeLessThan(kcal([0, 2], 30));
    expect(kcal([0, 2], 30)).toBeLessThan(kcal([0, 2, 4, 5], 60));
    expect(kcal([0, 1, 2, 3], 30) - kcal([0, 1, 2], 30)).toBeLessThan(40);
  });
  it.each(FOCUSES.flatMap((f) => WEIGHTS.map((w) => [f, w] as const)))(
    "fördelningen följer NNR och går ihop (%s, %i kg)",
    (f, w) => {
      const { kcal, protein, carbs, fat } = t(f, w);
      expect(Math.abs(protein * 4 + carbs * 4 + fat * 9 - kcal)).toBeLessThanOrEqual(4);
      expect((protein * 4) / kcal).toBeLessThanOrEqual(0.305);
      expect((fat * 9) / kcal).toBeGreaterThanOrEqual(0.245);
      expect((fat * 9) / kcal).toBeLessThanOrEqual(0.405);
      expect((carbs * 4) / kcal).toBeGreaterThanOrEqual(0.445);
      expect((carbs * 4) / kcal).toBeLessThanOrEqual(0.605);
    },
  );
});
