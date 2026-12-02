const DAY_MS = 86_400_000;

/**
 * Month shown above the week strip. A week can span two months, so the month of today wins when
 * today is in the week. Otherwise the Thursday decides, which is the month most of the week is in.
 */
export function weekMonthLabel(monday: string, today: string): string {
  const start = Date.parse(monday + "T12:00:00Z");
  const now = Date.parse(today + "T12:00:00Z");
  const inWeek = now >= start && now < start + 7 * DAY_MS;
  return new Date(inWeek ? now : start + 3 * DAY_MS).toLocaleDateString("sv-SE", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}
