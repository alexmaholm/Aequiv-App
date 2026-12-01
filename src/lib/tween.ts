/** Ease-out cubic: fast at first, settling smoothly. */
export function easeOutCubic(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return 1 - Math.pow(1 - c, 3);
}

/** Value between `from` and `to` at progress `t` (0..1, eased). */
export function tweenValue(from: number, to: number, t: number): number {
  return Math.round(from + (to - from) * easeOutCubic(t));
}
