import { act, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useToday } from "@/hooks/use-today";

afterEach(() => vi.useRealTimers());

it("follows the date when the app stays open past midnight", () => {
  vi.useFakeTimers({ now: new Date(2026, 11, 26, 23, 59, 50) });
  const { result } = renderHook(() => useToday());
  expect(result.current).toBe("2026-12-26");
  act(() => void vi.advanceTimersByTime(30_000));
  expect(result.current).toBe("2026-12-27");
});
