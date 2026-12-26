import { revokeAiConsent } from "@/lib/ai-consent";
import type { SyncBase } from "@/lib/syncBase";
import { useSyncExternalStore } from "react";
import { round1 } from "@/lib/utils";

export type Goal = "energi" | "styrka" | "kondition" | "vanor" | "annat";
export type Level = "nybörjare" | "van" | "erfaren";
export type Equipment = "ingen" | "hantlar" | "gummiband" | "gym" | "kettlebell";
export type Diet = "allt" | "vegetariskt" | "veganskt" | "pescetariskt" | "glutenfritt";
export type Restriction = "gluten" | "laktos" | "mjolk" | "notter" | "soja" | "agg";
export const RESTRICTIONS: { value: Restriction; label: string }[] = [
  { value: "gluten", label: "Glutenfritt" },
  { value: "laktos", label: "Laktosfritt" },
  { value: "mjolk", label: "Mjölkfritt" },
  { value: "notter", label: "Utan nötter och jordnötter" },
  { value: "soja", label: "Utan soja" },
  { value: "agg", label: "Utan ägg" },
];
export const DIETS: { value: Diet; label: string }[] = [
  { value: "allt", label: "Äter det mesta" },
  { value: "vegetariskt", label: "Vegetariskt" },
  { value: "veganskt", label: "Veganskt" },
  { value: "pescetariskt", label: "Pescetariskt" },
  { value: "glutenfritt", label: "Glutenfritt" },
];
export type MealType = "frukost" | "lunch" | "middag" | "mellanmål";
export type WorkoutKind = "styrka" | "kondition" | "rörlighet" | "vila";

export interface Profile {
  name: string;
  goal: Goal;
  goalOther?: string | undefined;
  level?: Level | undefined;
  equipment: Equipment[];
  days: number[]; // 0=mån … 6=sön
  diet?: Diet | undefined;
  restrictions?: Restriction[] | undefined;
  sessionMin: number;
  hideCalories: boolean;
  waterGoal: number;
  trainingFocus?: import("@/lib/exercises").TrainingFocus | undefined;
  trainingWishes?: string | undefined;
  nutritionFocus?: NutritionFocus | undefined;
  /** Emoji avatar or data-URL photo */
  avatar?: string | undefined;
  tourSeen?: boolean | undefined;
  healthSync?: { calories: boolean; steps: boolean; weight: boolean } | undefined;
}

export interface Meal {
  id: string;
  date: string;
  type: MealType;
  name: string;
  amount: string;
  kcal?: number | undefined;
  protein?: number | undefined;
  carbs?: number | undefined;
  fat?: number | undefined;
  fiber?: number | undefined;
  sugar?: number | undefined;
  satFat?: number | undefined;
  salt?: number | undefined;
}

export interface Micros {
  fiber: number;
  sugar: number;
  satFat: number;
  salt: number;
}
/** Sums optional micronutrients; meals without values count as 0. */
export function sumMicros(meals: Pick<Meal, "fiber" | "sugar" | "satFat" | "salt">[]): Micros {
  const s = (k: keyof Micros) => Math.round(meals.reduce((a, m) => a + (m[k] ?? 0), 0) * 10) / 10;
  return { fiber: s("fiber"), sugar: s("sugar"), satFat: s("satFat"), salt: s("salt") };
}

export interface Favorite {
  id: string;
  name: string;
  amount: string;
  type: MealType;
  kcal?: number | undefined;
  protein?: number | undefined;
  carbs?: number | undefined;
  fat?: number | undefined;
}

export interface Exercise {
  name: string;
  sets?: number | undefined;
  reps?: number | undefined;
  timeSec?: number | undefined;
  restSec: number;
  done: boolean;
  weightKg?: number | undefined;
  /** Per-set log; when present, sets/weightKg/done are derived from it. */
  log?: SetEntry[] | undefined;
}

export type SetType = "normal" | "warmup" | "drop" | "failure";

export interface SetEntry {
  reps?: number | undefined;
  timeSec?: number | undefined;
  kg?: number | undefined;
  done: boolean;
  /** Missing means a normal working set. */
  type?: SetType | undefined;
}

export interface Workout {
  id: string;
  date: string;
  title: string;
  kind: WorkoutKind;
  durationMin: number;
  exercises: Exercise[];
  status: "planerat" | "klart";
  feeling?: number | undefined; // 1–5
  note?: string | undefined;
}

export interface DayHabits {
  water: number;
  produce?: number | undefined;
  sleepH?: number | undefined;
  recovery?: number | undefined; // 1–5
  restDay?: boolean | undefined; // medvetet vald vilodag – bryter inte streak
}

export interface CustomExercise {
  id: string;
  name: string;
  muscle: string;
  equipment: Equipment[];
  track: "vikt" | "reps" | "tid";
  note?: string | undefined;
}

export interface State {
  profile: Profile | null;
  meals: Meal[];
  favorites: Favorite[];
  workouts: Workout[];
  habits: Record<string, DayHabits>;
  body: { date: string; weight: number }[];
  customExercises: CustomExercise[];
  templates: import("@/lib/templates").WorkoutTemplate[];
  mealPlan: PlannedMeal[];
  /** Synced from Apple Health / Health Connect, per date. */
  health?: Record<string, { steps?: number; activeKcal?: number }> | undefined;
  /** Balans PRO membership (see src/lib/tiers.ts). */
  subscription?: import("@/lib/tiers").Subscription | undefined;
}

export interface PlannedMeal {
  id: string;
  date: string;
  type: MealType;
  name: string;
  kcal?: number | undefined;
  protein?: number | undefined;
}

const KEY = "balans:v1";
const empty: State = {
  profile: null,
  meals: [],
  favorites: [],
  workouts: [],
  habits: {},
  body: [],
  customExercises: [],
  templates: [],
  mealPlan: [],
};

let state: State | null = null;
const listeners = new Set<() => void>();

const arr = <T>(v: unknown, d: T[] = []): T[] => (Array.isArray(v) ? (v as T[]) : d);
const rKcal = (n: number | undefined) =>
  typeof n === "number" && Number.isFinite(n) ? Math.round(n) : n;
const rG = (n: number | undefined) => (typeof n === "number" && Number.isFinite(n) ? round1(n) : n);

/** Rounds every stored nutrition value so float noise (5.000000000000001) never reaches the screen. */
function roundMeal(m: Meal): Meal {
  return {
    ...m,
    kcal: rKcal(m.kcal),
    protein: rG(m.protein),
    carbs: rG(m.carbs),
    fat: rG(m.fat),
    fiber: rG(m.fiber),
    sugar: rG(m.sugar),
    satFat: rG(m.satFat),
    salt: rG(m.salt),
  };
}
function roundFavorite(f: Favorite): Favorite {
  return { ...f, kcal: rKcal(f.kcal), protein: rG(f.protein), carbs: rG(f.carbs), fat: rG(f.fat) };
}
function roundPlanned(p: PlannedMeal): PlannedMeal {
  return { ...p, kcal: rKcal(p.kcal), protein: rG(p.protein) };
}
/** Fills missing fields in saved/synced data so older or partial states never crash a page. */
export function normalizeState(raw: Partial<State> | null | undefined): State {
  const r = raw ?? {};
  const p = r.profile as Partial<Profile> | null | undefined;
  return {
    ...empty,
    ...r,
    meals: arr<Meal>(r.meals).map(roundMeal),
    favorites: arr<Favorite>(r.favorites).map(roundFavorite),
    workouts: arr(r.workouts),
    // Oldest first, so the last entry is always the latest weight.
    body: [...arr<State["body"][number]>(r.body)].sort((a, b) =>
      a.date < b.date ? -1 : a.date > b.date ? 1 : 0,
    ),
    customExercises: arr(r.customExercises),
    templates: arr(r.templates),
    mealPlan: arr<PlannedMeal>(r.mealPlan).map(roundPlanned),
    habits: r.habits && typeof r.habits === "object" ? r.habits : {},
    profile: p
      ? ({
          ...p,
          name: p.name ?? "",
          goal: p.goal ?? ("energi" as Goal),
          equipment: arr(p.equipment, ["ingen"] as Equipment[]),
          days: arr(p.days, [0, 2, 4]),
          restrictions: arr(p.restrictions),
          sessionMin: Number.isFinite(p.sessionMin) ? p.sessionMin! : 25,
          hideCalories: !!p.hideCalories,
          waterGoal: Number.isFinite(p.waterGoal) && p.waterGoal! > 0 ? p.waterGoal! : 8,
        } as Profile)
      : null,
  } as State;
}

/** Last seen cloud copy (see syncBase.ts). Stored with the state but never part of it. */
let syncBase: SyncBase | null = null;
/** False while the latest change could not be written to the device. */
let saved = true;

function load(): State {
  if (state) return state;
  try {
    const raw = localStorage.getItem(KEY);
    const { _sync, ...data } = (raw ? JSON.parse(raw) : {}) as Partial<State> & {
      _sync?: SyncBase | null;
    };
    state = raw ? normalizeState(data) : empty;
    syncBase = _sync ?? null;
  } catch {
    state = empty;
  }
  return state ?? empty;
}

function persist(): boolean {
  try {
    localStorage.setItem(KEY, JSON.stringify(syncBase ? { ...load(), _sync: syncBase } : load()));
    saved = true;
  } catch {
    saved = false;
  }
  return saved;
}

/** Returns false when the change could not be saved on the device (storage full or blocked). */
export function update(fn: (s: State) => State): boolean {
  state = normalizeState(fn(load()));
  const ok = persist();
  listeners.forEach((l) => l());
  return ok;
}

/** Clears everything on this device: the log, who it belongs to and the AI permission. */
export function resetAll() {
  localStorage.removeItem(KEY);
  revokeAiConsent();
  state = empty;
  syncBase = null;
  saved = true;
  listeners.forEach((l) => l());
}

export function getSyncBase(): SyncBase | null {
  load();
  return syncBase;
}

/** Remembers the cloud copy last seen. `write: false` when a state change follows and saves both. */
export function setSyncBase(base: SyncBase, write = true) {
  load();
  syncBase = base;
  if (write) persist();
}

/** True while the latest changes are not saved on the device. */
export function useStorageFull(): boolean {
  return useSyncExternalStore(
    subscribeState,
    () => !saved,
    () => false,
  );
}

/** Current state snapshot (used by cloud sync). */
export function getState(): State {
  return load();
}

/** Replace the whole state, e.g. with data restored from the cloud. */
export function replaceState(next: Partial<State>) {
  update(() => normalizeState(next));
}

export function subscribeState(cb: () => void) {
  listeners.add(cb);
  return () => {
    listeners.delete(cb);
  };
}

/** Returns null during server render / before hydration. */
export function useBalans(): State | null {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => load(),
    () => null,
  );
}

export const uid = () => Math.random().toString(36).slice(2, 10);

export function dateKey(d = new Date()) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}
export function addDays(key: string, n: number) {
  const [y = 0, m = 1, d = 1] = key.split("-").map(Number);
  return dateKey(new Date(y, m - 1, d + n));
}
export function weekdayIndex(key: string) {
  const [y = 0, m = 1, d = 1] = key.split("-").map(Number);
  return (new Date(y, m - 1, d).getDay() + 6) % 7;
}
export const WEEKDAYS = ["Mån", "Tis", "Ons", "Tor", "Fre", "Lör", "Sön"];
export function prettyDate(key: string) {
  const [y = 0, m = 1, d = 1] = key.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("sv-SE", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

export const MEAL_TYPES: MealType[] = ["frukost", "lunch", "middag", "mellanmål"];
export const MEAL_LABEL: Record<MealType, string> = {
  frukost: "Frukost",
  lunch: "Lunch",
  middag: "Middag",
  mellanmål: "Mellanmål",
};

/* ---------------- Träningsgenerator ---------------- */

type Lib = { name: string; eq: Equipment[]; time?: boolean };
const LIB: Record<Exclude<WorkoutKind, "vila">, Lib[]> = {
  styrka: [
    { name: "Knäböj", eq: ["ingen"] },
    { name: "Armhävningar", eq: ["ingen"] },
    { name: "Utfallssteg", eq: ["ingen"] },
    { name: "Planka", eq: ["ingen"], time: true },
    { name: "Glute bridge", eq: ["ingen"] },
    { name: "Hantelrodd", eq: ["hantlar", "gym"] },
    { name: "Axelpress med hantlar", eq: ["hantlar", "gym"] },
    { name: "Rumänsk marklyft", eq: ["hantlar", "gym", "kettlebell"] },
    { name: "Kettlebellsving", eq: ["kettlebell"] },
    { name: "Bandrodd", eq: ["gummiband"] },
    { name: "Bänkpress", eq: ["gym"] },
    { name: "Latsdrag", eq: ["gym"] },
  ],
  kondition: [
    { name: "Jumping jacks", eq: ["ingen"], time: true },
    { name: "Höga knän", eq: ["ingen"], time: true },
    { name: "Mountain climbers", eq: ["ingen"], time: true },
    { name: "Burpees i lugnt tempo", eq: ["ingen"], time: true },
    { name: "Skridskohopp", eq: ["ingen"], time: true },
    { name: "Roddmaskin", eq: ["gym"], time: true },
    { name: "Kettlebellsving", eq: ["kettlebell"], time: true },
  ],
  rörlighet: [
    { name: "Katt och ko", eq: ["ingen"], time: true },
    { name: "Höftöppnare", eq: ["ingen"], time: true },
    { name: "Bröstryggsrotation", eq: ["ingen"], time: true },
    { name: "Hamstringsstretch", eq: ["ingen"], time: true },
    { name: "Barnets position", eq: ["ingen"], time: true },
    { name: "Djup knäböj-håll", eq: ["ingen"], time: true },
  ],
};

export const KIND_LABEL: Record<WorkoutKind, string> = {
  styrka: "Styrka",
  kondition: "Kondition",
  rörlighet: "Rörlighet",
  vila: "Vilodag",
};

export function generateWorkout(opts: {
  kind: WorkoutKind;
  level: Level;
  equipment: Equipment[];
  minutes: number;
  date: string;
}): Workout {
  const { kind, level, minutes, date } = opts;
  if (kind === "vila") {
    return {
      id: uid(),
      date,
      title: "Vila & återhämtning",
      kind,
      durationMin: 20,
      status: "planerat",
      exercises: [
        { name: "Lugn promenad", timeSec: 900, restSec: 0, done: false },
        { name: "Andningsövning", timeSec: 300, restSec: 0, done: false },
      ],
    };
  }
  const eq = new Set<Equipment>(["ingen", ...opts.equipment]);
  const pool = LIB[kind].filter((e) => e.eq.some((x) => eq.has(x)));
  const count = Math.max(3, Math.min(pool.length, Math.round(minutes / 6)));
  const shuffled = [...pool].sort(() => Math.random() - 0.5).slice(0, count);
  const lvl = level === "nybörjare" ? 0 : level === "van" ? 1 : 2;
  const exercises: Exercise[] = shuffled.map((e) =>
    e.time || kind !== "styrka"
      ? {
          name: e.name,
          sets: kind === "rörlighet" ? 1 : 2 + lvl,
          timeSec: kind === "rörlighet" ? 60 : 30 + lvl * 10,
          restSec: kind === "rörlighet" ? 15 : 30,
          done: false,
        }
      : {
          name: e.name,
          sets: 2 + lvl,
          reps: [10, 10, 8][lvl],
          restSec: 60 + lvl * 15,
          done: false,
        },
  );
  const titles: Record<Exclude<WorkoutKind, "vila">, string[]> = {
    styrka: ["Helkropp styrka", "Stark bas", "Styrka & stabilitet"],
    kondition: ["Pulshöjare", "Intervaller light", "Energiboost"],
    rörlighet: ["Mjuk rörlighet", "Lätt i kroppen", "Stretch & andning"],
  };
  return {
    id: uid(),
    date,
    title: titles[kind][Math.floor(Math.random() * 3)] ?? KIND_LABEL[kind],
    kind,
    durationMin: minutes,
    exercises,
    status: "planerat",
  };
}

function kindForGoal(goal: Goal, i: number): WorkoutKind {
  const cycles: Record<Goal, WorkoutKind[]> = {
    styrka: ["styrka", "rörlighet", "styrka", "kondition"],
    kondition: ["kondition", "styrka", "kondition", "rörlighet"],
    energi: ["kondition", "rörlighet", "styrka"],
    vanor: ["rörlighet", "styrka", "kondition"],
    annat: ["styrka", "kondition", "rörlighet"],
  };
  const c = cycles[goal];
  return c[i % c.length] ?? "rörlighet";
}

/** Shared eligibility rule for any dish (suggestions, recipes). */
export function dishEligible(
  diets: Diet[],
  contains: Restriction[] | undefined,
  diet: Diet | undefined,
  restrictions: Restriction[] = [],
) {
  return (
    contains !== undefined &&
    diets.includes(diet ?? "allt") &&
    restrictions.every((r) => !contains.includes(r))
  );
}

/* ---------------- Återhämtningsguide: vad kroppen behöver efter passet ---------------- */

export type NutrientKey =
  "protein" | "kolhydrater" | "elektrolyter" | "vatska" | "magnesium" | "antioxidanter" | "omega3";
interface Source {
  name: string;
  contains: Restriction[];
  animal?: "kott" | "fisk" | "mejeri" | "agg";
}
const mk = (name: string, contains: Restriction[] = [], animal?: Source["animal"]): Source =>
  animal ? { name, contains, animal } : { name, contains };
const NUTRIENT_SOURCES: Record<NutrientKey, { title: string; sources: Source[] }> = {
  protein: {
    title: "Protein",
    sources: [
      mk("Kvarg", ["mjolk", "laktos"], "mejeri"),
      mk("Ägg", ["agg"], "agg"),
      mk("Kyckling", [], "kott"),
      mk("Lax", [], "fisk"),
      mk("Tonfisk", [], "fisk"),
      mk("Tofu", ["soja"]),
      mk("Linser"),
      mk("Kikärtor"),
      mk("Keso", ["mjolk", "laktos"], "mejeri"),
      mk("Edamamebönor", ["soja"]),
      mk("Tempeh", ["soja"]),
      mk("Räkor", [], "fisk"),
      mk("Laktosfri kvarg", ["mjolk"], "mejeri"),
    ],
  },
  kolhydrater: {
    title: "Kolhydrater",
    sources: [
      mk("Banan"),
      mk("Havregryn", ["gluten"]),
      mk("Ris"),
      mk("Potatis"),
      mk("Sötpotatis"),
      mk("Fullkornspasta", ["gluten"]),
      mk("Bär"),
      mk("Quinoa"),
      mk("Russin"),
      mk("Rågbröd", ["gluten"]),
      mk("Glutenfria havregryn"),
    ],
  },
  elektrolyter: {
    title: "Vätska & elektrolyter",
    sources: [
      mk("Kokosvatten"),
      mk("Vatten med en nypa salt"),
      mk("Mineralvatten"),
      mk("Banan (kalium)"),
      mk("Buljong"),
      mk("Apelsin"),
      mk("Avokado (kalium)"),
      mk("Sportdryck vid långa pass"),
    ],
  },
  vatska: {
    title: "Vätska",
    sources: [
      mk("Vatten"),
      mk("Mineralvatten"),
      mk("Vattenmelon"),
      mk("Gurka"),
      mk("Örtte"),
      mk("Citronvatten"),
    ],
  },
  magnesium: {
    title: "Magnesium för vila & sömn",
    sources: [
      mk("Pumpafrön"),
      mk("Mandlar", ["notter"]),
      mk("Havregryn", ["gluten"]),
      mk("Spenat"),
      mk("Mörk choklad"),
      mk("Bönor"),
      mk("Cashewnötter", ["notter"]),
      mk("Solrosfrön"),
    ],
  },
  antioxidanter: {
    title: "Antioxidanter",
    sources: [
      mk("Blåbär"),
      mk("Körsbär"),
      mk("Spenat"),
      mk("Paprika"),
      mk("Broccoli"),
      mk("Granatäpple"),
      mk("Grönkål"),
      mk("Tomat"),
    ],
  },
  omega3: {
    title: "Omega-3",
    sources: [
      mk("Lax", [], "fisk"),
      mk("Makrill", [], "fisk"),
      mk("Chiafrön"),
      mk("Linfrön"),
      mk("Valnötter", ["notter"]),
      mk("Rapsolja"),
      mk("Sill", [], "fisk"),
    ],
  },
};

function sourceEligible(src: Source, diet: Diet | undefined, restrictions: Restriction[]) {
  const d = diet ?? "allt";
  if (d === "veganskt" && src.animal) return false;
  if (d === "vegetariskt" && (src.animal === "kott" || src.animal === "fisk")) return false;
  if (d === "pescetariskt" && src.animal === "kott") return false;
  if (d === "glutenfritt" && src.contains.includes("gluten")) return false;
  return restrictions.every((r) => !src.contains.includes(r));
}

export interface GuideItem {
  key: NutrientKey;
  title: string;
  why: string;
  sources: string[];
}
export interface GuideInput {
  profile: Profile;
  workout: Workout | undefined;
  eaten: MacroTargets;
  target: MacroTargets;
  hour: number;
  waterGlasses: number;
  /** Changes the rotation of sources ("Nya förslag"). */
  shuffle?: number;
}

/** Personal post-workout guide: what to prioritise now and good sources, based on workout, today's intake and time of day. */
export function recoveryGuide({
  profile,
  workout,
  eaten,
  target,
  hour,
  waterGlasses,
  shuffle = 0,
}: GuideInput): GuideItem[] {
  if (!workout || workout.status !== "klart" || workout.kind === "vila") return [];
  const proteinLeft = Math.max(0, target.protein - eaten.protein);
  const carbsLeft = Math.max(0, target.carbs - eaten.carbs);
  const long = workout.durationMin >= 45;
  const evening = hour >= 19;
  const items: { key: NutrientKey; prio: number; why: string }[] = [];
  const add = (key: NutrientKey, prio: number, why: string) => items.push({ key, prio, why });

  if (workout.kind === "styrka") {
    if (proteinLeft > 0)
      add(
        "protein",
        10,
        `Bygger upp musklerna efter passet. Du har ca ${proteinLeft} g kvar till dagens mål.`,
      );
    else
      add(
        "antioxidanter",
        6,
        "Proteinmålet är redan nått – färgglada grönsaker och bär stöttar återhämtningen.",
      );
    add(
      "kolhydrater",
      carbsLeft > 50 ? 8 : 5,
      carbsLeft > 50
        ? "Fyller på energin i musklerna – du har ätit lite kolhydrater hittills idag."
        : "Lite kolhydrater tillsammans med proteinet hjälper musklerna att återhämta sig.",
    );
  } else if (workout.kind === "kondition") {
    add(
      "kolhydrater",
      carbsLeft > 50 ? 10 : 8,
      `Fyller på energidepåerna efter ${workout.durationMin} min kondition.`,
    );
    add(
      "elektrolyter",
      long ? 9 : 7,
      long
        ? "Längre pass = mer svett. Ersätt salt och kalium tillsammans med vätskan."
        : "Ersätt vätskan och saltet du svettats ut.",
    );
    if (proteinLeft > 20)
      add("protein", 5, "En portion protein hjälper även efter konditionsträning.");
  } else {
    add("vatska", 7, "Återfukta kroppen efter rörlighetspasset.");
    add("antioxidanter", 6, "Bär och grönt ger mikronäring som stöttar kroppen.");
  }
  if (evening)
    add(
      "magnesium",
      7,
      "Kvällspass – välj något lättsmält. Magnesium kan bidra till avslappning inför natten.",
    );
  if (
    waterGlasses < Math.max(3, Math.round(profile.waterGoal / 2)) &&
    !items.some((i) => i.key === "elektrolyter" || i.key === "vatska")
  )
    add("vatska", 8, `Du har druckit ${waterGlasses} glas idag – drick lite extra nu.`);
  if (workout.kind === "styrka" && !evening && proteinLeft === 0)
    add("omega3", 4, "Fett av god kvalitet kompletterar en bra träningsdag.");

  const seed =
    [...(workout.id + workout.date)].reduce((a, c) => a + c.charCodeAt(0), 0) + shuffle * 3;
  return items
    .sort((a, b) => b.prio - a.prio)
    .slice(0, 3)
    .map((it, idx) => {
      const n = NUTRIENT_SOURCES[it.key];
      const ok = n.sources
        .filter((src) => sourceEligible(src, profile.diet, profile.restrictions ?? []))
        .map((src) => src.name);
      const start = ok.length ? (seed + idx * 5) % ok.length : 0;
      const picked = [...ok.slice(start), ...ok.slice(0, start)].slice(0, 4);
      return { key: it.key, title: n.title, why: it.why, sources: picked };
    });
}

/** Zero-friction start: strong defaults so new users reach the app in one tap; everything is editable in Settings. */
export function quickStartProfile(name = ""): Profile {
  return {
    name: name.trim(),
    goal: "styrka",
    level: "van",
    equipment: ["gym"],
    days: [0, 2, 4],
    sessionMin: 40,
    hideCalories: false,
    waterGoal: 8,
    diet: "allt",
    restrictions: [],
  };
}

/* ---------------- Onboarding: skapa plan + exempeldata ---------------- */

/** New users start with no history: only upcoming planned workouts from today, no meals, habits or favorites. */
export function completeOnboarding(p: Profile) {
  const today = dateKey();
  const level = p.level ?? "nybörjare";
  const days = p.days.length ? p.days : [0, 2, 4];
  const workouts: Workout[] = [];
  let n = 0;
  for (let off = 0; off <= 7; off++) {
    const date = addDays(today, off);
    if (days.includes(weekdayIndex(date))) {
      workouts.push(
        generateWorkout({
          kind: kindForGoal(p.goal, n++),
          level,
          equipment: p.equipment,
          minutes: p.sessionMin,
          date,
        }),
      );
    }
  }
  update(() => ({
    profile: p,
    meals: [],
    favorites: [],
    workouts,
    habits: {},
    body: [],
    customExercises: [],
    templates: [],
    mealPlan: [],
  }));
}

/* ---------------- Tips ---------------- */

export function dayTip(w: Workout | undefined, mealsToday: Meal[]): string {
  if (!w || w.kind === "vila")
    return "Vilodagar är en del av träningen. Ät som vanligt, drick vatten och unna dig en promenad om kroppen vill.";
  if (w.status === "klart")
    return "Bra jobbat. En måltid med både protein och kolhydrater inom några timmar kan hjälpa återhämtningen.";
  if (mealsToday.length === 0)
    return "Många mår bra av ett lätt mellanmål 1–2 timmar före ett pass, till exempel en banan eller en yoghurt.";
  if (w.kind === "styrka")
    return "Inför styrkepass kan det kännas bra att ha ätit en vanlig måltid några timmar innan. Lyssna på din kropp.";
  return "Inför konditionspass passar något lättsmält. Ta med en vattenflaska och värm upp lugnt.";
}

/* ---------------- Livsmedelsbas & makron ---------------- */

export type Unit = "g" | "dl" | "msk" | "st";
export interface Food {
  name: string;
  /** Per 100 g */
  kcal: number;
  protein: number;
  carbs: number;
  fat: number;
  /** Grams per unit */
  units: Partial<Record<Unit, number>>;
  contains: Restriction[];
  animal?: "kott" | "fisk" | "mejeri" | "agg" | undefined;
}

export const FOODS: Food[] = [
  {
    name: "Havregryn",
    kcal: 370,
    protein: 13,
    carbs: 59,
    fat: 7,
    units: { g: 1, dl: 35 },
    contains: ["gluten"],
  },
  {
    name: "Glutenfria havregryn",
    kcal: 370,
    protein: 13,
    carbs: 59,
    fat: 7,
    units: { g: 1, dl: 35 },
    contains: [],
  },
  {
    name: "Mellanmjölk",
    kcal: 46,
    protein: 3.5,
    carbs: 4.8,
    fat: 1.5,
    units: { g: 1, dl: 100 },
    contains: ["mjolk", "laktos"],
    animal: "mejeri",
  },
  {
    name: "Havredryck",
    kcal: 45,
    protein: 1,
    carbs: 7,
    fat: 1.5,
    units: { g: 1, dl: 100 },
    contains: [],
  },
  {
    name: "Kvarg naturell",
    kcal: 63,
    protein: 11,
    carbs: 4,
    fat: 0.2,
    units: { g: 1, dl: 110 },
    contains: ["mjolk", "laktos"],
    animal: "mejeri",
  },
  {
    name: "Grekisk yoghurt 2 %",
    kcal: 75,
    protein: 9,
    carbs: 4,
    fat: 2,
    units: { g: 1, dl: 105 },
    contains: ["mjolk", "laktos"],
    animal: "mejeri",
  },
  {
    name: "Ägg",
    kcal: 140,
    protein: 12.5,
    carbs: 0.5,
    fat: 10,
    units: { g: 1, st: 55 },
    contains: ["agg"],
    animal: "agg",
  },
  {
    name: "Banan",
    kcal: 95,
    protein: 1.1,
    carbs: 21,
    fat: 0.3,
    units: { g: 1, st: 120 },
    contains: [],
  },
  {
    name: "Äpple",
    kcal: 52,
    protein: 0.3,
    carbs: 12,
    fat: 0.2,
    units: { g: 1, st: 150 },
    contains: [],
  },
  {
    name: "Blåbär",
    kcal: 50,
    protein: 0.7,
    carbs: 10,
    fat: 0.6,
    units: { g: 1, dl: 65 },
    contains: [],
  },
  {
    name: "Kycklingfilé, tillagad",
    kcal: 150,
    protein: 30,
    carbs: 0,
    fat: 3,
    units: { g: 1, st: 130 },
    contains: [],
    animal: "kott",
  },
  {
    name: "Nötfärs 10 %, stekt",
    kcal: 215,
    protein: 26,
    carbs: 0,
    fat: 12,
    units: { g: 1 },
    contains: [],
    animal: "kott",
  },
  {
    name: "Lax, ugnsbakad",
    kcal: 200,
    protein: 22,
    carbs: 0,
    fat: 12,
    units: { g: 1, st: 125 },
    contains: [],
    animal: "fisk",
  },
  {
    name: "Tonfisk i vatten",
    kcal: 105,
    protein: 24,
    carbs: 0,
    fat: 1,
    units: { g: 1, st: 120 },
    contains: [],
    animal: "fisk",
  },
  { name: "Tofu", kcal: 125, protein: 13, carbs: 2, fat: 7, units: { g: 1 }, contains: ["soja"] },
  {
    name: "Kikärtor, kokta",
    kcal: 140,
    protein: 7,
    carbs: 18,
    fat: 2.5,
    units: { g: 1, dl: 70 },
    contains: [],
  },
  {
    name: "Röda linser, kokta",
    kcal: 115,
    protein: 9,
    carbs: 17,
    fat: 0.4,
    units: { g: 1, dl: 80 },
    contains: [],
  },
  {
    name: "Ris, kokt",
    kcal: 130,
    protein: 2.7,
    carbs: 28,
    fat: 0.3,
    units: { g: 1, dl: 65 },
    contains: [],
  },
  {
    name: "Pasta, kokt",
    kcal: 150,
    protein: 5.5,
    carbs: 30,
    fat: 0.9,
    units: { g: 1, dl: 45 },
    contains: ["gluten"],
  },
  {
    name: "Potatis, kokt",
    kcal: 75,
    protein: 1.8,
    carbs: 16,
    fat: 0.1,
    units: { g: 1, st: 80 },
    contains: [],
  },
  {
    name: "Quinoa, kokt",
    kcal: 120,
    protein: 4.4,
    carbs: 21,
    fat: 1.9,
    units: { g: 1, dl: 70 },
    contains: [],
  },
  {
    name: "Knäckebröd",
    kcal: 340,
    protein: 10,
    carbs: 60,
    fat: 2,
    units: { g: 1, st: 12 },
    contains: ["gluten"],
  },
  {
    name: "Fullkornsbröd",
    kcal: 245,
    protein: 9,
    carbs: 42,
    fat: 3.5,
    units: { g: 1, st: 35 },
    contains: ["gluten"],
  },
  {
    name: "Hårdost 17 %",
    kcal: 280,
    protein: 27,
    carbs: 0,
    fat: 17,
    units: { g: 1, st: 10 },
    contains: ["mjolk"],
    animal: "mejeri",
  },
  {
    name: "Smör",
    kcal: 740,
    protein: 0.5,
    carbs: 0.5,
    fat: 82,
    units: { g: 1, msk: 12 },
    contains: ["mjolk"],
    animal: "mejeri",
  },
  {
    name: "Rapsolja",
    kcal: 900,
    protein: 0,
    carbs: 0,
    fat: 100,
    units: { g: 1, msk: 9 },
    contains: [],
  },
  {
    name: "Jordnötssmör",
    kcal: 600,
    protein: 25,
    carbs: 13,
    fat: 50,
    units: { g: 1, msk: 16 },
    contains: ["notter"],
  },
  {
    name: "Mandlar",
    kcal: 600,
    protein: 21,
    carbs: 7,
    fat: 52,
    units: { g: 1, dl: 60 },
    contains: ["notter"],
  },
  {
    name: "Avokado",
    kcal: 160,
    protein: 2,
    carbs: 2,
    fat: 15,
    units: { g: 1, st: 140 },
    contains: [],
  },
  {
    name: "Broccoli",
    kcal: 35,
    protein: 3,
    carbs: 4,
    fat: 0.4,
    units: { g: 1, dl: 35 },
    contains: [],
  },
  {
    name: "Tomat",
    kcal: 20,
    protein: 0.9,
    carbs: 3,
    fat: 0.2,
    units: { g: 1, st: 100 },
    contains: [],
  },
  {
    name: "Morot",
    kcal: 40,
    protein: 0.9,
    carbs: 8,
    fat: 0.2,
    units: { g: 1, st: 70 },
    contains: [],
  },
  {
    name: "Hummus",
    kcal: 250,
    protein: 7,
    carbs: 14,
    fat: 18,
    units: { g: 1, msk: 15 },
    contains: [],
  },
];

export const UNIT_LABEL: Record<Unit, string> = { g: "g", dl: "dl", msk: "msk", st: "st" };

const DIET_EXCLUDES: Record<Diet, NonNullable<Food["animal"]>[]> = {
  allt: [],
  glutenfritt: [],
  vegetariskt: ["kott", "fisk"],
  pescetariskt: ["kott"],
  veganskt: ["kott", "fisk", "mejeri", "agg"],
};

/** Foods eligible for the profile's diet and restrictions (same rules as meal suggestions). */
export function foodsFor(diet: Diet | undefined, restrictions: Restriction[] = [], query = "") {
  const d = diet ?? "allt";
  const r = d === "glutenfritt" ? [...restrictions, "gluten" as Restriction] : restrictions;
  const q = query.trim().toLowerCase();
  return FOODS.filter(
    (f) =>
      !(f.animal && DIET_EXCLUDES[d].includes(f.animal)) &&
      r.every((x) => !f.contains.includes(x)) &&
      (!q || f.name.toLowerCase().includes(q)),
  );
}

export function portion(food: Food, qty: number, unit: Unit) {
  const grams = qty * (food.units[unit] ?? 1);
  const k = grams / 100;
  const r1 = (n: number) => Math.round(n * k * 10) / 10;
  return {
    grams,
    kcal: Math.round(food.kcal * k),
    protein: r1(food.protein),
    carbs: r1(food.carbs),
    fat: r1(food.fat),
  };
}

export interface MacroTargets {
  kcal: number;
  protein: number;
  carbs: number;
  fat: number;
}
export type NutritionFocus = "muskler" | "forma" | "energi" | "balans";
export const NUTRITION_FOCUS: { value: NutritionFocus; label: string; hint: string }[] = [
  { value: "muskler", label: "Bygga muskler", hint: "Mer protein och lite extra energi" },
  {
    value: "forma",
    label: "Forma kroppen i lugn takt",
    hint: "Litet, snällt underskott med mycket protein",
  },
  { value: "energi", label: "Mer vardagsenergi", hint: "Jämn energi med fokus på kolhydrater" },
  { value: "balans", label: "Goda vanor", hint: "Balanserad grund att må bra på" },
];
/** Focus chosen in Mat, or derived from the onboarding goal. */
export function nutritionFocusOf(p: Profile): NutritionFocus {
  return (
    p.nutritionFocus ??
    (p.goal === "styrka" ? "muskler" : p.goal === "energi" ? "energi" : "balans")
  );
}
/**
 * Daily targets. Every number has a source, or is marked as an assumption. See REVIEW.md V5.
 *
 * Resting energy: Henry 2005 (the equations NNR 2023 uses), weight only, 30–60 years. The profile has
 * no sex or age, so the men's and women's equations are averaged (assumption).
 * Daily life: NNR 2023 gives 1.4 for a sedentary and 1.6 for a moderately active day. Training is
 * added separately, so the middle value 1.5 is used (assumption).
 * Training: 3.5 MET for strength work with 8–15 reps (2024 Adult Compendium, 02054), minus resting.
 * Protein: 1.4–2.0 g/kg for people who train (ISSN 2017), with no further muscle gain above about
 * 1.6 g/kg (Morton 2018). Capped at 30 % of energy, so high body weights do not get extreme targets.
 * Surplus: 15 %, about 1,400–1,700 kJ for 70–90 kg, at the low end of the 1,500–2,000 kJ that Slater
 * 2019 reports (the paper says the exact surplus is unknown). Deficit: 15 %, a gentle choice (assumption).
 * Fat and carbohydrates are chosen to stay within NNR 2023, 25–40 % and 45–60 % of energy. The tests
 * check that, and that no target falls below 1,200 kcal.
 */
const FOCUS_RULES: Record<
  NutritionFocus,
  { energy: number; proteinPerKg: number; fatShare: number }
> = {
  muskler: { energy: 1.15, proteinPerKg: 1.8, fatShare: 0.27 },
  forma: { energy: 0.85, proteinPerKg: 2, fatShare: 0.25 },
  energi: { energy: 1, proteinPerKg: 1.4, fatShare: 0.29 },
  balans: { energy: 1, proteinPerKg: 1.4, fatShare: 0.3 },
};
const KCAL_PER_MJ = 239;
const DAILY_LIFE_PAL = 1.5;
const TRAINING_NET_MET = 2.5;
const MAX_PROTEIN_SHARE = 0.3;

/** Estimated resting energy in kcal per day: the mean of Henry's equations for men and women. */
export function restingKcal(weightKg: number): number {
  const men = 0.0592 * weightKg + 2.48;
  const women = 0.0407 * weightKg + 2.9;
  return ((men + women) / 2) * KCAL_PER_MJ;
}

/** Daily targets from latest weight (default 70 kg), planned training and nutrition focus. */
export function macroTargets(profile: Profile, weightKg?: number): MacroTargets {
  const w = weightKg && weightKg > 30 ? weightKg : 70;
  const rule = FOCUS_RULES[nutritionFocusOf(profile)];
  const trainingHours = (profile.days.length * profile.sessionMin) / 60;
  const training = (TRAINING_NET_MET * w * trainingHours) / 7;
  const need = restingKcal(w) * DAILY_LIFE_PAL + training;
  const kcal = Math.round((need * rule.energy) / 10) * 10;
  const protein = Math.round(Math.min(w * rule.proteinPerKg, (kcal * MAX_PROTEIN_SHARE) / 4));
  const fat = Math.round((kcal * rule.fatShare) / 9);
  const carbs = Math.max(0, Math.round((kcal - protein * 4 - fat * 9) / 4));
  return { kcal, protein, carbs, fat };
}

export function sumMacros(meals: Meal[]): MacroTargets {
  const r = (n: number) => Math.round(n);
  return {
    kcal: r(meals.reduce((a, m) => a + (m.kcal ?? 0), 0)),
    protein: r(meals.reduce((a, m) => a + (m.protein ?? 0), 0)),
    carbs: r(meals.reduce((a, m) => a + (m.carbs ?? 0), 0)),
    fat: r(meals.reduce((a, m) => a + (m.fat ?? 0), 0)),
  };
}

export const GLASS_ML = 250;

export type MacroKey = "protein" | "carbs" | "fat";
/** Friendly, non-judgmental progress line per macro. Returns null before anything is logged. */
export function macroFeedback(key: MacroKey, eaten: number, target: number): string | null {
  if (eaten <= 0 || target <= 0) return null;
  const pct = Math.round((eaten / target) * 100);
  const msg = {
    protein: ["Proteinmålet nått – bra för återhämtningen.", "av proteinet nått – fint på väg."],
    carbs: [
      "Kolhydratmålet nått – bra energipåfyllning för dagen.",
      "av kolhydraterna – energi på väg in.",
    ],
    fat: [
      "Fettmålet nått – bra med fetter idag.",
      "av fettet – gott om utrymme kvar för bra fetter.",
    ],
  }[key];
  return pct >= 100 ? msg[0]! : `${pct} % ${msg[1]}`;
}
