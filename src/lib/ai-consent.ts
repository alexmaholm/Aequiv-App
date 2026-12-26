import { useSyncExternalStore } from "react";

/**
 * Permission to send data to Google Gemini. Apple 5.1.2(i) requires clear information and an
 * explicit yes before personal data goes to a third-party AI. The answer stays on the device and
 * can be taken back in Inställningar.
 */
const KEY = "aequiv:ai-consent";
/** Fired on window when an AI feature needs an answer. AiConsentDialog listens for it. */
export const AI_CONSENT_EVENT = "aequiv:ask-ai-consent";

let given: boolean | undefined;
const listeners = new Set<() => void>();

export function hasAiConsent(): boolean {
  if (given === undefined) {
    try {
      given = localStorage.getItem(KEY) !== null;
    } catch {
      given = false;
    }
  }
  return given;
}

function set(next: boolean) {
  given = next;
  try {
    if (next) localStorage.setItem(KEY, new Date().toISOString());
    else localStorage.removeItem(KEY);
  } catch {
    // Storage full or blocked: the answer holds until the app closes, then we ask again.
  }
  listeners.forEach((l) => l());
}
export const giveAiConsent = () => set(true);
export const revokeAiConsent = () => set(false);

/** Resolves true when the user has allowed AI, asking first if needed. */
export function requestAiConsent(): Promise<boolean> {
  if (hasAiConsent()) return Promise.resolve(true);
  return new Promise((resolve) => {
    const e = new CustomEvent<(ok: boolean) => void>(AI_CONSENT_EVENT, {
      detail: resolve,
      cancelable: true,
    });
    // The dialog calls preventDefault when it takes the question. Nobody listening means no.
    if (window.dispatchEvent(e)) resolve(false);
  });
}

export const useAiConsent = () =>
  useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => {
        listeners.delete(cb);
      };
    },
    hasAiConsent,
    () => false,
  );
