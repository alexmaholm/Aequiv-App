import { recoveryStatus, type Muscle } from "@/lib/exercises";

/** Example week for the start screen. It uses the app's own recovery rule. */
export const DEMO_DAYS = [
  "Måndag",
  "Tisdag",
  "Onsdag",
  "Torsdag",
  "Fredag",
  "Lördag",
  "Söndag",
] as const;
const PLAN: Muscle[][] = [["ben"], [], ["bröst", "axlar"], ["armar", "bål"], ["ben"], [], []];

export function demoTone(muscle: Muscle, day: number): "redo" | "snart" | "vila" {
  for (let d = day; d >= 0; d--) if (PLAN[d]!.includes(muscle)) return recoveryStatus(day - d).tone;
  return "redo";
}

export const demoTrained = (day: number): Muscle[] => PLAN[day] ?? [];
