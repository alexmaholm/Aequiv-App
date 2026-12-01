import { BODY, FRONT, TONE, type Region, type Tone } from "@/lib/bodyMap";
import type { Muscle } from "@/lib/exercises";

/** The body with each muscle group coloured by state. The text next to it carries the same information. */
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
  return (
    <svg
      viewBox="10 4 80 186"
      className={className}
      {...(label ? { role: "img", "aria-label": label } : { "aria-hidden": true })}
    >
      <path d={BODY} className="fill-muted" />
      {regions.map((r) => (
        <path
          key={r.m}
          d={r.d}
          className={`${TONE[tone(r.m)].fill} stroke-muted transition-[fill] duration-400`}
          strokeWidth="1"
          strokeLinejoin="round"
        />
      ))}
    </svg>
  );
}
