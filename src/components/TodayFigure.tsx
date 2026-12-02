import { useEffect, useState } from "react";
import { BodyFigure } from "@/components/BodyFigure";
import { BACK } from "@/lib/bodyMap";
import type { Muscle } from "@/lib/exercises";

/**
 * Today's session drawn on the body: the muscles it trains light up, top to bottom, just after the
 * card appears (the figure's own FLOW delays; immediate with reduced motion). Recovery colours
 * stay in PRO's "Kroppen idag".
 */
export function TodayFigure({ muscles }: { muscles: Muscle[] }) {
  const [lit, setLit] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setLit(true), 120);
    return () => clearTimeout(t);
  }, []);
  const tone = (m: Muscle) => (lit && muscles.includes(m) ? "mål" : "ny");
  return (
    <span className="flex shrink-0 gap-1" aria-hidden>
      <BodyFigure tone={tone} className="h-32 w-[3.5rem]" />
      {/* The back joins when the card has room for both figures beside the text. */}
      <BodyFigure
        regions={BACK}
        tone={tone}
        className="hidden h-32 w-[3.5rem] @min-[18.5rem]:block"
      />
    </span>
  );
}
