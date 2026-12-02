/** One progress bar for the whole app: visible at arm's length, and it moves when a value changes. */
export function Meter({
  value,
  label,
  className = "h-1",
  color = "bg-foreground/80",
}: {
  /** 0 to 1 */
  value: number;
  /** Omit when the number is already written next to the bar. */
  label?: string | undefined;
  className?: string | undefined;
  color?: string | undefined;
}) {
  const v = Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;
  return (
    <div
      className={`overflow-hidden rounded-full bg-foreground/10 ${className}`}
      {...(label
        ? {
            role: "progressbar",
            "aria-label": label,
            "aria-valuenow": Math.round(v * 100),
            "aria-valuemin": 0,
            "aria-valuemax": 100,
          }
        : { "aria-hidden": true })}
    >
      <div
        className={`h-full w-full origin-left rounded-full transition-transform duration-500 ease-out ${color}`}
        style={{ transform: `translateX(${(v - 1) * 100}%)` }}
      />
    </div>
  );
}
