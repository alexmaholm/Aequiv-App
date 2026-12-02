import { API_ORIGIN } from "@/lib/nativeOrigins";

export type Platform = "web" | "ios" | "android";

/**
 * Sign-in with Apple on the web needs a Services ID and key from Apple in Supabase. Until that is
 * set up, the web does not show the Apple button, so no one taps a button that fails.
 */
export const WEB_APPLE_READY = false;

/**
 * Which sign-in buttons a platform shows.
 * - iOS: Apple through the phone's own sheet. Google needs native client IDs from Google Cloud and
 *   would otherwise leave the app, so it waits until those exist.
 * - Android: email only until native Google sign-in is set up.
 * - Web: Google through Supabase, and Apple once WEB_APPLE_READY is true.
 */
export function signInMethods(platform: Platform): { apple: boolean; google: boolean } {
  if (platform === "ios") return { apple: true, google: false };
  if (platform === "android") return { apple: false, google: false };
  return { apple: WEB_APPLE_READY, google: true };
}

/** Links in emails (confirm account, new password) must open on the web, never inside the app. */
export function emailLinkOrigin(platform: Platform, origin: string): string {
  return platform === "web" ? origin : API_ORIGIN;
}

/** A random value that ties Apple's identity token to this one sign-in attempt. */
export function createNonce(bytes = 32): string {
  const a = new Uint8Array(bytes);
  crypto.getRandomValues(a);
  return Array.from(a, (b) => b.toString(16).padStart(2, "0")).join("");
}

export async function sha256Hex(text: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}
