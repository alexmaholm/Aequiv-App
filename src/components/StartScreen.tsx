import { AequivLogo } from "@/components/AequivLogo";
import { useState } from "react";
import { toast } from "sonner";
import { Activity, ArrowLeft, ArrowRight, Cpu, Mic, ScanLine } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { SignInOptions } from "@/components/AccountCard";
import { RecoveryWeek } from "@/components/RecoveryWeek";
import { completeOnboarding, quickStartProfile } from "@/lib/balans";
import { enterAfterSignIn } from "@/lib/startSignIn";

const POINTS = [
  { icon: ScanLine, label: "Foto", text: "Fota tallriken – makron på sekunder" },
  { icon: Mic, label: "Röst", text: "Logga set, reps och vikt med rösten" },
  { icon: Activity, label: "Återhämtning", text: "Muskelstatus dag för dag" },
  { icon: Cpu, label: "AI-coach", text: "Anpassar passet efter din dagsform" },
];

/** First screen after install: one tap into the app with strong defaults, or sign in to restore data. */
export function StartScreen() {
  const [view, setView] = useState<"start" | "login">("start");
  const [name, setName] = useState("");
  const start = () => completeOnboarding(quickStartProfile(name));
  const [entering, setEntering] = useState(false);
  // Signed in: open the app with the account's data, or with the quick-start defaults if it has none.
  const enter = async () => {
    setEntering(true);
    const ok = await enterAfterSignIn(name);
    setEntering(false);
    if (!ok) toast.error("Kunde inte hämta dina data. Kontrollera anslutningen och försök igen.");
  };

  if (view === "login") {
    return (
      <div className="mx-auto flex min-h-screen max-w-lg flex-col px-6 py-10">
        <Button
          variant="ghost"
          size="icon"
          className="h-12 w-12"
          onClick={() => setView("start")}
          aria-label="Tillbaka"
        >
          <ArrowLeft />
        </Button>
        <div className="mt-6 flex-1">
          <h1 className="text-3xl font-semibold tracking-[-0.03em]">Välkommen tillbaka.</h1>
          <p className="mt-2 text-muted-foreground">
            Logga in så synkas dina pass, måltider och din rad.
          </p>
          <div className="mt-8">
            {entering ? (
              <p className="text-muted-foreground">Hämtar dina data…</p>
            ) : (
              <SignInOptions onDone={() => void enter()} />
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto grid min-h-screen max-w-lg content-between gap-8 px-6 pb-8 pt-[max(1.75rem,env(safe-area-inset-top))] lg:max-w-5xl lg:grid-cols-2 lg:content-center lg:items-center lg:gap-x-20">
      <div>
        <AequivLogo className="h-9 w-9" />
        <h1 className="mt-6 text-[2.25rem] font-semibold leading-[1.12] tracking-[-0.035em] lg:text-5xl">
          Träning. Nutrition. Återhämtning.
          <br />I jämvikt.
        </h1>
        <p className="mt-3 text-base text-muted-foreground">
          Precision för din kropp – utan friktion.
        </p>
      </div>
      <div className="lg:row-span-2">
        <RecoveryWeek />
      </div>
      <div>
        <form
          className="flex flex-col gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            start();
          }}
        >
          <label htmlFor="name" className="sr-only">
            Ditt namn
          </label>
          <Input
            id="name"
            autoComplete="given-name"
            className="h-14 rounded-md text-base"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Ditt namn (valfritt)"
          />
          <Button type="submit" size="lg" className="h-14 rounded-md text-base font-semibold">
            Starta Aequiv <ArrowRight className="h-4 w-4" aria-hidden />
          </Button>
          <Button
            type="button"
            variant="ghost"
            className="h-12 rounded-md text-muted-foreground"
            onClick={() => setView("login")}
          >
            Har du redan ett konto? Logga in
          </Button>
        </form>
        <ul className="mt-6 divide-y divide-border border-y">
          {POINTS.map(({ icon: Icon, label, text }) => (
            <li key={label} className="flex items-center gap-4 py-3">
              <Icon
                className="h-[18px] w-[18px] shrink-0 text-muted-foreground"
                strokeWidth={1.5}
                aria-hidden
              />
              <span className="w-28 shrink-0 text-sm font-medium text-foreground">{label}</span>
              <span className="text-sm text-muted-foreground">{text}</span>
            </li>
          ))}
        </ul>
        <p className="mt-4 text-center text-xs text-muted-foreground">
          Mål, utrustning och kost finjusterar du när du vill i Inställningar.
        </p>
      </div>
    </div>
  );
}
