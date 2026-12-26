import { useEffect, useRef, useState } from "react";
import { Link } from "@tanstack/react-router";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { AI_CONSENT_EVENT, giveAiConsent } from "@/lib/ai-consent";

/** Asks once before anything is sent to Google Gemini. Closing the dialog means no. */
export function AiConsentDialog() {
  const [open, setOpen] = useState(false);
  const answer = useRef<((ok: boolean) => void) | null>(null);

  const finish = (ok: boolean) => {
    if (ok) giveAiConsent();
    setOpen(false);
    answer.current?.(ok);
    answer.current = null;
  };

  useEffect(() => {
    const ask = (e: Event) => {
      e.preventDefault();
      answer.current?.(false);
      answer.current = (e as CustomEvent<(ok: boolean) => void>).detail;
      setOpen(true);
    };
    window.addEventListener(AI_CONSENT_EVENT, ask);
    return () => {
      window.removeEventListener(AI_CONSENT_EVENT, ask);
      answer.current?.(false);
      answer.current = null;
    };
  }, []);

  return (
    <Dialog open={open} onOpenChange={(o) => !o && finish(false)}>
      <DialogContent className="max-h-[85dvh] overflow-y-auto rounded-xl">
        <DialogHeader>
          <DialogTitle className="font-display text-2xl">
            Får vi skicka data till Google?
          </DialogTitle>
          <DialogDescription>
            AI-funktionerna använder Google Gemini, en tjänst från Google. Därför skickas det här
            till Google, via vår server:
          </DialogDescription>
        </DialogHeader>
        <ul className="list-disc space-y-2 pl-5 text-sm">
          <li>
            <span className="font-medium">Foto och text:</span> bilden eller texten om din måltid,
            dina svar på följdfrågor och ditt kostval.
          </li>
          <li>
            <span className="font-medium">Coachen:</span> dina frågor och din logg: mat, vatten,
            mål, kostval och allergier, vikt (även från hälsoappen), utrustning, pass och bästa
            lyft.
          </li>
        </ul>
        <p className="text-sm text-muted-foreground">
          Vi skickar inte ditt namn eller din e-post. Resten av appen fungerar utan AI, och du kan
          ändra dig i Inställningar.{" "}
          <Link to="/integritet" className="underline" onClick={() => finish(false)}>
            Läs integritetspolicyn
          </Link>
        </p>
        <div className="grid gap-2">
          <Button className="h-12 rounded-md" onClick={() => finish(true)}>
            Tillåt
          </Button>
          <Button variant="outline" className="h-12 rounded-md" onClick={() => finish(false)}>
            Inte nu
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
