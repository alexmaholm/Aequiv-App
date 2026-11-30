import type { CapacitorConfig } from "@capacitor/cli";

// The native app loads the live web app from app.aequiv.com, so login, AI and sync
// use the same server as the website. native-shell/ is only a fallback page.
const config: CapacitorConfig = {
  appId: "com.aequiv.app",
  appName: "Aequiv",
  webDir: "native-shell",
  server: {
    url: "https://app.aequiv.com",
    cleanText: true,
  },
  ios: {
    contentInset: "automatic",
  },
};

export default config;
