import { Link } from "@tanstack/react-router";
import { ChevronRight } from "lucide-react";
import { BodyFigure } from "@/components/BodyFigure";
import { BACK, FRONT, TONE, type Tone } from "@/lib/bodyMap";
import type { Workout } from "@/lib/balans";
import { NATIVE_BUILD } from "@/lib/nativeBuild";
import { MUSCLES, muscleRecovery, recoveryStatus, type Muscle } from "@/lib/exercises";

const SHOWN = [...new Set([...FRONT, ...BACK].map((r) => r.m))];

/** Today's body at a glance on the home screen. Part of PRO, like the full muscle map it links to. */
export function BodyToday({
  workouts,
  today,
  pro,
}: {
  workouts: Workout[];
  today: string;
  pro: boolean;
}) {
  if (!pro) return null;
  const rec = muscleRecovery(workouts, today);
  const tone = (m: Muscle): Tone => {
    const days = [rec[m], rec.helkropp].filter((d): d is number => d !== undefined);
    return days.length ? recoveryStatus(Math.min(...days)).tone : "ny";
  };
  const list = (...tones: Tone[]) =>
    SHOWN.filter((m) => tones.includes(tone(m)))
      .map((m) => MUSCLES.find((x) => x.value === m)?.label ?? m)
      .join(", ");
  const rows = (
    [
      ["vila", "Vila"],
      ["snart", "Återhämtar"],
      ["redo", "Redo"],
    ] as const
  )
    .map(([tone, label]) => ({ tone, label, muscles: list(tone) }))
    .filter((r) => r.muscles);
  if (rows.length === 0) return null;

  return (
    <Link
      to="/traning"
      replace={NATIVE_BUILD}
      className="panel flex items-center gap-5 p-5 transition-colors active:bg-muted"
      aria-label={`Kroppen idag. ${rows.map((r) => `${r.label}: ${r.muscles}.`).join(" ")}`}
    >
      <span className="flex shrink-0 gap-1">
        <BodyFigure tone={tone} className="h-44 w-[4.75rem]" />
        <BodyFigure regions={BACK} tone={tone} className="h-44 w-[4.75rem]" />
      </span>
      <span className="min-w-0 flex-1 space-y-3 text-sm">
        {rows.map((r) => (
          <span key={r.tone} className="block">
            <span className="flex items-center gap-2 text-muted-foreground">
              <span className={`h-2 w-2 rounded-full ${TONE[r.tone].dot}`} />
              {r.label}
            </span>
            <span className="mt-0.5 block">{r.muscles}</span>
          </span>
        ))}
      </span>
      <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
    </Link>
  );
}
