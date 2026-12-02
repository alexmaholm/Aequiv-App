/**
 * The iOS and Android apps ship the interface inside the app and call the server functions on
 * app.aequiv.com from these origins. Server functions authenticate with a Bearer token, not cookies,
 * so allowing these origins does not open a cross-site request forgery path.
 */
export const NATIVE_ORIGINS: readonly string[] = [
  "capacitor://localhost", // iOS
  "https://localhost", // Android
];

/** Where the native build sends server-function calls. */
export const API_ORIGIN = "https://app.aequiv.com";

export const SERVER_FN_PREFIX = "/_serverFn";

export function isNativeOrigin(origin: string | null | undefined): boolean {
  return !!origin && NATIVE_ORIGINS.includes(origin);
}

/** CORS headers for a server-function request from a native origin. */
export function corsHeaders(origin: string, requestedHeaders?: string | null): Headers {
  const h = new Headers({
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Expose-Headers": "*",
    "Access-Control-Max-Age": "600",
    Vary: "Origin",
  });
  if (requestedHeaders) h.set("Access-Control-Allow-Headers", requestedHeaders);
  return h;
}

/**
 * Server-function URLs are relative ("/_serverFn/…"). Inside the app they would hit the phone
 * itself, so the native build points them at the server.
 */
export function serverFnUrl(input: string, native: boolean, apiOrigin = API_ORIGIN): string {
  return native && input.startsWith(SERVER_FN_PREFIX) ? apiOrigin + input : input;
}
