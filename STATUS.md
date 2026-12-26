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
- **Telefonapparna (2026-12-26):** båda är byggda med alla 339 klipp och den nya muskelkartan. Filmerna följer med i appen och fungerar utan nät. iPhone 1.0 (5) ligger på TestFlight, bara för ägaren. Android 1.1 (`versionCode` 2, 53 MB) är signerad men inte uppladdad. Ägaren provade starttid, logg, filmer, flygplansläge och batterisparläge på sin iPhone med ett utvecklarbygge, 1.0 (2), med samma innehåll: allt fungerade. Telefonen hade kvar det bygget vid kontrollen samma kväll, så TestFlight-versionen är inte provad, och kamera, inloggning och köp är inte bekräftade. Resten av listan "Kontrollera på riktig telefon" i `docs/release.md` är inte genomgången. Inget är provat på Android.
- Hemsidans omdesign är pausad på `web/snyggare-hemsida` (utkast-PR). Dess egna beskurna bilder `marketing/img/del-*.jpg` visar den gamla muskelkartan och måste bytas när arbetet fortsätter.
- **Granskningen 2026-12-26, steg 1–3:** dataskydd, rätt siffror och App Store-krav är åtgärdade i kod och provade med tester och i webbläsare. **Inte provat i iOS-simulator eller på telefon**, och inte mot riktig Supabase. TestFlight 1.0 (5) och Android 1.1 är byggda före ändringarna, så båda behöver nya byggen. Kvar från granskningen: steg 4–7 (träningen, mat och allergi, PRO-kontroll på servern, putsning).
- **Ägaren behöver bekräfta:** att `GEMINI_API_KEY` hör till ett projekt med betalning på. Policyn lovar därför inte längre något om AI-träning.

## Lansering (källa: handoff-minne 2026-12-01 till 12-07, ej verifierat)
- **App Store Connect:** appen Aequiv finns (bundle-ID `com.aequiv.app`, SKU `aequiv-ios`). Prenumerationsgruppen "Aequiv PRO" har tre produkter (se `DECISIONS.md`). Status: Prepare for Submission. Avtal (Paid Apps Agreement), bankkonto och skatteblanketter är aktiva (kontrollerat 2026-12-26). DAC7-uppgifter saknas (Business, Compliance, Add Info) och krävs innan appen kan skickas in. TestFlight har bygge 1–5. Apple visar nya frågor om åldersgräns under App Information. Saknas: svenska visningsnamn och beskrivning, granskningsbild, tillgänglighet.
- **Google Play (kontrollerat i Play Console 2026-12-26):** appen `com.aequiv.app` finns som utkast. Internt test är inte startat: 1.0 (uppladdad 2026-12-04) ligger som utkast och inga testare är valda. Play App Signing är på. Uppladdningsnyckeln är bytt, eftersom lösenordet till den från 2026-12-04 saknades. Google har tagit emot den nya, som börjar gälla 2026-12-28 kl. 21:00. Tidigast då kan 1.1 laddas upp. Ägarens id är verifierat. Enhet och telefonnummer är inte kontrollerade. Därefter 14 dagars slutet test med 12 testare före produktionsansökan.
- **RevenueCat:** projekt "Aequiv", entitlement `aequiv_pro`, erbjudandet `default`. Play-appen saknar JSON-nyckel för servicekonto.
- **Bygge (Android):** `bun install`, `npm run build:native`, sedan `./gradlew bundleRelease` i `android/` med JDK 21 och Android SDK. JDK 21 ligger i `~/Library/Java/` på ägarens dator (`java_home` hittar den inte). Signering via `android/keystore.properties` (gitignorerad). Utan den blir paketet osignerat och kan signeras efteråt med `jarsigner`. Räkna med 2 GB extra på disken under bygget.
- **Hosting:** Vercel, `aequiv-app` serverar app.aequiv.com, `aequiv-marketing` (rotmapp `marketing`) serverar aequiv.com.

## Nästa steg
Ägaren avgör riktningen. Förslag enligt handoff, i ordning:
1. Användaren: slutföra Play-verifiering och fylla i DAC7-uppgifterna i App Store Connect.
2. Android 1.1, tidigast 2026-12-28 kl. 21:00 och efter ägarens ja: lägg det signerade paketet i internt test och välj testare. Ägaren väljer själv filen i webbläsaren. Ska ändringar efter 2026-12-26 med krävs ett nytt bygge, som ägaren signerar. iPhone: ägaren uppdaterar till 1.0 (5) i TestFlight, utan att ta bort appen först (loggen ligger i telefonen), och provar kamera, inloggning och köp.
3. Ägaren avgör: om RevenueCat-kunden ska tas bort automatiskt vid kontoradering (kräver hemlig API-nyckel). Policyn säger nu att den ligger kvar och raderas på begäran.
4. Ägaren: lägg in texterna från `store/listing-sv.md` (klara, kontrollerade 2026-12-18) i App Store Connect och Play Console, fyll i supportadressen för Play och kontrollera Apple App Privacy och Googles Data safety mot `store/privacy-answers-sv.md`.
5. Därefter `roadmap.md`: etapp 4 (träningslyft).
