import { describe, expect, it } from "vitest";
import { easeOutCubic, tweenValue } from "@/lib/tween";

describe("tweenValue", () => {
  it("starts at the old value and ends at the new value", () => {
    expect(tweenValue(2420, 1840, 0)).toBe(2420);
    expect(tweenValue(2420, 1840, 1)).toBe(1840);
  });
  it("moves quickly at first (ease-out)", () => {
    expect(easeOutCubic(0.5)).toBeGreaterThan(0.5);
  });
  it("clamps progress outside 0..1", () => {
    expect(tweenValue(10, 20, -1)).toBe(10);
    expect(tweenValue(10, 20, 2)).toBe(20);
  });
});
