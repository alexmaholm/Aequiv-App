import { FrontBody } from "@/components/FrontFigure";
import type { J, P } from "@/components/figureKit";
import { anatomyOf, BACK, FLOW, FRONT, TONE, type Region, type Tone } from "@/lib/bodyMap";
import type { Muscle } from "@/lib/exercises";
import type { Region as Anatomy } from "@/lib/muscleRegions";

/** Standing at ease, arms a little out so the sides of the torso show. */
const STANDING: Record<J, P> = {
  head: [50, 15],
  sh: [50, 27],
  hip: [50, 55],
  el: [57.5, 40.5],
  ha: [60.5, 52.5],
  el2: [42.5, 40.5],
  ha2: [39.5, 52.5],
  kn: [53, 73],
  ft: [53.6, 90],
  kn2: [47, 73],
  ft2: [46.4, 90],
};
/**
 * The same clay as the exercise figure, a few shades nearer the card, so lime, amber, coral and the
 * foreground colour all stand out on it in both themes.
 */
const MAP_SKIN = "color-mix(in oklab, var(--foreground) 34%, var(--card))";
const MAP_HAIR = "color-mix(in oklab, var(--foreground) 24%, var(--card))";
const EASE = "transition-[fill,opacity] duration-600 ease-[cubic-bezier(0.16,1,0.3,1)]";

/**
 * The body with each muscle group coloured by state, drawn as the same figure that performs the
 * exercises, from the front or the back. The text next to it carries the same information.
 */
export function BodyFigure({
  regions = FRONT,
  tone,
  className,
  label,
}: {
  regions?: Region[] | undefined;
  tone: (muscle: Muscle) => Tone;
  className?: string | undefined;
  label?: string | undefined;
}) {
  const view = regions === BACK || regions.some((r) => r.m === "rygg") ? "back" : "front";
  const groupOf = new Map<Anatomy, Muscle>();
  for (const { m } of regions) for (const a of anatomyOf(view, m)) groupOf.set(a, m);
  // Every muscle of the view is drawn; an untrained one is see-through, so a change fades in.
  const paint = (a: Anatomy) => {
    const m = groupOf.get(a);
    if (!m) return undefined;
    const t = tone(m);
    return `${TONE[t].fill} ${t === "ny" ? "opacity-0" : "opacity-90"} ${EASE} ${FLOW[m] ?? ""}`;
  };
  return (
    <svg
      viewBox="32 7 36 86"
      className={className}
      {...(label ? { role: "img", "aria-label": label } : { "aria-hidden": true })}
    >
      <FrontBody
        a={STANDING}
        regions={[]}
        t={1}
        grip="open"
        armSide={1}
        legSide={1}
        back={view === "back"}
        paint={paint}
        skin={MAP_SKIN}
        hair={MAP_HAIR}
      />
    </svg>
  );
}
