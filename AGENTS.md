- Keep dietary eligibility and recovery selection in `src/lib/balans.ts` so onboarding, meal suggestions, and recovery meals use the same rules.
- Reuse dietary selectors and recovery recommendations across pages through focused components so restrictions cannot diverge between views.
- Preserve the existing browser-local storage flow; payments require a separate implementation.
- Bundle fonts through Fontsource CSS imports so rendering does not depend on external font hosts.
- Keep daily habit scoring in `src/lib/habits.ts` and its shared display in `DailyHabits` so logged meals and water use the same score across views; scores describe logging progress, not medical health.
- Parse manual nutrition values through `parseNutrition` before saving so all four macros share decimal and nonnegative validation.
- All AI features (photo log, text log, coach) call Google Gemini through `src/lib/gemini.server.ts` with `GEMINI_API_KEY`; the owner chose their own Google key for lower running cost.

- Cloud sync mirrors the whole local state as one JSON row per user (`user_state`) via `src/lib/cloudsync.ts`; local storage stays the source of truth so the app works offline.
- Keep PRO plans, trial and membership status in `src/lib/tiers.ts` and gate PRO features with `ProGate`/`Paywall` so locks and prices stay consistent; store purchases go through RevenueCat in `src/lib/purchases.ts` with rules in `src/lib/storeSubscription.ts`; the web only has a one-time free trial.
- New users start via one-screen quick start (`quickStartProfile` in `src/lib/balans.ts`) with editable defaults; detailed preferences live in Settings, not a multi-step wizard, to minimise time-to-app.

- Shared AI memory: before larger tasks follow the protocol in the knowledge vault (`/Users/alexholm/Aequiv Obsidian/Aequiv App/WIKI/Workflows/minnesprotokoll.md`). Keep `STATUS.md` and `DECISIONS.md` current; record "Aktiv agent" in `STATUS.md` when you start and clear it when you stop. One agent per project at a time, own branch (`claude/<task>` or `codex/<task>`), PR to `main`.
