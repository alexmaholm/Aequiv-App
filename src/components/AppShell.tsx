import { AequivLogo } from "@/components/AequivLogo";
import { Link, useLocation } from "@tanstack/react-router";
import { Home, Utensils, Dumbbell, LineChart, User, Sparkles } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { AiCoach } from "@/components/AiCoach";
import { AppTour } from "@/components/AppTour";
import { WelcomeAccount } from "@/components/WelcomeAccount";
import { NATIVE_BUILD } from "@/lib/nativeBuild";
import { AiConsentDialog } from "@/components/AiConsentDialog";
import { StorageWarning } from "@/components/StorageWarning";
import { AccountGate } from "@/components/AccountGate";

const TABS = [
  { to: "/", label: "Hem", icon: Home },
  { to: "/mat", label: "Mat", icon: Utensils },
  { to: "/traning", label: "Träning", icon: Dumbbell },
  { to: "/framsteg", label: "Framsteg", icon: LineChart },
  { to: "/profil", label: "Profil", icon: User },
] as const;

/** Tab the marker was on when the previous shell was shown. Only set in the browser. */
let lastTab: number | undefined;

export function AppShell({ children }: { children: ReactNode }) {
  const path = useLocation({ select: (l) => l.pathname });
  // Each route mounts its own shell, so the tab is fixed for this one and the marker starts where
  // the previous shell left it.
  const [tab] = useState(() => TABS.findIndex((t) => t.to === path));
  const [entered] = useState(() => lastTab !== undefined);
  const [marker, setMarker] = useState(() => lastTab ?? tab);
  useEffect(() => {
    lastTab = tab >= 0 ? tab : lastTab;
    let frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(() => setMarker(tab));
    });
    return () => cancelAnimationFrame(frame);
  }, [tab]);
  return (
    <div className="min-h-screen md:flex">
      <aside className="hidden md:flex md:w-60 md:flex-col md:gap-2 md:border-r md:bg-card md:p-5 md:sticky md:top-0 md:h-screen">
        <div className="mb-6 flex items-center gap-2 font-display text-xl font-semibold text-foreground">
          <AequivLogo className="h-6 w-6" /> Aequiv
        </div>
        <nav aria-label="Huvudmeny" className="relative flex flex-col gap-1">
          <span
            className="tab-pill inset-x-0 top-0 h-11 rounded-md"
            data-on={tab >= 0}
            style={{ translate: `0 calc(${Math.max(0, marker)} * 3rem)` }}
            aria-hidden
          />
          {TABS.map(({ to, label, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              replace={NATIVE_BUILD}
              activeOptions={{ exact: true }}
              className="flex min-h-11 items-center gap-3 relative rounded-md px-3 text-sm font-medium text-muted-foreground hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring data-[status=active]:text-foreground"
            >
              <Icon className="relative h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden />{" "}
              <span className="relative">{label}</span>
            </Link>
          ))}
        </nav>
        <p className="mt-auto text-xs text-muted-foreground">
          Aequiv ger generell inspiration och ersätter inte vård eller individuell kostrådgivning.
        </p>
      </aside>
      <header className="sticky top-0 z-30 flex items-center justify-between bg-background/85 px-4 pb-2 pt-[max(0.75rem,env(safe-area-inset-top))] backdrop-blur-xl md:hidden">
        <div className="flex items-center gap-2 font-display text-lg font-semibold text-foreground">
          <AequivLogo className="h-5 w-5" /> Aequiv
        </div>
        <button
          type="button"
          onClick={() => window.dispatchEvent(new Event("aequiv:open-coach"))}
          aria-label="Öppna AI-coach"
          className="flex h-11 w-11 items-center justify-center rounded-full border border-border text-foreground active:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <Sparkles className="h-4 w-4" strokeWidth={1.5} aria-hidden />
        </button>
      </header>
      <main
        className={`mx-auto w-full max-w-3xl px-4 pb-[calc(6rem+env(safe-area-inset-bottom))] pt-4 md:px-8 md:pb-12 md:pt-[max(1.5rem,env(safe-area-inset-top))] ${entered ? "tab-enter" : ""}`}
      >
        <StorageWarning />
        {children}
      </main>
      <AiCoach />
      <AppTour />
      <WelcomeAccount />
      <AccountGate />
      <AiConsentDialog />
      <nav
        aria-label="Huvudmeny"
        className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/85 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl md:hidden"
      >
        <ul className="relative mx-auto grid max-w-md grid-cols-5">
          <li
            className="tab-pill inset-y-0 left-0 w-1/5 px-1.5 py-1"
            data-on={tab >= 0}
            style={{ translate: `${Math.max(0, marker) * 100}% 0` }}
            role="presentation"
            aria-hidden
          >
            <span className="block h-full rounded-xl bg-secondary" />
          </li>
          {TABS.map(({ to, label, icon: Icon }) => (
            <li key={to}>
              <Link
                to={to}
                replace={NATIVE_BUILD}
                activeOptions={{ exact: true }}
                className="relative flex min-h-14 flex-col items-center justify-center gap-1 rounded-xl text-xs font-medium text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring data-[status=active]:text-foreground"
              >
                <Icon className="relative h-[18px] w-[18px]" strokeWidth={1.5} aria-hidden />
                <span className="relative">{label}</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}

export function PageLoading() {
  return (
    <div className="space-y-4" aria-busy="true" aria-label="Laddar">
      <div className="h-8 w-48 animate-pulse rounded-md bg-muted" />
      <div className="h-40 animate-pulse rounded-xl bg-muted" />
      <div className="h-24 animate-pulse rounded-xl bg-muted" />
    </div>
  );
}

export function NeedsOnboarding() {
  return (
    <div className="panel p-8 text-center">
      <h1 className="text-[2rem] font-semibold leading-[1.1] tracking-[-0.03em]">
        Välkommen till Aequiv
      </h1>
      <p className="mt-2 text-muted-foreground">
        Svara på några korta frågor så skapar vi din personliga start.
      </p>
      <Link
        to="/"
        replace={NATIVE_BUILD}
        className="mt-6 inline-flex min-h-12 items-center rounded-md bg-primary px-6 font-semibold text-primary-foreground"
      >
        Kom igång
      </Link>
    </div>
  );
}
