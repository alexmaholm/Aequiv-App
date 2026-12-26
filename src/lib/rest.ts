import { useSyncExternalStore } from "react";
import type { Workout } from "@/lib/balans";

export const REST_PRESETS = [30, 60, 90, 120, 180] as const;
export const REST_STEP = 15;

/** Klampar vilotiden till 0–600 s i steg om 5 s. */
export function clampRest(sec: number): number {
  return Math.max(0, Math.min(600, Math.round(sec / 5) * 5));
}

/** Senast valda vilotid för en övning i tidigare pass, annars standardvärdet. */
export function rememberedRest(name: string, workouts: Workout[], fallback: number): number {
  for (let i = workouts.length - 1; i >= 0; i--) {
    const e = workouts[i]!.exercises.find((x) => x.name === name);
    if (e && typeof e.restSec === "number") return e.restSec;
  }
  return fallback;
}

/** The running rest. It counts towards a time of day, so it stays right while the app is paused. */
export interface ActiveRest {
  workoutId: string;
  exercise: number;
  endsAt: number;
}

/**
 * Where a change came from. Rests started on the watch buzz there and need no phone notification.
 * "expired" is a rest that ran out by itself: the signal is on its way and must not be taken back.
 */
export type RestSource = "phone" | "watch" | "expired";

const REST_KEY = "aequiv:rest";
let active: ActiveRest | null | undefined;
const listeners = new Set<(source: RestSource) => void>();

function loadRest(): ActiveRest | null {
  try {
    const r = JSON.parse(localStorage.getItem(REST_KEY) ?? "null") as ActiveRest | null;
    return r && typeof r.endsAt === "number" && r.endsAt > Date.now() ? r : null;
  } catch {
    return null;
  }
}

export function getActiveRest(): ActiveRest | null {
  if (active === undefined) active = loadRest();
  return active;
}

export function setActiveRest(rest: ActiveRest | null, source: RestSource = "phone"): void {
  if (rest === null && getActiveRest() === null) return;
  active = rest;
  try {
    if (rest) localStorage.setItem(REST_KEY, JSON.stringify(rest));
    else localStorage.removeItem(REST_KEY);
  } catch {
    // Storage full or blocked: the rest still runs while the app is open.
  }
  listeners.forEach((l) => l(source));
}

export function subscribeRest(cb: (source: RestSource) => void): () => void {
  listeners.add(cb);
  return () => {
    listeners.delete(cb);
  };
}

export const useActiveRest = (): ActiveRest | null =>
  useSyncExternalStore(subscribeRest, getActiveRest, () => null);

/** Whole seconds left, never below 0. */
export const restLeft = (rest: ActiveRest, now: number): number =>
  Math.max(0, Math.ceil((rest.endsAt - now) / 1000));

/** A rest starting now, or null when rest is off for the exercise. */
export const restFor = (
  workoutId: string,
  exercise: number,
  seconds: number,
  now = Date.now(),
): ActiveRest | null =>
  seconds > 0 ? { workoutId, exercise, endsAt: now + seconds * 1000 } : null;
