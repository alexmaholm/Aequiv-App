import { Capacitor } from "@capacitor/core";

/**
 * Behaviour that makes the phone apps feel like apps rather than pages: no keyboard accessory bar
 * (the "‹ › Done" strip), and the tab bar steps aside while the keyboard is open.
 */
export async function setupNativeShell(): Promise<void> {
  if (!Capacitor.isNativePlatform()) return;
  try {
    const { Keyboard } = await import("@capacitor/keyboard");
    if (Capacitor.getPlatform() === "ios")
      await Keyboard.setAccessoryBarVisible({ isVisible: false });
    const root = document.documentElement;
    await Keyboard.addListener("keyboardWillShow", () => root.classList.add("keyboard-open"));
    await Keyboard.addListener("keyboardWillHide", () => root.classList.remove("keyboard-open"));
  } catch {
    // The app works without these touches, so a missing plugin must not stop it starting.
  }
}
