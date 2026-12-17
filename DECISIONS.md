# DECISIONS

Beslut hämtade ur `AGENTS.md`. Ursprungsdatum är okända. Nya beslut skrivs här med datum och länk till posten i kunskapsvalvet (`WIKI/Decisions/`).

| Beslut | Skäl / not |
| --- | --- |
| Kostregler och återhämtningsval ligger i `src/lib/balans.ts` | Onboarding, måltidsförslag och återhämtningsmåltider använder samma regler |
| Daglig vanescore i `src/lib/habits.ts` och `DailyHabits` | Samma poäng i alla vyer. Poängen beskriver loggning, inte medicinsk hälsa |
| Lokal lagring är sanningen. Molnsynk speglar hela tillståndet som en JSON-rad per användare (`user_state`, `src/lib/cloudsync.ts`) | Appen fungerar offline |
| Alla AI-funktioner går via Google Gemini i `src/lib/gemini.server.ts` med `GEMINI_API_KEY` | Ägaren valde egen Google-nyckel för lägre driftskostnad |
| PRO-nivåer och prov i `src/lib/tiers.ts`, grindar via `ProGate`/`Paywall` | Konsekventa lås och priser. Butikskop via RevenueCat. Webben har bara ett gratis prov |
| Snabbstart på en skärm (`quickStartProfile`) i stället för flerstegsguide | Kortare tid till appen. Detaljer ligger i Inställningar |
| Näringsvärden parsas med `parseNutrition` innan de sparas | Gemensam decimal- och icke-negativ validering |
| Typsnitt via Fontsource-CSS | Ingen extern fonthost |
| Betalningar kräver separat implementation, befintlig lokal lagring bevaras | |
