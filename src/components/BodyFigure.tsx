import { BODY_JAW, BODY_MUSCLES, BODY_OUTLINE } from "@/components/bodyShapes";
import { anatomyOf, BACK, FLOW, FRONT, TONE, type Region, type Tone } from "@/lib/bodyMap";
import type { Muscle } from "@/lib/exercises";
import type { Region as Anatomy } from "@/lib/muscleRegions";

/** The gap between two muscles: every shape is edged in the body's colour. 1 px at 128 px tall. */
const GAP = 1.6;
const EASE = "transition-[fill] duration-600 ease-[cubic-bezier(0.16,1,0.3,1)]";

/**
 * The body from the front or the back, with each muscle group coloured by state. The text next to
 * it carries the same information.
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
  const paint = (a: Anatomy) => {
    const m = groupOf.get(a);
    return m ? `${TONE[tone(m)].fill} ${EASE} ${FLOW[m] ?? ""}` : TONE.ny.fill;
  };
  return (
    <svg
      viewBox="-43 -1 86 202"
      className={className}
      {...(label ? { role: "img", "aria-label": label } : { "aria-hidden": true })}
    >
      <g className="stroke-figure" strokeWidth={GAP} strokeLinejoin="round">
        <path d={BODY_OUTLINE} className="fill-figure" />
        {BODY_MUSCLES[view].map(({ region, d }) => (
          <path key={d} d={d} className={paint(region)} />
        ))}
        {/* The edge again, on top, so it stays even where a muscle reaches it. */}
        <path d={BODY_OUTLINE} fill="none" />
        {view === "front" && (
          <path d={BODY_JAW} fill="none" className="stroke-card" strokeLinecap="round" />
        )}
      </g>
    </svg>
  );
}
