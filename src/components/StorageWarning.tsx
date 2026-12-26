import { useEffect } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { update, useStorageFull } from "@/lib/balans";

/** Shown while changes cannot be saved on the device, so nothing is lost without a word. */
export function StorageWarning() {
  const full = useStorageFull();
  useEffect(() => {
    if (full) toast.error("Ändringen kunde inte sparas. Lagringen är full.");
  }, [full]);
  if (!full) return null;
  return (
    <div role="alert" className="panel mb-4 space-y-3 border-destructive p-4 text-sm">
      <p>
        <span className="font-semibold">Dina senaste ändringar är inte sparade.</span> Lagringen är
        full eller blockerad. Frigör utrymme och försök igen innan du stänger appen.
      </p>
      <Button
        variant="outline"
        className="h-11 rounded-md"
        onClick={() => {
          if (update((s) => s)) toast.success("Ändringarna är sparade");
          else toast.error("Det går fortfarande inte att spara.");
        }}
      >
        Försök igen
      </Button>
    </div>
  );
}
