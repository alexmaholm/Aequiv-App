import { useEffect, useState } from "react";
import { useLocation } from "@tanstack/react-router";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { SignInOptions, useAuthUser } from "@/components/AccountCard";
import { useBalans } from "@/lib/balans";

const KEY = "balans-welcome-account-seen";

/**
 * Shown once, on the home screen, after the intro tour. It waits a moment so it never
 * stacks on top of the tour, and it does not interrupt other screens.
 */
export function WelcomeAccount() {
  const s = useBalans();
  const { user, ready } = useAuthUser();
  const { pathname } = useLocation();
  const [seen, setSeen] = useState(true);
  const [settled, setSettled] = useState(false);
  useEffect(() => {
    setSeen(localStorage.getItem(KEY) === "1");
    const t = setTimeout(() => setSettled(true), 800);
    return () => clearTimeout(t);
  }, []);
  const close = () => {
    localStorage.setItem(KEY, "1");
    setSeen(true);
  };
  useEffect(() => {
    if (user) close();
  }, [user]);

  const open = ready && settled && pathname === "/" && !user && !seen && !!s?.profile?.tourSeen;
  return (
    <Dialog
      open={open}
      onOpenChange={(o) => {
        if (!o) close();
      }}
    >
      <DialogContent className="max-w-sm rounded-xl p-8 text-center">
        <DialogTitle className="text-2xl">Skapa ditt konto</DialogTitle>
        <DialogDescription className="text-base">
          Spara dina pass, måltider och din rad i molnet – så följer allt med om du byter telefon.
        </DialogDescription>
        <SignInOptions onDone={close} />
        <button
          type="button"
          onClick={close}
          className="inline-flex min-h-11 items-center justify-center text-sm text-muted-foreground underline"
        >
          Prova först utan konto
        </button>
      </DialogContent>
    </Dialog>
  );
}
