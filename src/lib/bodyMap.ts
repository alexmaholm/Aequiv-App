import type { Muscle } from "@/lib/exercises";

import type { Region as Anatomy } from "@/lib/muscleRegions";

/** A muscle group shown on the body map. The figure draws its anatomy (see `anatomyOf`). */
export type Region = { m: Muscle };

export const FRONT: Region[] = [
  { m: "axlar" },
  { m: "bröst" },
  { m: "armar" },
  { m: "bål" },
  { m: "ben" },
];
export const BACK: Region[] = [
  { m: "axlar" },
  { m: "rygg" },
  { m: "armar" },
  { m: "rumpa" },
  { m: "ben" },
];

const ANATOMY: Record<"front" | "back", Partial<Record<Muscle, Anatomy[]>>> = {
  front: {
    axlar: ["delts"],
    bröst: ["chest"],
    armar: ["biceps", "triceps", "forearms"],
    bål: ["abs", "obliques"],
    ben: ["quads", "adductors", "calves"],
  },
  back: {
    axlar: ["delts"],
    rygg: ["upperBack", "lats"],
    armar: ["triceps", "forearms"],
    rumpa: ["glutes"],
    ben: ["hamstrings", "calves"],
  },
};

/** The muscles that light up for a muscle group, seen from the front or the back. */
export function anatomyOf(view: "front" | "back", m: Muscle): Anatomy[] {
  return ANATOMY[view][m] ?? [];
}

/** Full class names, so Tailwind finds them. "ny" is a muscle that has not been trained yet. */
export const TONE = {
  ny: { fill: "fill-figure-idle", dot: "bg-figure-idle" },
  redo: { fill: "fill-primary", dot: "bg-primary" },
  snart: { fill: "fill-amber", dot: "bg-amber" },
  vila: { fill: "fill-coral", dot: "bg-coral" },
  /** What today's session trains (Hem). The foreground colour, so lime keeps meaning "ready". */
  mål: { fill: "fill-foreground", dot: "bg-foreground" },
} as const;
export type Tone = keyof typeof TONE;

/** A change travels down the body instead of switching everywhere at once. Full class names for Tailwind. */
export const FLOW: Partial<Record<Muscle, string>> = {
  bröst: "motion-safe:delay-50",
  rygg: "motion-safe:delay-50",
  armar: "motion-safe:delay-50",
  bål: "motion-safe:delay-100",
  rumpa: "motion-safe:delay-100",
  ben: "motion-safe:delay-150",
};
