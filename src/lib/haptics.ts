import { Capacitor } from "@capacitor/core";

type Feel = "light" | "medium" | "success";

/**
 * Short physical feedback on the phone. iPhone has no web vibration, so the app uses the native
 * engine; in a browser it falls back to the vibration API where there is one, and does nothing
 * otherwise.
 */
export async function haptic(feel: Feel = "light"): Promise<void> {
  try {
    if (Capacitor.isNativePlatform()) {
      const { Haptics, ImpactStyle, NotificationType } = await import("@capacitor/haptics");
      if (feel === "success") await Haptics.notification({ type: NotificationType.Success });
      else
        await Haptics.impact({ style: feel === "medium" ? ImpactStyle.Medium : ImpactStyle.Light });
      return;
    }
    navigator.vibrate?.(feel === "success" ? [20, 40, 20] : feel === "medium" ? 30 : 15);
  } catch {
    // Feedback is a nicety: never let it break the action it accompanies.
  }
}
