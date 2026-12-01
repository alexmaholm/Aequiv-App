import { useState } from "react";
import type { Workout } from "@/lib/balans";
import { BodyFigure } from "@/components/BodyFigure";
import { BACK, FRONT, TONE, type Tone } from "@/lib/bodyMap";
import { MUSCLES, muscleRecovery, recoveryStatus, type Muscle } from "@/lib/exercises";

/** Front/back body map coloured by days since each muscle group was trained. */
export function MuscleMap({ workouts, today }: { workouts: Workout[]; today: string }) {
  const [side, setSide] = useState<"fram" | "bak">("fram");
  const rec = muscleRecovery(workouts, today);
  const days = (m: Muscle) => {
    const vals = [rec[m], rec.helkropp].filter((v): v is number => v !== undefined);
    return vals.length ? Math.min(...vals) : undefined;
  };
  const toneOf = (x: Muscle): Tone => {
    const d = days(x);
    return d === undefined ? "ny" : recoveryStatus(d).tone;
  };
  const regions = side === "fram" ? FRONT : BACK;
  const shown = [...new Set(regions.map((r) => r.m))];

  return (
    <section className="panel p-5" aria-label="Muskelkarta">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold">Muskelkarta</h2>
        <div className="flex gap-1">
          <button className="chip" aria-pressed={side === "fram"} onClick={() => setSide("fram")}>
            Fram
          </button>
          <button className="chip" aria-pressed={side === "bak"} onClick={() => setSide("bak")}>
            Bak
          </button>
        </div>
      </div>
      <div className="mt-4 flex items-center gap-5">
        <BodyFigure
          regions={regions}
          tone={toneOf}
          className="h-72 w-32 shrink-0"
          label={`Muskelkarta ${side}sida`}
        />
        <ul className="flex-1 divide-y divide-border text-sm">
          {shown.map((m) => {
            const st = recoveryStatus(days(m));
            return (
              <li key={m} className="flex items-center gap-2 py-2">
                <span
                  className={`h-2.5 w-2.5 shrink-0 rounded-full ${TONE[toneOf(m)].dot}`}
                  aria-hidden
                />
                <span className="font-medium">{MUSCLES.find((x) => x.value === m)?.label}</span>
                <span className="ml-auto text-right text-xs text-muted-foreground">{st.label}</span>
              </li>
            );
          })}
        </ul>
      </div>
      <div className="mt-3 flex gap-3 text-xs text-muted-foreground">
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-primary" aria-hidden />
          Redo
        </span>
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-amber" aria-hidden />
          Återhämtar
        </span>
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-coral" aria-hidden />
          Vila
        </span>
      </div>
    </section>
  );
}
