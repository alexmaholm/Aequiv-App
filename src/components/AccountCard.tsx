import { useEffect, useState } from "react";
import { toast } from "sonner";
import type { User } from "@supabase/supabase-js";
import { supabase } from "@/integrations/supabase/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { resetAll } from "@/lib/balans";
import { saveBeforeSignOut } from "@/lib/cloudsync";
import { Capacitor } from "@capacitor/core";
import { signInWithAppleNative } from "@/lib/appleSignIn";
import { emailLinkOrigin, signInMethods, type Platform } from "@/lib/signIn";

/** Sign-in options shared by the welcome screen and Inställningar. Which buttons show depends on the platform (see signIn.ts). */
export function SignInOptions({ onDone }: { onDone?: () => void }) {
  const [mode, setMode] = useState<"buttons" | "signup" | "login">("buttons");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);

  const platform = Capacitor.getPlatform() as Platform;
  const methods = signInMethods(platform);
  // Read on click: the settings screen also renders on the server, where there is no window.
  const linkOrigin = () => emailLinkOrigin(platform, window.location.origin);

  async function oauth(provider: "apple" | "google") {
    if (provider === "apple" && platform === "ios") {
      setBusy(true);
      const r = await signInWithAppleNative();
      setBusy(false);
      if (r.ok) {
        toast.success("Du är inloggad");
        onDone?.();
      } else if (!r.cancelled) toast.error("Inloggningen med Apple misslyckades. Försök igen.");
      return;
    }
    // Web: Supabase OAuth. The provider must be enabled in Supabase (Authentication → Providers).
    const r = await supabase.auth.signInWithOAuth({
      provider,
      options: { redirectTo: window.location.origin },
    });
    if (r.error) toast.error("Inloggningen misslyckades. Försök igen.");
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (password.length < 6) {
      toast.error("Lösenordet måste ha minst 6 tecken.");
      return;
    }
    setBusy(true);
    if (mode === "signup") {
      const { error } = await supabase.auth.signUp({
        email,
        password,
        options: { emailRedirectTo: linkOrigin() },
      });
      setBusy(false);
      if (error) {
        toast.error(signUpError(error.code));
        return;
      }
      setSent(true);
    } else {
      const { error } = await supabase.auth.signInWithPassword({ email, password });
      setBusy(false);
      if (error) {
        toast.error("Fel e-post eller lösenord.");
        return;
      }
      toast.success("Du är inloggad");
      onDone?.();
    }
  }

  async function forgot() {
    if (!email) {
      toast.error("Skriv din e-post först.");
      return;
    }
    const { error } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `${linkOrigin()}/reset-password`,
    });
    if (error) toast.error("Länken kunde inte skickas. Kontrollera adressen och försök igen.");
    else toast.success("Vi har skickat en länk för att välja nytt lösenord.");
  }

  if (sent) {
    return (
      <p className="text-sm text-muted-foreground">
        Kolla din e-post <span className="font-medium text-foreground">{email}</span> och tryck på
        länken för att bekräfta ditt konto.
      </p>
    );
  }

  if (mode === "buttons") {
    return (
      <div className="space-y-3">
        {methods.apple && (
          <Button className="h-12 w-full rounded-md" disabled={busy} onClick={() => oauth("apple")}>
            Fortsätt med Apple
          </Button>
        )}
        {methods.google && (
          <Button
            variant="outline"
            className="h-12 w-full rounded-md"
            onClick={() => oauth("google")}
          >
            Fortsätt med Google
          </Button>
        )}
        <Button
          variant={methods.apple || methods.google ? "outline" : "default"}
          className="h-12 w-full rounded-md"
          onClick={() => setMode("signup")}
        >
          Fortsätt med e-post
        </Button>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-3 text-left">
      <div className="grid grid-cols-2 gap-1 rounded-md border border-border p-1">
        {(["signup", "login"] as const).map((m) => (
          <button
            key={m}
            type="button"
            onClick={() => setMode(m)}
            className={`h-9 rounded-sm text-sm font-medium ${mode === m ? "bg-background shadow-sm" : "text-muted-foreground"}`}
          >
            {m === "signup" ? "Skapa konto" : "Logga in"}
          </button>
        ))}
      </div>
      <Input
        type="email"
        required
        autoComplete="email"
        placeholder="E-post"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        className="h-12"
      />
      <Input
        type="password"
        required
        autoComplete={mode === "signup" ? "new-password" : "current-password"}
        placeholder="Lösenord (minst 6 tecken)"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        className="h-12"
      />
      <Button type="submit" disabled={busy} className="h-12 w-full rounded-md">
        {busy ? "Vänta…" : mode === "signup" ? "Skapa konto" : "Logga in"}
      </Button>
      <div className="flex justify-between text-sm">
        <button
          type="button"
          className="text-muted-foreground underline"
          onClick={() => setMode("buttons")}
        >
          Tillbaka
        </button>
        {mode === "login" && (
          <button type="button" className="text-muted-foreground underline" onClick={forgot}>
            Glömt lösenord?
          </button>
        )}
      </div>
    </form>
  );
}

export function useAuthUser() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    // Reads the saved session, so a signed-in user is not shown as signed out while offline.
    supabase.auth.getSession().then(({ data }) => {
      setUser(data.session?.user ?? null);
      setReady(true);
    });
    const { data } = supabase.auth.onAuthStateChange((_e, s) => setUser(s?.user ?? null));
    return () => data.subscription.unsubscribe();
  }, []);
  return { user, ready };
}

/** Saves the latest changes in the cloud, then signs out and clears this device. */
function SignOut() {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [unsaved, setUnsaved] = useState(false);

  async function signOut(force: boolean) {
    setBusy(true);
    try {
      if (!force && !(await saveBeforeSignOut())) {
        setUnsaved(true);
        return;
      }
      const { error } = await supabase.auth.signOut();
      if (error) {
        toast.error("Kunde inte logga ut. Kontrollera nätet och försök igen.");
        return;
      }
      resetAll();
      toast.success("Du är utloggad");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <Button
        variant="outline"
        className="h-11 w-full rounded-md"
        onClick={() => {
          setUnsaved(false);
          setOpen(true);
        }}
      >
        Logga ut
      </Button>
      <Dialog open={open} onOpenChange={(o) => !busy && setOpen(o)}>
        <DialogContent className="rounded-xl">
          <DialogHeader>
            <DialogTitle className="font-display text-2xl">
              {unsaved ? "Allt är inte sparat i molnet" : "Logga ut?"}
            </DialogTitle>
            <DialogDescription>
              {unsaved
                ? "Vi kunde inte spara dina senaste ändringar. Kontrollera nätet och försök igen. Loggar du ut ändå försvinner de ändringarna."
                : "Din logg tas bort från den här enheten men finns kvar i ditt konto. Den kommer tillbaka när du loggar in igen."}
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-2">
            <Button className="h-12 rounded-md" disabled={busy} onClick={() => void signOut(false)}>
              {busy ? "Vänta…" : unsaved ? "Försök igen" : "Logga ut"}
            </Button>
            <Button
              variant="outline"
              className="h-12 rounded-md"
              disabled={busy}
              onClick={() => setOpen(false)}
            >
              Avbryt
            </Button>
            {unsaved && (
              <Button
                variant="ghost"
                className="h-12 rounded-md text-destructive"
                disabled={busy}
                onClick={() => void signOut(true)}
              >
                Logga ut ändå
              </Button>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}

const signUpError = (code: string | undefined) =>
  code === "user_already_exists" || code === "email_exists"
    ? "Det finns redan ett konto med den e-posten. Logga in i stället."
    : code === "weak_password"
      ? "Lösenordet är för enkelt. Välj ett längre."
      : code === "email_address_invalid"
        ? "E-postadressen verkar inte stämma."
        : "Kontot kunde inte skapas. Försök igen om en stund.";

export function AccountCard() {
  const { user, ready } = useAuthUser();
  if (!ready) return <p className="text-sm text-muted-foreground">Laddar konto…</p>;

  if (user) {
    return (
      <div className="space-y-3">
        <p className="text-sm text-muted-foreground">
          Inloggad som{" "}
          <span className="font-medium text-foreground">{user.email ?? "ditt konto"}</span>. Din
          data säkerhetskopieras automatiskt i molnet.
        </p>
        <SignOut />
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <p className="text-sm text-muted-foreground">
        Logga in för att spara din data i molnet och behålla den om du byter telefon.
      </p>
      <SignInOptions />
    </div>
  );
}
