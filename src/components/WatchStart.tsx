import { useEffect, useState } from "react";
import { Watch } from "lucide-react";
import { toast } from "sonner";
import { Paywall } from "@/components/Paywall";
import { Button } from "@/components/ui/button";
import type { Workout } from "@/lib/balans";
import { startOnWatch, watchAvailable } from "@/lib/watch";

/** Opens the workout on a paired Apple Watch. Shows nothing without one. */
export function WatchStart({ workout, pro }: { workout: Workout; pro: boolean }) {
  const [available, setAvailable] = useState(false);
  const [busy, setBusy] = useState(false);
  const [paywall, setPaywall] = useState(false);
  useEffect(() => {
    let current = true;
    const check = () => void watchAvailable().then((ok) => current && setAvailable(ok));
    check();
    document.addEventListener("visibilitychange", check);
    return () => {
      current = false;
      document.removeEventListener("visibilitychange", check);
    };
  }, []);
  if (!available) return null;

  const start = async () => {
    setBusy(true);
    try {
      await startOnWatch(workout);
      toast.success("Passet är igång på klockan");
    } catch {
      toast("Öppna Aequiv på klockan, så visas passet där");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-1">
      <Button
        variant="outline"
        className="h-12 w-full rounded-md"
        disabled={busy}
        onClick={() => void start()}
      >
        <Watch /> Starta på klockan
      </Button>
      {!pro && (
        <>
          <button
            type="button"
            className="min-h-11 w-full text-center text-xs text-muted-foreground underline"
            onClick={() => setPaywall(true)}
          >
            Puls och sammanfattning på klockan ingår i PRO
          </button>
          <Paywall open={paywall} onOpenChange={setPaywall} />
        </>
      )}
    </div>
  );
}
