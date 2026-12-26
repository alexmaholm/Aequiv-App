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

type ClipSource = Pick<ExercisePreset, "name" | "muscle" | "eq"> & { id?: string | undefined };

/** Keys for exercises whose name would put them in the clip of another movement, grip or machine. */
export const OWN_KEY: Readonly<Record<string, string>> = {
  "armhävningar-med-smalt-grepp": "pushup.narrow.none",
  "breda-armhävningar": "pushup.wide.none",
  diamantarmhävningar: "pushup.diamond.none",
  "archer-armhävningar": "pushup.archer.none",
  "latsdrag-med-smalt-grepp": "vpull.closepulldown.cable",
  "latsdrag-med-underhandsgrepp": "vpull.underpulldown.cable",
  "enarms-latsdrag": "vpull.onearmpulldown.cable",
  "assisterade-chins": "vpull.assisted.none",
  "chins-med-underhandsgrepp": "vpull.underhand.none",
  "chins-med-neutralt-grepp": "vpull.neutral.none",
  "ettbens-glute-bridge": "bridge.oneleg.none",
  "glute-bridge-med-paus": "bridge.hold.none",
  "frog-pumps": "bridge.frog.none",
  "alternerande-bicepscurls": "curl.alternating.dumbbell",
  zottmancurl: "curl.zottman.dumbbell",
  "omvänd-curl": "curl.reverse.dumbbell",
  "curls-med-ez-stång": "curl.ez.barbell",
  "preacher-curls": "curl.preacher.barbell",
  "omvända-wrist-curls": "curl.wristreverse.dumbbell",
  "trap-bar-marklyft": "hinge.trapbar.barbell",
  "raka-bens-marklyft": "hinge.stiffleg.barbell",
  rackmarklyft: "hinge.rackpull.barbell",
  "kettlebell-sving-med-en-arm": "hinge.swingone.kettlebell",
  "triceps-pushdown-med-rep": "triceps.rope.cable",
  "triceps-pushdown-med-underhandsgrepp": "triceps.underhand.cable",
  "enarms-triceps-pushdown": "triceps.onearm.cable",
  "smithmaskin-bänkpress": "bench.smith.barbell",
  "smithmaskin-lutande-press": "bench.smith.barbell-incline",
  "bänkpress-med-smalt-grepp": "bench.closegrip.barbell",
  "hantelpress-med-neutralt-grepp": "bench.neutral.dumbbell",
  "enarms-hantelpress": "bench.onearm.dumbbell",
  "enbens-bencurl": "legcurl.oneleg.none",
  "enbens-bensträck": "legext.oneleg.none",
  "enbens-benpress": "legpress.oneleg.none",
  "benpress-med-smal-fotställning": "legpress.narrow.none",
  "gående-utfall": "lunge.walking.none",
  utfallshopp: "lunge.jump.none",
  "utfallssteg-på-stället": "lunge.splitjack.none",
  "push-press": "ohp.pushpress.barbell",
  "viking-press": "ohp.viking.none-machine",
  "enarms-axelpress": "ohp.onearm.dumbbell",
  "hantelthrusters-med-en-arm": "ohp.thrusterone.dumbbell",
  "man-makers": "ohp.manmaker.dumbbell",
  "superman-med-armlyft": "superman.armpull.none",
  "ryggresning-på-golvet": "superman.backraise.none",
  "tricepsdips-med-raka-ben": "benchdip.straight.none",
  "ettbens-tåhävningar": "calf.oneleg.none",
  cykelcrunches: "core.bicycle.none",
  "hängande-knälyft-med-rotation": "hang.kneetwist.none",
  "höftlyft-i-smithmaskin": "hipthrust.smith.barbell",
  "ettbens-höftlyft": "hipthrust.oneleg.none",
  "höftlyft-i-maskin": "hipthrust.base.none-machine",
  "hollow-rock": "hollow.rock.none",
  "bird-dog-med-hållning": "birddog.hold.none",
  saxsparkar: "legraise.scissors.none",
  "planka-på-raka-armar": "plank.straight.none",
  "sidoplanka-med-höftlyft": "plank.sidedip.none",
  "skivstångsrodd-med-underhandsgrepp": "row.underhand.barbell",
  "enarms-kabelrodd": "seatedrow.onearm.cable",
  "jm-press": "skullcrusher.jmpress.barbell",
  bältesknäböj: "squat.belt.none",
  pausknäböj: "squat.pause.barbell",
  "hälhöjd-goblet-squat": "squat.heelgoblet.kettlebell",
  "suitcase-carry": "shrug.suitcase.dumbbell",
  kosackknäböj: "sidelunge.cossack.none",
  "höga-knän": "cardio.highknees.none",
  "löpband-intervaller": "cardio.treadmill.none",
  "powerwalk-med-lutning": "cardio.inclinewalk.none",
  sprintintervaller: "cardio.sprint.none",
  "shuttle-run": "cardio.sprint.none",
  backintervaller: "cardio.hill.none",
  stairmaster: "cardio.stairmaster.none",
  "assault-bike": "bike.assault.none",
  "seal-jacks": "jack.seal.none",
  "burpees-med-armhävning": "burpee.pushup.none",
  "lutande-bröstpress-i-maskin": "machinepress.incline.none",
  "glute-kickback-i-maskin": "glute.kickback.cable",
  "glidande-bencurl": "ballcurl.slide.none",
  "sittande-tåhävningar": "seatedcalf.base.dumbbell",
  roddintervaller: "ergrow.base.none-machine",
};

/** Exercises with the same movement, variant and equipment share a clip. */
export function clipKey(ex: ClipSource): string {
  const own = ex.id ? OWN_KEY[ex.id] : undefined;
  if (own) return own;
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
      variant: key.split(".")[1]!.replace(/^base$/, "") || null,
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

/** The clip and its first frame, or null when the exercise has none (own exercises, unfinished ones). */
export function clipFor(
  ex: ClipSource & { custom?: boolean | undefined },
  files: Record<string, string> = CLIP_FILES,
): { video: string; poster: string } | null {
  if (ex.custom) return null;
  const slug = clipSlug(clipKey(ex));
  const video = files[`${slug}.mp4`];
  const poster = files[`${slug}.jpg`];
  return video && poster ? { video, poster } : null;
}
