import { PRIMARY, patternFor, setupFor, variantFor, type Pattern } from "@/components/ExerciseDemo";
import { EXERCISES, type ExercisePreset } from "@/lib/exercises";

/** One 3D clip, rendered in Blender by tools/figure3d, and the exercises that show it. */
export interface ClipEntry {
  key: string;
  slug: string;
  pattern: Pattern;
  variant: string | null;
  gear: string;
  incline: boolean;
  decline: boolean;
  machine: boolean;
  primary: string;
  exercises: { id: string; name: string }[];
}

type ClipSource = Pick<ExercisePreset, "name" | "muscle" | "eq">;

/** Exercises with the same movement, variant and equipment share a clip. */
export function clipKey(ex: ClipSource): string {
  const s = setupFor(ex);
  const tags = `${s.incline ? "-incline" : ""}${s.decline ? "-decline" : ""}${s.machine ? "-machine" : ""}`;
  return `${patternFor(ex)}.${variantFor(ex) ?? "base"}.${s.gear}${tags}`;
}

export function clipSlug(key: string): string {
  return key
    .toLowerCase()
    .replace(/å|ä/g, "a")
    .replace(/ö/g, "o")
    .replace(/\./g, "--")
    .replace(/[^a-z0-9-]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

export function clipManifest(list: ExercisePreset[] = EXERCISES): ClipEntry[] {
  const byKey = new Map<string, ClipEntry>();
  for (const ex of list) {
    const key = clipKey(ex);
    const found = byKey.get(key);
    if (found) {
      found.exercises.push({ id: ex.id, name: ex.name });
      continue;
    }
    const s = setupFor(ex);
    const pattern = patternFor(ex);
    byKey.set(key, {
      key,
      slug: clipSlug(key),
      pattern,
      variant: variantFor(ex),
      gear: s.gear,
      incline: !!s.incline,
      decline: !!s.decline,
      machine: !!s.machine,
      primary: PRIMARY[pattern],
      exercises: [{ id: ex.id, name: ex.name }],
    });
  }
  return [...byKey.values()].sort(
    (a, b) => b.exercises.length - a.exercises.length || a.key.localeCompare(b.key),
  );
}

/** Finished clips in src/assets/clips, by file name (slug plus .mp4 or .jpg). */
export const CLIP_FILES: Record<string, string> = Object.fromEntries(
  Object.entries(
    import.meta.glob<string>("../assets/clips/*.{mp4,jpg}", {
      eager: true,
      query: "?url",
      import: "default",
    }),
  ).map(([path, url]) => [path.slice(path.lastIndexOf("/") + 1), url]),
);

/**
 * Exercises that share a clip's key but are done with another grip, on one side, or in another machine.
 * They keep the drawn figure until they have a clip of their own.
 */
export const OWN_FORM: ReadonlySet<string> = new Set([
  "armhävningar-med-smalt-grepp",
  "breda-armhävningar",
  "diamantarmhävningar",
  "archer-armhävningar",
  "latsdrag-med-smalt-grepp",
  "latsdrag-med-underhandsgrepp",
  "enarms-latsdrag",
  "ettbens-glute-bridge",
  "frog-pumps",
  "alternerande-bicepscurls",
  "zottmancurl",
  "omvänd-curl",
  "curls-med-ez-stång",
  "trap-bar-marklyft",
  "raka-bens-marklyft",
  "rackmarklyft",
  "triceps-pushdown-med-rep",
  "triceps-pushdown-med-underhandsgrepp",
  "enarms-triceps-pushdown",
  "assisterade-chins",
  "chins-med-underhandsgrepp",
  "chins-med-neutralt-grepp",
  "smithmaskin-bänkpress",
  "bänkpress-med-smalt-grepp",
  "hantelpress-med-neutralt-grepp",
  "enarms-hantelpress",
  "smithmaskin-lutande-press",
  "enbens-bencurl",
  "enbens-bensträck",
  "enbens-benpress",
  "benpress-med-smal-fotställning",
  "gående-utfall",
  "utfallshopp",
  "utfallssteg-på-stället",
  "push-press",
  "viking-press",
  "enarms-axelpress",
  "superman-med-armlyft",
  "ryggresning-på-golvet",
  "tricepsdips-med-raka-ben",
  "ettbens-tåhävningar",
  "cykelcrunches",
  "hängande-knälyft-med-rotation",
  "höftlyft-i-smithmaskin",
  "hollow-rock",
  "saxsparkar",
  "planka-på-raka-armar",
  "sidoplanka-med-höftlyft",
  "skivstångsrodd-med-underhandsgrepp",
  "enarms-kabelrodd",
  "jm-press",
  "bältesknäböj",
  "hälhöjd-goblet-squat",
]);

/** The clip and its first frame, or null when the exercise has none (own exercises, unfinished ones, OWN_FORM). */
export function clipFor(
  ex: ClipSource & { id?: string | undefined; custom?: boolean | undefined },
  files: Record<string, string> = CLIP_FILES,
): { video: string; poster: string } | null {
  if (ex.custom || (ex.id && OWN_FORM.has(ex.id))) return null;
  const slug = clipSlug(clipKey(ex));
  const video = files[`${slug}.mp4`];
  const poster = files[`${slug}.jpg`];
  return video && poster ? { video, poster } : null;
}
