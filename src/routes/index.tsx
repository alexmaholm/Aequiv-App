import { useToday } from "@/hooks/use-today";
import { haptic } from "@/lib/haptics";
import { PageHeader } from "@/components/PageHeader";
import { BodyToday } from "@/components/BodyToday";
import { Meter } from "@/components/Meter";
import { RecoveryMeals } from "@/components/RecoveryMeals";
import { useTweenNumber } from "@/hooks/use-tween-number";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Droplets, Dumbbell, Plus, Play, ChevronRight } from "lucide-react";
import { AppShell, PageLoading } from "@/components/AppShell";
import { StartScreen } from "@/components/StartScreen";
import { isPro } from "@/lib/tiers";
import { NATIVE_BUILD } from "@/lib/nativeBuild";
import { muscleSentence, targetMuscles } from "@/lib/exercises";
import { TodayFigure } from "@/components/TodayFigure";
import {
  GLASS_ML,
  KIND_LABEL,
  macroTargets,
  prettyDate,
  sumMacros,
  update,
  useBalans,
  type MacroTargets,
} from "@/lib/balans";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Aequiv – mat, träning och återhämtning" },
      {
        name: "description",
        content:
          "Planera och följ träning, nutrition och återhämtning på ett ställe – kalibrerat efter dig.",
      },
      { property: "og:title", content: "Aequiv – mat, träning och återhämtning" },
      {
        property: "og:description",
        content: "Din dag med mat, träning och vila samlat på ett ställe.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Index,
});

function Index() {
  const s = useBalans();
  if (!s)
    return (
      <div className="p-6">
        <PageLoading />
      </div>
    );
  if (!s.profile) return <StartScreen />;
  return (
    <AppShell>
      <Today />
    </AppShell>
  );
}

function Today() {
  const s = useBalans();
  const p = s?.profile;
  const today = useToday();
  if (!s || !p) return null;
  const meals = s.meals.filter((m) => m.date === today);
  const workout = s.workouts.find((w) => w.date === today);
  const pro = isPro(s);
  const targets = workout ? targetMuscles(workout.exercises) : [];
  const h = s.habits[today] ?? { water: 0 };
  const setWater = (water: number) => {
    void haptic("light");
    update((st) => ({
      ...st,
      habits: { ...st.habits, [today]: { ...h, water: Math.max(0, water) } },
    }));
  };
  const target = macroTargets(p, s.body.at(-1)?.weight);
  const eaten = sumMacros(meals);
  const waterL = (h.water * GLASS_ML) / 1000;
  const waterGoalL = (p.waterGoal * GLASS_ML) / 1000;
  const doneEx = workout?.exercises.filter((e) => e.done).length ?? 0;
  const finished = [...s.workouts]
    .reverse()
    .find((w) => w.date === today && w.status === "klart" && w.kind !== "vila");
  // A glass is 0,25 l, so one decimal would round 0,75 up to 0,8.
  const fmt = (n: number) =>
    n.toLocaleString("sv-SE", { minimumFractionDigits: 1, maximumFractionDigits: 2 });

  return (
    <div className="space-y-4">
      <PageHeader title="Idag" sub={prettyDate(today)} />

      <BodyToday workouts={s.workouts} today={today} pro={pro} />

      <EnergyToday eaten={eaten} target={target} today={today} showKcal={!p.hideCalories} />

      <section className="panel @container p-5" aria-label="Dagens pass">
        <div className="flex items-center justify-between">
          <p className="label-xs">Dagens pass</p>
          {workout && (
            <p className="telemetry text-xs text-muted-foreground">
              {doneEx}/{workout.exercises.length}
            </p>
          )}
        </div>
        <div className="mt-2 flex items-center gap-5">
          {/* PRO already shows the body with recovery colours at the top of Hem. */}
          {!pro && targets.length > 0 && <TodayFigure muscles={targets} />}
          <div className="min-w-0 flex-1">
            <h2 className="text-xl font-semibold tracking-tight">
              {workout ? workout.title : "Ingen träning planerad"}
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {workout
                ? `${KIND_LABEL[workout.kind]} · ${workout.durationMin} min · ${workout.exercises.length} moment`
                : "Vilodag – eller logga ett eget pass."}
            </p>
            {!pro && targets.length > 0 && (
              <p className="mt-3 text-sm">
                <span className="text-muted-foreground">Tränar </span>
                {muscleSentence(targets)}
              </p>
            )}
          </div>
        </div>
        <Link
          to="/traning"
          search={{ starta: workout?.id }}
          replace={NATIVE_BUILD}
          className={`mt-4 flex min-h-12 items-center justify-center gap-2 rounded-lg font-semibold ${
            workout?.status === "klart"
              ? "border border-border text-foreground"
              : "bg-primary text-primary-foreground"
          }`}
        >
          {workout?.status === "klart" ? null : workout ? (
            <Play className="h-4 w-4" aria-hidden />
          ) : (
            <Dumbbell className="h-4 w-4" aria-hidden />
          )}
          {workout ? (workout.status === "klart" ? "Visa pass" : "Starta pass") : "Logga pass"}
        </Link>
      </section>

      <RecoveryMeals profile={p} workout={finished} date={today} />

      <section className="panel p-5" aria-label="Vätska">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Droplets className="h-4 w-4 text-muted-foreground" aria-hidden />
            <p className="label-xs">Vätska</p>
          </div>
          <p className="telemetry text-sm">
            {fmt(waterL)}
            <span className="text-muted-foreground"> / {fmt(waterGoalL)} L</span>
          </p>
        </div>
        <Meter value={h.water / Math.max(1, p.waterGoal)} className="mt-3 h-1" color="bg-chart-3" />
        <div className="mt-4 grid grid-cols-3 gap-2">
          <button
            onClick={() => setWater(h.water - 1)}
            className="min-h-11 rounded-lg border telemetry text-sm text-muted-foreground"
            aria-label="Ta bort ett glas"
          >
            −250
          </button>
          <button
            onClick={() => setWater(h.water + 1)}
            className="min-h-11 rounded-lg border telemetry text-sm"
          >
            +250 ml
          </button>
          <button
            onClick={() => setWater(h.water + 2)}
            className="min-h-11 rounded-lg border telemetry text-sm"
          >
            +500 ml
          </button>
        </div>
      </section>

      <Link
        to="/mat"
        search={{ ny: true }}
        replace={NATIVE_BUILD}
        className="panel flex min-h-14 items-center justify-between px-5 transition-colors active:bg-muted"
      >
        <span className="flex items-center gap-3">
          <span className="flex h-7 w-7 items-center justify-center rounded-md border">
            <Plus className="h-4 w-4 text-muted-foreground" aria-hidden />
          </span>
          <span className="text-sm font-medium">Logga måltid</span>
        </span>
        <ChevronRight className="h-4 w-4 text-muted-foreground" aria-hidden />
      </Link>
    </div>
  );
}

/** Energy left today. The number and the bar count on from what was last shown, also after logging on another tab. */
function EnergyToday({
  eaten,
  target,
  today,
  showKcal,
}: {
  eaten: MacroTargets;
  target: MacroTargets;
  today: string;
  showKcal: boolean;
}) {
  const kcalLeft = Math.max(0, target.kcal - eaten.kcal);
  const kcalPct = Math.min(100, Math.round((eaten.kcal / Math.max(1, target.kcal)) * 100));
  const kcalShown = useTweenNumber(kcalLeft, `kcal-${today}`);
  return (
    <section className="panel p-5" aria-label={showKcal ? "Energi idag" : "Näring idag"}>
      {showKcal ? (
        <>
          <div className="flex items-start justify-between">
            <div>
              <p className="label-xs">Kvar idag</p>
              <p className="telemetry mt-1 text-5xl font-semibold">
                {kcalShown.toLocaleString("sv-SE")}
                <span className="ml-1 text-base font-normal text-muted-foreground">kcal</span>
              </p>
            </div>
            <p className="telemetry text-sm text-muted-foreground">{kcalPct} %</p>
          </div>
          <Meter value={1 - kcalShown / Math.max(1, target.kcal)} className="mt-4 h-1.5" />
        </>
      ) : (
        <p className="label-xs">Dagens näring</p>
      )}
      <dl className={`grid grid-cols-3 gap-4 ${showKcal ? "mt-5" : "mt-3"}`}>
        {(
          [
            ["Protein", eaten.protein, target.protein],
            ["Kolhydrater", eaten.carbs, target.carbs],
            ["Fett", eaten.fat, target.fat],
          ] as const
        ).map(([l, v, t]) => (
          <div key={l}>
            <dt className="label-xs">{l}</dt>
            <dd className="telemetry mt-1 text-lg">
              {v}
              <span className="text-muted-foreground">/{t} g</span>
            </dd>
            <Meter value={v / Math.max(1, t)} className="mt-2 h-1" color="bg-foreground/70" />
          </div>
        ))}
      </dl>
    </section>
  );
}
