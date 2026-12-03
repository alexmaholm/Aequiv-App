import type { Muscle } from "@/lib/exercises";

/** Muscles the exercise figure can light up. */
export type Region =
  | "chest"
  | "upperBack"
  | "lats"
  | "delts"
  | "biceps"
  | "triceps"
  | "forearms"
  | "abs"
  | "obliques"
  | "glutes"
  | "quads"
  | "hamstrings"
  | "calves"
  | "adductors";

/**
 * Which muscles light up in an exercise demo: from the primary and secondary muscle group, with the
 * exercise name telling apart the cases a group alone cannot (an arm curl from a leg curl, a press
 * from a pull, a hinge from a squat).
 */
export function regionsFor(
  ex: { name: string; muscle: Muscle; secondary?: Muscle | undefined },
  pattern: string,
): Region[] {
  const n = `${ex.name} ${pattern}`.toLowerCase();
  const has = (re: RegExp) => re.test(n);
  const legCurl = has(/bencurl|lårcurl|nordic|leg ?curl/);
  const wrist = has(/wrist|handled|farmers|suitcase|carry/);
  const armCurl = !legCurl && !wrist && has(/curl/);
  const calf = has(/tåhäv|calf/);
  const hinge = has(/marklyft|rdl|good ?morning|rumänsk|stiff|hinge|kettlebell ?swing/);
  const adductor = has(/adduktor|sumo|copenhagen|kosack/);
  const twist = has(/twist|rotation|vedhugg|pallof|sidoböj|side ?bend|windmill|sidoplank/);
  const backExt = has(/ryggres|hyperext|superman/);
  const legExt = has(/bensträck|leg ?ext/);
  const pull = has(/rodd|row|drag|chin|pull|face ?pull|vpull/);
  const armPress =
    has(
      /triceps|dips|press|extension|pushdown|armhävning|push-?up|kickback|skull|bench|pushup|ohp/,
    ) && !has(/benpress|leg ?press|slädpress|pallof/);

  const out = new Set<Region>();
  const add = (...r: Region[]) => r.forEach((x) => out.add(x));
  const group = (m: Muscle | undefined, main: boolean) => {
    switch (m) {
      case "bröst":
        add("chest");
        if (main) add("delts");
        if (armPress) add("triceps");
        break;
      case "rygg":
        if (hinge) add("hamstrings", "glutes", "upperBack");
        else if (backExt) add("upperBack", "glutes", "hamstrings");
        else add("lats", "upperBack");
        if (pull && main) add("biceps");
        break;
      case "axlar":
        // Shrugs work the trapezius, not the deltoids.
        if (has(/shrug|axelryck/)) {
          add("upperBack");
          break;
        }
        add("delts");
        if (has(/face ?pull|omvänd|reverse|rear|y-lyft|revfly|reardelt/)) add("upperBack");
        if (armPress && main) add("triceps");
        break;
      case "armar":
        if (wrist) add("forearms");
        else if (armCurl) add("biceps");
        else if (armPress) add("triceps");
        else add("biceps");
        if (has(/hammer|hammar|omvänd/) && armCurl) add("forearms");
        break;
      case "ben":
        if (calf) add("calves");
        else if (legCurl) add("hamstrings");
        else if (adductor && !has(/knäböj|marklyft/)) add("adductors");
        else if (legExt) add("quads");
        else if (hinge) add("hamstrings", "glutes");
        else add("quads", "glutes");
        break;
      case "rumpa":
        add("glutes");
        if (hinge) add("hamstrings");
        if (adductor) add("adductors");
        if (has(/knäböj|squat|utfall|lunge|step/)) add("quads");
        break;
      case "bål":
        if (twist) add("obliques");
        else add("abs");
        if (has(/sido|side/)) add("obliques");
        break;
      case "helkropp":
        if (wrist) add("forearms", "upperBack", "glutes");
        else add("quads", "glutes", "delts", "chest");
        break;
      case "kondition":
        add("quads", "glutes", "calves");
        break;
    }
  };
  group(ex.muscle, true);
  group(ex.secondary, false);
  return [...out];
}
