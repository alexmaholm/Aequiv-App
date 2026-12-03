import { completeOnboarding, getState, quickStartProfile } from "@/lib/balans";
import { whenCloudReady } from "@/lib/cloudsync";

/**
 * After signing in from the start screen: wait until the account's cloud copy has been read.
 * An account that already has a profile opens with it. A new account has none, so it starts with
 * the same defaults as "Starta Aequiv". Returns false when the cloud could not be read in time.
 * No profile is made up then, so it cannot be merged over the account's real one later.
 */
export async function enterAfterSignIn(name = "", timeoutMs = 20_000): Promise<boolean> {
  if (!(await whenCloudReady(timeoutMs))) return false;
  if (!getState().profile) completeOnboarding(quickStartProfile(name));
  return true;
}
