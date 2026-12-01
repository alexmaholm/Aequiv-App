import { QueryClient } from "@tanstack/react-query";
import { createRouter } from "@tanstack/react-router";
import { routeTree } from "./routeTree.gen";

let filtersTransitions = false;

export const getRouter = () => {
  const queryClient = new QueryClient();

  const router = createRouter({
    routeTree,
    context: { queryClient },
    scrollRestoration: true,
    defaultPreloadStaleTime: 0,
    // Only when the page changes: search params (opening a dialog) must not crossfade the screen.
    defaultViewTransition: { types: ({ pathChanged }) => (pathChanged ? ["page"] : false) },
  });

  // A quick second tap skips the running transition. That is expected, not an error to report.
  if (typeof window !== "undefined" && !filtersTransitions) {
    filtersTransitions = true;
    window.addEventListener("unhandledrejection", (e) => {
      if (e.reason instanceof DOMException && /transition/i.test(e.reason.message))
        e.preventDefault();
    });
  }

  return router;
};
