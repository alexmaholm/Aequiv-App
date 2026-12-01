import { describe, expect, it } from "vitest";
import { weekMonthLabel } from "@/lib/weekLabel";

describe("månad ovanför veckan", () => {
  it("visar dagens månad när veckan börjar i månaden före", () => {
    expect(weekMonthLabel("2026-11-30", "2026-12-01")).toBe("december 2026");
    expect(weekMonthLabel("2026-11-30", "2026-11-30")).toBe("november 2026");
  });
  it("visar månaden som har flest dagar för andra veckor", () => {
    expect(weekMonthLabel("2026-11-30", "2026-12-20")).toBe("december 2026");
    expect(weekMonthLabel("2026-12-28", "2026-12-20")).toBe("december 2026");
  });
});
