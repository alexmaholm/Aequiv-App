# STATUS

Uppdaterad: 2026-12-26. Varje avsnitt anger källa och datum. Uppgifter från Claudes gamla handoff-minne (2026-12-01 och 12-07) är **inte verifierade nu**.

Pågående arbete visas inte här utan av öppna (utkast-)PR:er: kör `gh pr list`. Regler: se `AGENTS.md` och kunskapsvalvet (`wiki/Workflows/git-arbetsflode.md`).

## Kod (källa: git och `REVIEW.md`, 2026-12-17)
- Aktuell `main`: kör `git log origin/main -1` (skriv inte commit eller PR-nummer här, det blir fel direkt). Senaste kodändringar: PR #49 (inloggning från startskärmen, toasts under Dynamic Island, 2026-12-18) och PR #50 (signering av Android-release, 2026-12-07).
- Servern kräver inloggning för alla AI-funktioner, och fotogränsen räknar följdfrågor. Textlogg och coach har dagliga serverbegränsningar (30 och 40 per dag, migrering `0003_ai_usage.sql`).
- Migreringarna `0001`–`0003` i `drizzle/migrations/` ska köras före deploy av koden som använder dem. Om den är körd är okänt.
- **3D-klipp för övningarna (2026-12-24):** alla 353 inbyggda övningar har ett klipp, renderat och granskat, men inget ligger på `main`. De finns i utkast-PR:en från `claude/ovningar-agg84-de4d0a`, som bygger på `feat/exercise-3d-curl`. Ägaren godkände alla klipp 2026-12-26. Merge väntar på ägarens ja. Figuren är sparad som mall för nya övningar: filerna i ägarens privata arkiv (`RAW/figur-agg84/` i valvet), guiden i `tools/figure3d/README.md` på grenen.
- Hemsidans omdesign är pausad på `web/snyggare-hemsida` (utkast-PR).

## Lansering (källa: handoff-minne 2026-12-01 till 12-07, ej verifierat)
- **App Store Connect:** appen Aequiv finns (bundle-ID `com.aequiv.app`, SKU `aequiv-ios`). Prenumerationsgruppen "Aequiv PRO" har tre produkter (se `DECISIONS.md`). Status: Prepare for Submission. Paid Apps Agreement väntar på användaruppgifter (bankkonto). Saknas: svenska visningsnamn och beskrivning, granskningsbild, tillgänglighet.
- **Google Play:** appen `com.aequiv.app` finns som utkast. Version 1.0 är uppladdad (2026-12-04) till internt test, utan testare. Play App Signing är på. Användarens verifiering (enhet, telefonnummer, id) var pågående. Ny uppladdningsnyckel väntar på användarens ja. Därefter 14 dagars slutet test med 12 testare före produktionsansökan.
- **RevenueCat:** projekt "Aequiv", entitlement `aequiv_pro`, erbjudandet `default`. Play-appen saknar JSON-nyckel för servicekonto.
- **Bygge (Android):** `bun install`, `npm run build:native`, sedan `./gradlew bundleRelease` i `android/` med JDK 21 och Android SDK. Signering via `android/keystore.properties` (gitignorerad).
- **Hosting:** Vercel, `aequiv-app` serverar app.aequiv.com, `aequiv-marketing` (rotmapp `marketing`) serverar aequiv.com.

## Nästa steg
Ägaren avgör riktningen. Förslag enligt handoff, i ordning:
1. Användaren: slutföra Play-verifiering och bankkonto i App Store Connect.
2. Claude/Codex: signerad `.aab` och internt test när uppladdningsnyckel finns.
3. Ägaren avgör: de tre luckorna i `store/privacy-answers-sv.md`: RevenueCat-kunden tas inte bort vid kontoradering (kräver hemlig API-nyckel; räknartabellerna rensas sedan #59), hostingleverantör i policyn, policyns datum. RevenueCat står redan i policyn (sedan 2026-12-02).
4. Ägaren: lägg in texterna från `store/listing-sv.md` (klara, kontrollerade 2026-12-18) i App Store Connect och Play Console, fyll i supportadressen för Play och kontrollera Apple App Privacy och Googles Data safety mot `store/privacy-answers-sv.md`.
5. Därefter `roadmap.md`: etapp 4 (träningslyft).
