import { describe, expect, it } from "vitest";
import { rootFontSize, textScale, TEXT_SCALE_MAX, TEXT_SCALE_MIN } from "@/lib/textSize";

describe("textstorlek i apparna", () => {
  it("följer systemets storlek, med standard som 1", () => {
    expect(textScale(17)).toBe(1);
    expect(textScale(21)).toBe(1.24);
    expect(rootFontSize(1)).toBe("");
    expect(rootFontSize(1.24)).toBe("19.84px");
  });
  it("stannar inom gränserna, även för tillgänglighetsstorlekar", () => {
    expect(textScale(53)).toBe(TEXT_SCALE_MAX);
    expect(textScale(12)).toBe(TEXT_SCALE_MIN);
    expect(textScale(Number.NaN)).toBe(1);
  });
});
