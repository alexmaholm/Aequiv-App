/** True in the iOS and Android build (npm run build:native), false on the web. */
export const NATIVE_BUILD = import.meta.env["VITE_NATIVE_BUILD"] === "1";
