/**
 * The phone apps follow the system text size (Dynamic Type on iOS). Everything in the app is sized
 * in rem, so scaling the root font size scales text, controls and spacing together. The range stops
 * at iOS's largest standard size (XXXL); Apple lets apps limit it, and every screen is checked at
 * the top of the range.
 */
export const TEXT_SCALE_MIN = 0.88;
export const TEXT_SCALE_MAX = 1.35;
const BASE_PX = 16;
/** iOS body text at the default setting (Large). */
const SYSTEM_DEFAULT_PX = 17;

export function textScale(systemBodyPx: number): number {
  if (!Number.isFinite(systemBodyPx) || systemBodyPx <= 0) return 1;
  const f = Math.round((systemBodyPx / SYSTEM_DEFAULT_PX) * 100) / 100;
  return Math.min(TEXT_SCALE_MAX, Math.max(TEXT_SCALE_MIN, f));
}

/** Root font size for a scale; empty at 1 so the stylesheet's own size applies. */
export function rootFontSize(scale: number): string {
  return scale === 1 ? "" : `${Math.round(BASE_PX * scale * 100) / 100}px`;
}
