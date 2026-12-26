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
| Pris: 79 kr/månad, 199 kr/kvartal, 699 kr/år, alla med 7 dagars gratis provperiod. Webben har bara en engångs-provperiod, köp sker i appen | Beslutat december 2026 (699 kr valdes framför 599 kr efter kalkyl). Källa: handoff-minne, ej omverifierat |
| Claude Code och Codex arbetar samtidigt via egna worktrees, egna grenar och utkast-PR som claim | Beslutat 2026-12-17 av användaren. Se `WIKI/Workflows/git-arbetsflode.md` i valvet |
| Alla 353 övningar visar ett 3D-klipp med den godkända figuren agg84, bara snett framifrån. Ingen övning tas bort eller döljs | Beslutat 2026-12-22 av användaren, som godkände alla klipp 2026-12-26. Se `WIKI/Decisions/2026-12-22-klipp-for-alla-353.md` och `WIKI/Decisions/2026-12-26-klippen-godkanda.md` i valvet |
| Figuren agg84 sparas som mall: nya övningar görs med samma figur, efter guiden i `tools/figure3d/README.md` | Beslutat 2026-12-23 av användaren. Se `WIKI/Decisions/2026-12-23-figuren-som-mall.md` i valvet |
| Muskelkartan är en egen, enkel 2D-teckning, fram och bak: hela muskelytor med glipor på en kropp utan ansikte | Beslutat 2026-12-26 av användaren, som godkände utseendet samma dag. Se `WIKI/Decisions/2026-12-26-muskelkarta-2d.md` i valvet |
| Lokal data tillhör ett konto. Utloggning sparar till molnet och rensar sedan telefonen, och ett nytt konto får aldrig den förras logg | Godkänt 2026-12-26 av användaren (steg 1 i granskningen). `src/lib/cloudsync.ts` |
| Molnsynken minns senast sedda molnkopia (`src/lib/syncBase.ts`), så att den sida som ändrades vinner | Godkänt 2026-12-26 av användaren (steg 1). Tidigare vann alltid molnet |
| Statistik räknar bara avbockade set, utan uppvärmning (`doneSets` i `src/lib/progress.ts`) | Godkänt 2026-12-26 av användaren (steg 2) |
| Alla AI-anrop går genom `ensureAiAllowed` (inloggning och uttryckligt samtycke) | Godkänt 2026-12-26 av användaren (steg 3). Apple 5.1.2(i) |
