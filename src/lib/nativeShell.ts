import { Capacitor } from "@capacitor/core";
import { androidBackAction, OPEN_LAYER_SELECTOR } from "@/lib/backNavigation";

export type NativeNavigation = {
  canGoBack: () => boolean;
  back: () => void;
  home: () => void;
  path: () => string;
};

/**
 * Behaviour that makes the phone apps feel like apps rather than pages: no keyboard accessory bar
 * (the "‹ › Done" strip), the tab bar steps aside while the keyboard is open, and Android's back
 * button works like in other apps. iOS swipe back and the page not bouncing are set natively in
 * ios/App/App/AppViewController.swift.
 */
export async function setupNativeShell(nav: NativeNavigation): Promise<void> {
  if (!Capacitor.isNativePlatform()) return;
  const platform = Capacitor.getPlatform();
  // Each part is optional: the app works without it, so a missing plugin must not stop the app.
  try {
    const { Keyboard } = await import("@capacitor/keyboard");
    if (platform === "ios") await Keyboard.setAccessoryBarVisible({ isVisible: false });
    const root = document.documentElement;
    await Keyboard.addListener("keyboardWillShow", () => root.classList.add("keyboard-open"));
    await Keyboard.addListener("keyboardWillHide", () => root.classList.remove("keyboard-open"));
  } catch {
    // Keyboard plugin unavailable.
  }
  if (platform !== "android") return;
  try {
    const { App } = await import("@capacitor/app");
    await App.addListener("backButton", () => {
      const action = androidBackAction({
        layerOpen: document.querySelector(OPEN_LAYER_SELECTOR) !== null,
        canGoBack: nav.canGoBack(),
        path: nav.path(),
      });
      // Sheets and menus close on Escape, so a back press closes them the same way.
      if (action === "close-layer")
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
      else if (action === "history-back") nav.back();
      else if (action === "go-home") nav.home();
      else void App.minimizeApp();
    });
  } catch {
    // App plugin unavailable: Android's default back closes the app.
  }
}
