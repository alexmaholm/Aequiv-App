import { useEffect, useState } from "react";
import { BodyFigure } from "@/components/BodyFigure";
import { FRONT, TONE } from "@/lib/bodyMap";
import { MUSCLES } from "@/lib/exercises";
import { DEMO_DAYS, demoTone, demoTrained } from "@/lib/weekDemo";

const LAST = DEMO_DAYS.length - 1;
const LABEL = { vila: "Vila", snart: "Återhämtar", redo: "Redo" } as const;
const nameOf = (m: string) => MUSCLES.find((x) => x.value === m)?.label ?? m;

/**
 * Plays an example week once and settles with every muscle ready. Without motion it shows that
 * resting state straight away. Decorative for screen readers: the list next to the form says the same.
 */
export function RecoveryWeek() {
  const [day, setDay] = useState(LAST);

  useEffect(() => {
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    let timer = 0;
    let next = 0;
    const step = () => {
      setDay(next);
      if (next < LAST) {
        next += 1;
        timer = window.setTimeout(step, 520);
      }
    };
    timer = window.setTimeout(step, 600);
    // Never play unseen: a hidden app settles in the resting state.
    const settle = () => {
      if (!document.hidden) return;
      clearTimeout(timer);
      setDay(LAST);
    };
    document.addEventListener("visibilitychange", settle);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", settle);
    };
  }, []);

  const trained = demoTrained(day).map((m) => nameOf(m).toLowerCase());
  return (
    <div aria-hidden className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)] items-center gap-6">
      <BodyFigure
        tone={(m) => demoTone(m, day)}
        className="max-h-[17rem] w-full lg:max-h-[32rem]"
      />
      <div>
        <p className="font-display text-2xl font-semibold tracking-[-0.02em]">{DEMO_DAYS[day]}</p>
        <p className="min-h-5 text-sm text-muted-foreground">
          {trained.length ? `Pass: ${trained.join(" och ")}` : "Vila"}
        </p>
        <ul className="mt-3 divide-y divide-border border-t text-sm">
          {FRONT.map(({ m }) => {
            const tone = demoTone(m, day);
            return (
              <li key={m} className="flex flex-wrap items-center justify-between gap-x-2 py-1.5">
                <span>{nameOf(m)}</span>
                <span className="ml-auto flex items-center gap-2 text-muted-foreground">
                  {LABEL[tone]}
                  <span className={`h-2 w-2 rounded-full ${TONE[tone].dot}`} />
                </span>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
