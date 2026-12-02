import { registerPlugin } from "@capacitor/core";
import { supabase } from "@/integrations/supabase/client";
import { API_ORIGIN } from "@/lib/nativeOrigins";
import { createNonce, sha256Hex } from "@/lib/signIn";

/**
 * The native half of @capacitor-community/apple-sign-in, used directly. Its JavaScript entry also
 * loads a web version that touches `document` on import, which crashes the server render.
 */
const SignInWithApple = registerPlugin<{
  authorize(options: {
    clientId: string;
    redirectURI: string;
    scopes?: string;
    nonce?: string;
  }): Promise<{ response: { identityToken: string } }>;
}>("SignInWithApple");

export type AppleResult = { ok: true } | { ok: false; cancelled: boolean; error?: string };

/**
 * Sign in with Apple through the iPhone's own sheet, then hand Apple's identity token to Supabase.
 * Apple gets the hashed nonce and Supabase the raw one, so a token cannot be replayed.
 */
export async function signInWithAppleNative(): Promise<AppleResult> {
  const nonce = createNonce();
  try {
    const { response } = await SignInWithApple.authorize({
      clientId: "com.aequiv.app",
      redirectURI: API_ORIGIN,
      scopes: "email name",
      nonce: await sha256Hex(nonce),
    });
    const { error } = await supabase.auth.signInWithIdToken({
      provider: "apple",
      token: response.identityToken,
      nonce,
    });
    if (error) return { ok: false, cancelled: false, error: error.message };
    return { ok: true };
  } catch (e) {
    // Closing Apple's sheet is a normal choice, not an error to show.
    const message = e instanceof Error ? e.message : String(e);
    return { ok: false, cancelled: /1001|cancel/i.test(message), error: message };
  }
}
