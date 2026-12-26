import type { State } from "@/lib/balans";

/**
 * What this device last saw in the cloud. Kept in the same stored value as the local state, so the
 * two can never describe different moments. Comparing against it tells which side changed an entry.
 */
export interface SyncBase {
  /** Account the local data belongs to. */
  owner: string;
  /** Fingerprint per entry ("workouts/<id>", "habits/<date>", ...). Missing until the first sync. */
  items?: Record<string, string> | undefined;
}

export const ID_SECTIONS = [
  "meals",
  "workouts",
  "favorites",
  "templates",
  "customExercises",
  "mealPlan",
] as const;
export const DAY_SECTIONS = ["habits", "health"] as const;

/** JSON with sorted keys: the cloud database does not keep the key order. */
function canonical(v: unknown): string {
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  if (v && typeof v === "object") {
    const o = v as Record<string, unknown>;
    const keys = Object.keys(o)
      .filter((k) => o[k] !== undefined)
      .sort();
    return `{${keys.map((k) => `${JSON.stringify(k)}:${canonical(o[k])}`).join(",")}}`;
  }
  return JSON.stringify(v) ?? "null";
}

/** Short fingerprint (two 32-bit FNV-1a runs). Only used to spot changes, not for security. */
export function fingerprint(v: unknown): string {
  const s = canonical(v);
  let a = 0x811c9dc5;
  let b = 0x9747b28c;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    a = Math.imul(a ^ c, 0x01000193);
    b = Math.imul(b ^ c, 0x5bd1e995);
  }
  return (a >>> 0).toString(36) + (b >>> 0).toString(36);
}

export function baseOf(owner: string, s: Partial<State>): SyncBase {
  const items: Record<string, string> = {};
  if (s.profile) items["profile"] = fingerprint(s.profile);
  for (const k of ID_SECTIONS) for (const x of s[k] ?? []) items[`${k}/${x.id}`] = fingerprint(x);
  for (const x of s.body ?? []) items[`body/${x.date}`] = fingerprint(x);
  for (const k of DAY_SECTIONS)
    for (const [day, x] of Object.entries(s[k] ?? {})) items[`${k}/${day}`] = fingerprint(x);
  return { owner, items };
}
