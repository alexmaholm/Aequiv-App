import type { CapacitorConfig } from "@capacitor/cli";

// The interface ships inside the app (npm run build:native writes native-dist/). It starts without a
// connection; AI, sync and sign-in call app.aequiv.com (see src/lib/nativeOrigins.ts).
const config: CapacitorConfig = {
  appId: "com.aequiv.app",
  appName: "Aequiv",
  webDir: "native-dist",
  // The app's own background, so there is no white flash before the first screen.
  backgroundColor: "#0A0A0B",
  ios: {
    // Safe areas are handled in CSS with env(safe-area-inset-*). "automatic" added a second inset
    // on some screens, so the header sat at different heights.
    contentInset: "never",
    // A long press shows no web link preview.
    allowsLinkPreview: false,
  },
  android: {
    backgroundColor: "#0A0A0B",
  },
  plugins: {
    // The screen shrinks above the keyboard, so the focused field is never hidden behind it.
    Keyboard: { resize: "native", resizeOnFullScreen: true },
  },
};

export default config;
