import { Minus, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";

/** A value with − and + beside it, like the iOS stepper: 44 px targets and no typing needed. */
export function Stepper({
  label,
  value,
  min,
  max,
  step = 1,
  unit,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  onChange: (v: number) => void;
}) {
  const clamp = (v: number) => Math.min(max, Math.max(min, v));
  return (
    <div className="flex shrink-0 items-center gap-1" role="group" aria-label={label}>
      <Button
        type="button"
        variant="outline"
        size="icon"
        className="h-11 w-11 rounded-md"
        aria-label={`Minska ${label.toLowerCase()}`}
        disabled={value <= min}
        onClick={() => onChange(clamp(value - step))}
      >
        <Minus className="h-4 w-4" aria-hidden />
      </Button>
      <output className="telemetry min-w-14 text-center text-base font-semibold" aria-live="polite">
        {value}
        {unit ? <span className="text-sm font-normal text-muted-foreground"> {unit}</span> : null}
      </output>
      <Button
        type="button"
        variant="outline"
        size="icon"
        className="h-11 w-11 rounded-md"
        aria-label={`Öka ${label.toLowerCase()}`}
        disabled={value >= max}
        onClick={() => onChange(clamp(value + step))}
      >
        <Plus className="h-4 w-4" aria-hidden />
      </Button>
    </div>
  );
}
