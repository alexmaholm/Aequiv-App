# STATUS

Uppdaterad: 2026-12-26. Varje avsnitt anger källa och datum. Uppgifter från Claudes gamla handoff-minne (2026-12-01 och 12-07) är **inte verifierade nu**.

Pågående arbete visas inte här utan av öppna (utkast-)PR:er: kör `gh pr list`. Regler: se `AGENTS.md` och kunskapsvalvet (`wiki/Workflows/git-arbetsflode.md`).

## Kod (källa: git och `REVIEW.md`, 2026-12-17)
- Aktuell `main`: kör `git log origin/main -1` (skriv inte commit eller PR-nummer här, det blir fel direkt). Senaste kodändringar: 3D-klippen (PR #64, 2026-12-26), PR #49 (inloggning från startskärmen, toasts under Dynamic Island, 2026-12-18) och PR #50 (signering av Android-release, 2026-12-07).
- Servern kräver inloggning för alla AI-funktioner, och fotogränsen räknar följdfrågor. Textlogg och coach har dagliga serverbegränsningar (30 och 40 per dag, migrering `0003_ai_usage.sql`).
- Migreringarna `0001`–`0003` i `drizzle/migrations/` ska köras före deploy av koden som använder dem. Om den är körd är okänt.
- **3D-klipp för övningarna (på `main` sedan 2026-12-26, PR #64):** alla 353 inbyggda övningar visar ett klipp, i övningsbanken och under passet. Ägaren godkände alla klipp 2026-12-26. 339 filmer med stillbild, 46 MB, ligger i `src/assets/clips/`. En film hämtas först när övningen öppnas. Vilket klipp en övning visar styrs av `clipKey` och `OWN_KEY` i `src/lib/exerciseClips.ts`. Egna övningar har inget klipp.
- **Muskelkartan (2026-12-26, PR #65):** en egen, enkel 2D-kropp, fram och bak, visas på startskärmen, Hem och Träning. Ägaren godkände utseendet 2026-12-26. Teckningen ligger i `src/components/bodyShapes.ts`.
- **Bilderna i `store/` och på aequiv.com visar den nya kartan (2026-12-26):** skärmbilder ur iOS-simulatorn med påhittad data. Figuren överst på hemsidan (`marketing/index.html`) och i delningsbilden `marketing/img/og.jpg` använder appens former. Ändras `bodyShapes.ts` måste de göras om. Inget är uppladdat till butikerna av det arbetet.
- Klippen kommer från utkast-PR #62. Den omritade övningsfiguren i samma PR följde inte med och är inte godkänd.
- Figuren är sparad som mall för nya övningar: filerna i ägarens privata arkiv (`RAW/figur-agg84/` i valvet), guiden i `tools/figure3d/README.md`. Känd avvikelse: i Marklyft med hantlar vänder hantlarna vid smalbenen, fast texten säger "från golvet".
- **Telefonapparna saknar klippen och den nya muskelkartan** tills nya versioner är uppladdade. Båda byggdes 2026-12-26 med alla 339 klipp och den nya muskelkartan: Android 1.1 (`versionCode` 2, 53 MB, osignerat) och iPhone (Release, byggnummer 2, 57 MB). Filmerna följer med i appen och fungerar utan nät. I iOS-simulatorn startar de själva, även i batterisparläge och efter att appen legat i bakgrunden. iPhone-versionen är installerad på ägarens telefon ovanpå den gamla: loggfilen är kvar och appen startar. Ägaren provade starttid, logg, filmer, flygplansläge och batterisparläge på telefonen 2026-12-26: allt fungerade. Resten av listan "Kontrollera på riktig telefon" i `docs/release.md` är inte genomgången. Inget är provat på Android.
- Hemsidans omdesign är pausad på `web/snyggare-hemsida` (utkast-PR). Dess egna beskurna bilder `marketing/img/del-*.jpg` visar den gamla muskelkartan och måste bytas när arbetet fortsätter.

## Lansering (källa: handoff-minne 2026-12-01 till 12-07, ej verifierat)
- **App Store Connect:** appen Aequiv finns (bundle-ID `com.aequiv.app`, SKU `aequiv-ios`). Prenumerationsgruppen "Aequiv PRO" har tre produkter (se `DECISIONS.md`). Status: Prepare for Submission. Paid Apps Agreement väntar på användaruppgifter (bankkonto). Saknas: svenska visningsnamn och beskrivning, granskningsbild, tillgänglighet.
- **Google Play (kontrollerat i Play Console 2026-12-26):** appen `com.aequiv.app` finns som utkast. Internt test är inte startat: 1.0 (uppladdad 2026-12-04) ligger som utkast och inga testare är valda. Play App Signing är på. Uppladdningsnyckeln från 2026-12-04 gäller, men lösenordet saknas. Hittar ägaren det inte behövs en ny nyckel och "Begär återställning" i Play Console, efter ägarens ja. Ägarens id är verifierat. Enhet och telefonnummer är inte kontrollerade. Därefter 14 dagars slutet test med 12 testare före produktionsansökan.
- **RevenueCat:** projekt "Aequiv", entitlement `aequiv_pro`, erbjudandet `default`. Play-appen saknar JSON-nyckel för servicekonto.
- **Bygge (Android):** `bun install`, `npm run build:native`, sedan `./gradlew bundleRelease` i `android/` med JDK 21 och Android SDK. JDK 21 ligger i `~/Library/Java/` på ägarens dator (`java_home` hittar den inte). Signering via `android/keystore.properties` (gitignorerad). Utan den blir paketet osignerat och kan signeras efteråt med `jarsigner`. Räkna med 2 GB extra på disken under bygget.
- **Hosting:** Vercel, `aequiv-app` serverar app.aequiv.com, `aequiv-marketing` (rotmapp `marketing`) serverar aequiv.com.

## Nästa steg
Ägaren avgör riktningen. Förslag enligt handoff, i ordning:
1. Användaren: slutföra Play-verifiering och bankkonto i App Store Connect.
2. Claude/Codex: ladda upp telefonversionerna med 3D-klippen. Android 1.1: signera och lägg i internt test när uppladdningsnyckeln är löst. iOS: arkivera med byggnummer 2 eller högre och ladda upp till TestFlight (bygge 1 kan finnas sedan 3 december, inte kontrollerat). Bygg om först om appen har ändrats sedan 2026-12-26. Båda uppladdningarna kräver ägarens ja.
3. Ägaren avgör: de tre luckorna i `store/privacy-answers-sv.md`: RevenueCat-kunden tas inte bort vid kontoradering (kräver hemlig API-nyckel; räknartabellerna rensas sedan #59), hostingleverantör i policyn, policyns datum. RevenueCat står redan i policyn (sedan 2026-12-02).
4. Ägaren: lägg in texterna från `store/listing-sv.md` (klara, kontrollerade 2026-12-18) i App Store Connect och Play Console, fyll i supportadressen för Play och kontrollera Apple App Privacy och Googles Data safety mot `store/privacy-answers-sv.md`.
5. Därefter `roadmap.md`: etapp 4 (träningslyft).
