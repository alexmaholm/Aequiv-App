import { afterEach, describe, expect, it, vi } from "vitest";
import {
  clampRest,
  rememberedRest,
  restFor,
  restLeft,
  setActiveRest,
  subscribeRest,
} from "@/lib/rest";
import type { Workout } from "@/lib/balans";

describe("rest timer", () => {
  it("clamps between 0 and 600 s", () => {
    expect(clampRest(-15)).toBe(0);
    expect(clampRest(615)).toBe(600);
    expect(clampRest(75)).toBe(75);
  });
  it("remembers the last chosen rest per exercise", () => {
    const w = (sec: number): Workout => ({
      id: String(sec),
      date: "2026-11-01",
      title: "",
      kind: "styrka",
      durationMin: 30,
      status: "klart",
      exercises: [{ name: "Bänkpress", restSec: sec, done: true }],
    });
    expect(rememberedRest("Bänkpress", [w(60), w(150)], 45)).toBe(150);
    expect(rememberedRest("Latsdrag", [w(60)], 45)).toBe(45);
  });
});

describe("running rest", () => {
  afterEach(() => {
    vi.useRealTimers();
    setActiveRest(null);
  });

  it("is right after a pause, because it counts towards a time of day", () => {
    const rest = restFor("w1", 0, 90, 1_000_000)!;
    expect(restLeft(rest, 1_000_000 + 60_000)).toBe(30);
    expect(restLeft(rest, 1_000_000 + 200_000)).toBe(0);
  });

  it("does not start when rest is off", () => {
    expect(restFor("w1", 0, 0)).toBeNull();
  });

  it("tells listeners where the change came from", () => {
    const seen: string[] = [];
    const off = subscribeRest((source) => seen.push(source));
    setActiveRest(restFor("w1", 0, 90), "watch");
    setActiveRest(null);
    setActiveRest(null);
    off();
    expect(seen).toEqual(["watch", "phone"]);
  });

  it("forgets a stored rest that ended while the app was closed", async () => {
    localStorage.setItem(
      "aequiv:rest",
      JSON.stringify({ workoutId: "w1", exercise: 0, endsAt: Date.now() - 1 }),
    );
    vi.resetModules();
    const fresh = await import("@/lib/rest");
    expect(fresh.getActiveRest()).toBeNull();
  });
});
