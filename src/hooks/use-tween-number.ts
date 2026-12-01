import { useEffect, useRef, useState } from "react";
import { tweenValue } from "@/lib/tween";

const DURATION_MS = 450;

/**
 * Animates a whole number to its new value. Jumps straight to the value when the user
 * prefers reduced motion, so nothing moves for them.
 */
export function useTweenNumber(target: number): number {
  const [shown, setShown] = useState(target);
  const shownRef = useRef(target);

  useEffect(() => {
    const from = shownRef.current;
    if (from === target) return;
    const reduce =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      shownRef.current = target;
      setShown(target);
      return;
    }
    let frame = 0;
    const start = performance.now();
    const step = (now: number) => {
      const t = (now - start) / DURATION_MS;
      const value = t >= 1 ? target : tweenValue(from, target, t);
      shownRef.current = value;
      setShown(value);
      if (t < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target]);

  return shown;
}
