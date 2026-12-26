import type { DayHabits, State, Workout } from "@/lib/balans";
import { fingerprint } from "@/lib/syncBase";
import { pickSubscription } from "@/lib/tiers";

/**
 * Merges the local state with the cloud copy without losing entries on either side.
 *
 * `base` holds fingerprints of what this device last saw in the cloud (see syncBase.ts):
 * - An entry changed on one side only: the changed copy wins, also when it was changed offline.
 * - An entry deleted on one side and untouched on the other stays deleted.
 * - Changed on both sides: the local copy wins, but workouts keep the copy with the most done and
 *   days keep the highest counts.
 *
 * Without a base (first sync on this device) the cloud copy wins, with the same rules for workouts
 * and days, and nothing is treated as deleted.
 */

type WithId = { id: string };
type Items = Record<string, string> | undefined;
/** Picks between two copies that differ. `preferred` is local with a base, otherwise the cloud. */
type Resolve<T> = (preferred: T, other: T) => T;

function mergeList<T>(
  section: string,
  remote: T[] | undefined,
  local: T[] | undefined,
  key: (x: T) => string,
  base: Items,
  resolve: Resolve<T> = (p) => p,
  print: (x: T) => string = fingerprint,
): T[] {
  const mine = new Map((local ?? []).map((x) => [key(x), x]));
  const theirs = new Set((remote ?? []).map(key));
  const seen = (x: T) => base?.[`${section}/${key(x)}`];
  const out: T[] = [];
  for (const r of remote ?? []) {
    const l = mine.get(key(r));
    const was = seen(r);
    const hr = print(r);
    if (l === undefined) {
      if (was !== hr) out.push(r); // unchanged since we saw it: deleted on this device
      continue;
    }
    const hl = print(l);
    if (hl === hr || hl === was) out.push(r);
    else if (hr === was) out.push(l);
    else out.push(base ? resolve(l, r) : resolve(r, l));
  }
  for (const l of local ?? []) if (!theirs.has(key(l)) && seen(l) !== print(l)) out.push(l); // else deleted elsewhere
  return out;
}

export const unionById = <T extends WithId>(remote: T[] | undefined, local: T[] | undefined) =>
  mergeList("", remote, local, (x) => x.id, undefined);

export const unionByKey = <T>(
  remote: T[] | undefined,
  local: T[] | undefined,
  key: (x: T) => string,
) => mergeList("", remote, local, key, undefined);

function mergeDays<T>(
  section: string,
  remote: Record<string, T> | undefined,
  local: Record<string, T> | undefined,
  base: Items,
  resolve: Resolve<T>,
): Record<string, T> {
  return Object.fromEntries(
    mergeList<[string, T]>(
      section,
      Object.entries(remote ?? {}),
      Object.entries(local ?? {}),
      ([day]) => day,
      base,
      ([day, p], [, o]) => [day, resolve(p, o)],
      ([, value]) => fingerprint(value),
    ),
  );
}

/** How much of a workout is done. Finished always beats planned. */
const progressOf = (w: Workout) =>
  (w.status === "klart" ? 1e6 : 0) +
  w.exercises.reduce(
    (n, e) => n + (e.log ? e.log.filter((r) => r.done).length : e.done ? 1 : 0),
    0,
  );

const mostDone: Resolve<Workout> = (p, o) => (progressOf(o) > progressOf(p) ? o : p);

/** Fields from both copies, with the highest value for the given counters. */
function highest<T extends object>(...counters: (keyof T)[]): Resolve<T> {
  return (p, o) => {
    const out: T = { ...o, ...p };
    for (const k of counters)
      if (typeof o[k] === "number" && !((p[k] as number) >= (o[k] as number))) out[k] = o[k];
    return out;
  };
}

export function mergeStates(
  local: State,
  remote: Partial<State>,
  baseItems?: Record<string, string>,
): State {
  // A cloud copy without a profile is not a full copy, so nothing is read as deleted from it.
  const base = remote.profile ? baseItems : undefined;
  const list = <T extends WithId>(k: string, r?: T[], l?: T[], resolve?: Resolve<T>) =>
    mergeList(k, r, l, (x) => x.id, base, resolve);
  const localProfileChanged =
    base?.["profile"] !== undefined &&
    !!local.profile &&
    fingerprint(local.profile) !== base["profile"];
  return {
    ...local,
    profile: localProfileChanged ? local.profile : (remote.profile ?? local.profile),
    meals: list("meals", remote.meals, local.meals),
    workouts: list("workouts", remote.workouts, local.workouts, mostDone),
    favorites: list("favorites", remote.favorites, local.favorites),
    templates: list("templates", remote.templates, local.templates),
    customExercises: list("customExercises", remote.customExercises, local.customExercises),
    mealPlan: list("mealPlan", remote.mealPlan, local.mealPlan),
    body: mergeList("body", remote.body, local.body, (b) => b.date, base),
    habits: mergeDays("habits", remote.habits, local.habits, base, highest<DayHabits>("water")),
    health:
      remote.health || local.health
        ? mergeDays("health", remote.health, local.health, base, highest("steps", "activeKcal"))
        : undefined,
    subscription: pickSubscription(local.subscription, remote.subscription),
  };
}
