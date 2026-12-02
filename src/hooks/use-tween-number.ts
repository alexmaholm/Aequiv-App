import { useEffect, useRef, useState } from "react";
import { tweenValue } from "@/lib/tween";

const DURATION_MS = 600;
/** Last number shown per key, so a screen can count on from it after the user has been elsewhere. */
const lastShown = new Map<string, number>();

/**
 * Animates a whole number to its new value. With a `key`, it starts from the number that was last
 * on screen, even if the component has been unmounted since: food is logged on another tab.
 * Jumps straight to the value when the user prefers reduced motion.
 */
export function useTweenNumber(target: number, key?: string): number {
  const [shown, setShown] = useState(() => (key ? (lastShown.get(key) ?? target) : target));
  const shownRef = useRef(shown);

  useEffect(() => {
    const show = (value: number) => {
      shownRef.current = value;
      if (key) lastShown.set(key, value);
      setShown(value);
    };
    const from = shownRef.current;
    if (
      from === target ||
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ||
      document.hidden
    ) {
      show(target);
      return;
    }
    let frame = 0;
    let start: number | undefined;
    const step = (now: number) => {
      start ??= now;
      const t = (now - start) / DURATION_MS;
      show(t >= 1 ? target : tweenValue(from, target, t));
      if (t < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target, key]);

  return shown;
}
