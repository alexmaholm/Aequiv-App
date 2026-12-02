import { createStart, createCsrfMiddleware, createMiddleware } from "@tanstack/react-start";

import { renderErrorPage } from "./lib/error-page";
import { attachSupabaseAuth } from "@/integrations/supabase/auth-attacher";
import { isNativeOrigin, serverFnUrl } from "@/lib/nativeOrigins";

const errorMiddleware = createMiddleware().server(async ({ next }) => {
  try {
    return await next();
  } catch (error) {
    if (error != null && typeof error === "object" && "statusCode" in error) {
      throw error;
    }
    console.error(error);
    return new Response(renderErrorPage(), {
      status: 500,
      headers: { "content-type": "text/html; charset=utf-8" },
    });
  }
});

// Start installs this automatically when src/start.ts is absent; defining the
// file opts out, so re-add it explicitly to keep server functions protected
// from cross-site requests.
// The phone apps call from their own origins (see nativeOrigins.ts); everything else must be same-origin.
const csrfMiddleware = createCsrfMiddleware({
  filter: (ctx) => ctx.handlerType === "serverFn",
  secFetchSite: (site, ctx) =>
    site === "same-origin" || isNativeOrigin(ctx.request.headers.get("Origin")),
  origin: (origin, ctx) => origin === new URL(ctx.request.url).origin || isNativeOrigin(origin),
});

// In the phone apps the interface runs on the phone, so server functions are called on the server.
const nativeBuild = import.meta.env["VITE_NATIVE_BUILD"] === "1";
// VITE_API_ORIGIN points a test build at another server, for example a local one.
const apiOrigin = import.meta.env["VITE_API_ORIGIN"] || undefined;
const serverFnFetch: typeof fetch = (input, init) =>
  fetch(typeof input === "string" ? serverFnUrl(input, nativeBuild, apiOrigin) : input, init);

export const startInstance = createStart(() => ({
  functionMiddleware: [attachSupabaseAuth],
  requestMiddleware: [errorMiddleware, csrfMiddleware],
  serverFns: { fetch: serverFnFetch },
}));
