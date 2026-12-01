import { Link } from "@tanstack/react-router";
import { ChevronRight } from "lucide-react";
import { BodyFigure } from "@/components/BodyFigure";
import { BACK, FRONT, type Tone } from "@/lib/bodyMap";
import type { Workout } from "@/lib/balans";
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
  const rest = list("vila", "snart");
  const ready = list("redo");
  if (!rest && !ready) return null;

  return (
    <Link
      to="/traning"
      className="panel flex items-center gap-5 p-5 transition-colors active:bg-muted"
      aria-label={`Kroppen idag. ${rest ? `Vila eller återhämta: ${rest}. ` : ""}${ready ? `Redo: ${ready}.` : ""}`}
    >
      <span className="flex shrink-0 gap-1">
        <BodyFigure tone={tone} className="h-28 w-12" />
        <BodyFigure regions={BACK} tone={tone} className="h-28 w-12" />
      </span>
      <span className="min-w-0 flex-1 space-y-2 text-sm">
        <span className="label-xs block">Kroppen idag</span>
        {rest && (
          <span className="block">
            <span className="block text-muted-foreground">Låt vila</span>
            {rest}
          </span>
        )}
        {ready && (
          <span className="block">
            <span className="block text-muted-foreground">Redo</span>
            {ready}
          </span>
        )}
      </span>
      <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
    </Link>
  );
}
