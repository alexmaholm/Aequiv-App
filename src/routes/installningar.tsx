import { PageHeader } from "@/components/PageHeader";
import { createFileRoute, Link } from "@tanstack/react-router";
import { ChevronLeft } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { AppShell, NeedsOnboarding, PageLoading } from "@/components/AppShell";
import { DietaryPreferences } from "@/components/DietaryPreferences";
import { AccountCard } from "@/components/AccountCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import {
  isNativeHealthAvailable,
  healthSourceName,
  readHealthToday,
  mergeHealth,
  type HealthSyncPrefs,
} from "@/lib/health";
import {
  dateKey,
  getState,
  NUTRITION_FOCUS,
  nutritionFocusOf,
  resetAll,
  update,
  useBalans,
  WEEKDAYS,
  type Profile,
} from "@/lib/balans";
import { supabase } from "@/integrations/supabase/client";
import { deleteMyAccount } from "@/lib/account.functions";
import { requestAiConsent, revokeAiConsent, useAiConsent } from "@/lib/ai-consent";
import { BackLink } from "@/components/BackLink";
import { Stepper } from "@/components/Stepper";
import { exportFilename, exportPayload } from "@/lib/export";

async function exportData() {
  const blob = new Blob([JSON.stringify(exportPayload(getState()), null, 2)], {
    type: "application/json",
  });
  const name = exportFilename();
  const file = new File([blob], name, { type: blob.type });
  if (matchMedia("(pointer: coarse)").matches && navigator.canShare?.({ files: [file] })) {
    try {
      await navigator.share({ files: [file], title: name });
      return;
    } catch (e) {
      if ((e as DOMException).name === "AbortError") return;
    }
  }
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
  toast.success("Din data är exporterad");
}

async function deleteEverything() {
  if (!confirm("Radera konto och all data? Detta går inte att ångra.")) return;
  const { data } = await supabase.auth.getSession();
  if (data.session) {
    try {
      await deleteMyAccount();
      await supabase.auth.signOut();
    } catch {
      toast.error("Kunde inte radera kontot i molnet. Försök igen.");
      return;
    }
  }
  resetAll();
  toast.success("All data är raderad");
}

export const Route = createFileRoute("/installningar")({
  head: () => ({
    meta: [
      { title: "Inställningar – Aequiv" },
      {
        name: "description",
        content: "Ändra fokus, vikt, kostval, träningsdagar och villkor i Aequiv.",
      },
      { property: "og:title", content: "Inställningar – Aequiv" },
      { property: "og:description", content: "Anpassa Aequiv efter dig." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: SettingsPage,
});

function SettingsPage() {
  const s = useBalans();
  return (
    <AppShell>{!s ? <PageLoading /> : !s.profile ? <NeedsOnboarding /> : <Settings />}</AppShell>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-2">
      <h2 className="label-xs text-muted-foreground">{title}</h2>
      <div className="panel space-y-4 p-5">{children}</div>
    </section>
  );
}

function Settings() {
  const s = useBalans()!;
  const p = s.profile!;
  const latest = [...s.body].sort((a, b) => a.date.localeCompare(b.date)).at(-1);
  const [weight, setWeight] = useState(latest ? String(latest.weight) : "");
  const set = (patch: Partial<Profile>) =>
    update((st) => (st.profile ? { ...st, profile: { ...st.profile, ...patch } } : st));
  const focus = nutritionFocusOf(p);
  const aiConsent = useAiConsent();
  const [healthReady, setHealthReady] = useState(false);
  useEffect(() => setHealthReady(isNativeHealthAvailable()), []);

  return (
    <div className="space-y-5">
      <div>
        <BackLink
          to="/profil"
          className="-ml-1 inline-flex h-11 items-center pr-3 gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ChevronLeft className="h-4 w-4" aria-hidden /> Profil
        </BackLink>
        <PageHeader title="Inställningar" />
      </div>

      <Section title="Ditt fokus">
        <div className="flex flex-wrap gap-2">
          {NUTRITION_FOCUS.map((f) => (
            <Button
              key={f.value}
              variant="outline"
              className="h-11 rounded-md aria-pressed:border-foreground aria-pressed:bg-secondary aria-pressed:text-foreground"
              aria-pressed={focus === f.value}
              onClick={() => set({ nutritionFocus: f.value })}
            >
              {f.label}
            </Button>
          ))}
        </div>
      </Section>

      <Section title="Kroppsvikt">
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            const v = Number(weight.replace(",", "."));
            if (!(v >= 30 && v <= 300)) {
              toast.error("Ange en vikt mellan 30 och 300 kg");
              return;
            }
            const today = dateKey();
            const saved = update((st) => ({
              ...st,
              body: [...st.body.filter((b) => b.date !== today), { date: today, weight: v }],
            }));
            if (saved) toast.success("Vikten är sparad");
          }}
        >
          <div className="relative flex-1">
            <Input
              aria-label="Vikt i kilo"
              inputMode="decimal"
              className="h-11 rounded-md pr-10 telemetry"
              value={weight}
              onChange={(e) => setWeight(e.target.value)}
            />
            <span
              aria-hidden
              className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-sm text-muted-foreground"
            >
              kg
            </span>
          </div>
          <Button
            type="submit"
            variant="outline"
            className="h-11 rounded-md"
            disabled={!weight.trim() || Number(weight.replace(",", ".")) === latest?.weight}
          >
            Spara
          </Button>
        </form>
      </Section>

      <Section title="Kostval & allergier">
        <DietaryPreferences profile={p} onChange={set} />
      </Section>

      <Section title="Träningsdagar">
        {/* Seven days on one row while each gets 44 px; otherwise 4 + 3. */}
        <div className="-mx-4 @container">
          <div className="grid grid-cols-4 @min-[308px]:grid-cols-7">
            {WEEKDAYS.map((d, i) => (
              <button
                key={d}
                type="button"
                aria-pressed={p.days.includes(i)}
                onClick={() =>
                  set({
                    days: p.days.includes(i)
                      ? p.days.filter((x) => x !== i)
                      : [...p.days, i].sort(),
                  })
                }
                className="label-xs h-11 rounded-md border border-transparent text-muted-foreground aria-pressed:border-foreground aria-pressed:bg-secondary aria-pressed:text-foreground"
              >
                {d}
              </button>
            ))}
          </div>
        </div>
        <div className="flex min-h-11 items-center justify-between gap-3 text-sm">
          Passlängd
          <Stepper
            label="Passlängd"
            value={p.sessionMin}
            min={10}
            max={120}
            step={5}
            unit="min"
            onChange={(v) => set({ sessionMin: v })}
          />
        </div>
      </Section>

      <Section title="Upplevelse">
        <label className="flex min-h-11 cursor-pointer items-center justify-between gap-3 text-sm">
          Dölj kalorier
          <Switch checked={p.hideCalories} onCheckedChange={(v) => set({ hideCalories: v })} />
        </label>
        <div className="flex min-h-11 items-center justify-between gap-3 text-sm">
          Vattenmål per dag
          <Stepper
            label="Vattenmål"
            value={p.waterGoal}
            min={1}
            max={20}
            unit="glas"
            onChange={(v) => set({ waterGoal: v })}
          />
        </div>
      </Section>

      {/* Shown only where the native health plugin is installed, so no switch promises a sync that cannot happen. */}
      {healthReady && (
        <Section title="Hälso-synk">
          <p className="text-sm text-muted-foreground">
            Synka med {healthSourceName()} så hamnar förbränning, steg och vikt automatiskt i
            Aequiv.
          </p>
          {(
            [
              ["calories", "Aktiva kalorier"],
              ["steps", "Steg"],
              ["weight", "Kroppsvikt"],
            ] as const
          ).map(([k, label]) => {
            const hs = p.healthSync ?? { calories: false, steps: false, weight: false };
            return (
              <label key={k} className="flex min-h-11 items-center justify-between gap-3 text-sm">
                {label}
                <Switch
                  checked={hs[k]}
                  onCheckedChange={(v) => {
                    if (v && !isNativeHealthAvailable())
                      toast(
                        `Synken med ${healthSourceName()} aktiveras i mobilappen – ditt val är sparat.`,
                      );
                    set({ healthSync: { ...hs, [k]: v } });
                  }}
                />
              </label>
            );
          })}
          <HealthToday prefs={p.healthSync ?? { calories: false, steps: false, weight: false }} />
        </Section>
      )}

      <Section title="AI-funktioner">
        <label className="flex min-h-11 cursor-pointer items-center justify-between gap-3 text-sm">
          Tillåt att data skickas till Google Gemini
          <Switch
            checked={aiConsent}
            onCheckedChange={(v) => (v ? void requestAiConsent() : revokeAiConsent())}
          />
        </label>
        <p className="text-sm text-muted-foreground">
          Behövs för fotologg, textlogg och coachen. Resten av appen fungerar utan.
        </p>
      </Section>

      <Section title="Konto">
        <AccountCard />
      </Section>

      <Section title="Din data">
        <p className="text-sm text-muted-foreground">
          Ladda ner alla pass, lyft, måltider, vanor och vikt som en fil.
        </p>
        <Button
          variant="outline"
          className="h-12 w-full rounded-md"
          onClick={() => void exportData()}
        >
          Exportera all data
        </Button>
      </Section>

      <Section title="Villkor & integritet">
        <p className="text-sm text-muted-foreground">
          Aequiv är inspiration för vardag och träning – inte medicinsk rådgivning.
        </p>
        <div className="flex flex-col">
          <Link
            to="/integritet"
            className="flex min-h-11 items-center text-sm font-medium underline-offset-4 hover:underline"
          >
            Integritetspolicy
          </Link>
          <Link
            to="/villkor"
            className="flex min-h-11 items-center text-sm font-medium underline-offset-4 hover:underline"
          >
            Användarvillkor
          </Link>
        </div>
      </Section>

      <Button
        variant="outline"
        className="h-12 w-full rounded-md border-destructive/40 text-destructive"
        onClick={deleteEverything}
      >
        Radera konto och all data
      </Button>
    </div>
  );
}

function HealthToday({ prefs }: { prefs: HealthSyncPrefs }) {
  const s = useBalans();
  const [busy, setBusy] = useState(false);
  const today = dateKey(new Date());
  const d = s?.health?.[today];
  if (!(prefs.calories || prefs.steps || prefs.weight)) return null;
  const sync = async () => {
    if (!isNativeHealthAvailable()) {
      toast(`Synken med ${healthSourceName()} fungerar i mobilappen.`);
      return;
    }
    setBusy(true);
    try {
      const r = await readHealthToday(prefs, today);
      if (r) update((st) => ({ ...st, ...mergeHealth(st, r) }));
      toast("Synkat!");
    } catch {
      toast("Kunde inte hämta data från hälsoappen.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="flex items-center justify-between gap-3 rounded-md border border-border p-3 text-sm">
      <span className="telemetry text-muted-foreground">
        Idag: {d?.steps ?? "–"} steg · {d?.activeKcal ?? "–"} aktiva kcal
      </span>
      <Button size="sm" variant="outline" className="rounded-md" disabled={busy} onClick={sync}>
        {busy ? "Synkar…" : "Synka nu"}
      </Button>
    </div>
  );
}
