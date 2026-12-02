import type { CapacitorConfig } from "@capacitor/cli";

// The native app loads the live web app from app.aequiv.com, so login, AI and sync use the same
// server as the website. native-shell/ holds the pages shown before it loads and when it cannot.
const config: CapacitorConfig = {
  appId: "com.aequiv.app",
  appName: "Aequiv",
  webDir: "native-shell",
  // The app's own background, so there is no white flash before the first screen.
  backgroundColor: "#0A0A0B",
  server: {
    url: "https://app.aequiv.com",
    cleanText: true,
    // Shown when app.aequiv.com cannot be reached, for example without a connection.
    errorPath: "offline.html",
  },
  ios: {
    // Safe areas are handled in CSS with env(safe-area-inset-*). "automatic" added a second inset
    // on some screens, so the header sat at different heights.
    contentInset: "never",
  },
  android: {
    backgroundColor: "#0A0A0B",
  },
  plugins: {
    // The app hides the launch image when its first screen is drawn. If that never happens, for
    // example on an older web version, it still goes away after 8 seconds.
    SplashScreen: {
      launchShowDuration: 8000,
      launchAutoHide: true,
      backgroundColor: "#0A0A0B",
      showSpinner: false,
    },
  },
};

export default config;
