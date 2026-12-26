# Publicera Aequiv i App Store och Google Play

## Så fungerar appen

Gränssnittet är inbyggt i appen. Det byggs med `npm run build:native`, som skriver `native-dist/` och
synkar det till iOS och Android. Appen startar och fungerar utan nät: logga mat och pass, vanor,
framsteg, muskelkartan och inställningar.

Appen är beroende av tre tjänster:

| Tjänst                   | Används till                                                             |
| ------------------------ | ------------------------------------------------------------------------ |
| `app.aequiv.com`         | AI: fotologg, textlogg och coach. Gemini-nyckeln ligger bara på servern. |
| Supabase                 | Konto, inloggning och molnsynk                                           |
| RevenueCat och butikerna | Köp av PRO                                                               |

Om `app.aequiv.com` ligger nere fungerar allt utom AI.

### Viktigt vid ändringar

- **Gränssnittet ändras bara via en ny appversion.** Det som publiceras på webben syns inte i apparna
  förrän ett nytt bygge ligger i butikerna.
- **Serverfunktionerna delas med äldre appversioner.** En app som redan är installerad anropar
  funktionerna på `app.aequiv.com` med de id:n den byggdes med. Byt inte namn på, flytta inte och ta inte
  bort en serverfunktion (`createServerFn` i `src/lib/*.functions.ts`) som en publicerad appversion
  använder. Lägg till en ny i stället och ta bort den gamla när ingen använder den längre.
- **Servern godkänner apparnas ursprung** (`capacitor://localhost` och `https://localhost`) i CSRF-skyddet
  och med CORS. Se `src/lib/nativeOrigins.ts`, `src/start.ts` och `src/server.ts`.

## Klart i projektet

- Aequivs ikon och startbild för iOS och Android (källfiler i `assets/`).
- Mörk bakgrund från första bildrutan.
- Safe area sköts i CSS (`contentInset: "never"`), så sidhuvudet ligger lika på alla flikar.
- Vibration via iOS och Androids inbyggda motor (`@capacitor/haptics`).
- Behörigheter: kamera, mikrofon och taligenkänning på iOS, kamera och mikrofon på Android.
- Apple Watch: klockan visar passet som startats på telefonen. Set, reps, vikt, vila och puls sköts från
  handleden även när telefonen är låst. Logiken finns i `src/lib/watch.ts`, `src/lib/watchEvents.ts` och
  `ios/App/AequivWatch/`. Kör `npm run test:watch-swift` efter ändringar.
- `ITSAppUsesNonExemptEncryption = NO`, så App Store Connect inte frågar om export vid varje uppladdning.
- Hälsa-synken är dold tills ett riktigt HealthKit- och Health Connect-tillägg finns.
- Navigering som i en app: flikbyten sparas inte i historiken, men undersidor gör det. Tillbaka-länkar
  går tillbaka till sidan man kom ifrån.
- iPhone: svep från vänsterkanten går tillbaka från en undersida, och sidan som helhet studsar inte
  (`ios/App/App/AppViewController.swift`).
- Android: bakåtknappen stänger först ett öppet fönster, går sedan tillbaka från en undersida, sedan
  till Hem, och lägger till sist appen i bakgrunden (`src/lib/backNavigation.ts`).
- Dra för att uppdatera hämtar ändringar från molnet i apparna, i stället för att ladda om sidan.
- Skärmbilder för App Store, 6,9 tum (1320 × 2868): `store/ios-6.9/`.

Testat i iOS-simulatorn. Appen ritar sin första sida 0,3–0,4 sekunder efter att webbvyn har startat.
Simulatorn lägger till flera sekunder för att starta WebKit, så starttiden måste mätas på en riktig
telefon. Android 1.0 är byggd och signerad lokalt (se STATUS och PR #50), men inte starttidsmätt på telefon.

Övningarnas 3D-klipp följer med i apparna och gör dem ungefär 46 MB större (testbygget för iOS gick från
34 till 80 MB, Android-paketet från 7 till 53 MB). Starttiden i simulatorn är densamma med och utan klipp.
Höj `versionCode` i `android/app/build.gradle` före varje ny uppladdning till Google Play: 1.0 har 1 och 1.1
har 2.

## Inloggning i apparna

| Plattform | Inloggning                                                                                     |
| --------- | ---------------------------------------------------------------------------------------------- |
| iPhone    | Logga in med Apple (telefonens eget fönster) och e-post                                        |
| Android   | E-post                                                                                         |
| Webben    | Google och e-post. Apple när ett Services ID finns, se `WEB_APPLE_READY` i `src/lib/signIn.ts` |

- **Apple på iPhone kräver en inställning i Supabase:** Authentication → Sign In / Providers → Apple.
  Slå på, och skriv `com.aequiv.app` under Client IDs. Ingen nyckel behövs för inloggning i appen.
- **Google i apparna** kräver klient-id:n för iOS och Android från Google Cloud. Android-id:t behöver
  SHA-1 från signeringsnyckeln. Tills dess visas knappen bara på webben, där den fungerar.
- **Länkar i mejl** (bekräfta konto, nytt lösenord) öppnas alltid på `app.aequiv.com`, även när kontot
  skapas i appen.

## Det bara du kan göra

### Konton

- Apple Developer Program, 99 USD per år: https://developer.apple.com/programs/
- Google Play Console, 25 USD en gång: https://play.google.com/console

### iOS

1. Kör `bun install` och `npm run build:native`, sedan `npx cap open ios`.
2. I Xcode: välj målet **App**, sedan **Signing & Capabilities**, och välj ditt team. Bundle id är
   `com.aequiv.app`.
3. Koppla in din iPhone och tryck **Run**. Gå igenom listan under "Kontrollera på riktig telefon".
4. Skapa appen i App Store Connect med samma bundle id.
5. Lägg upp produkterna för PRO i App Store Connect och koppla dem i RevenueCat. Loggen visar idag att
   RevenueCat inte hittar några erbjudanden ("offerings").
6. I Xcode: **Product → Archive → Distribute App → TestFlight**.
7. Under **Pricing and Availability**: välj bara **Sverige** till att börja med (se nedan).

### Android

1. Installera Android Studio. JDK och Android SDK ingår.
2. Kör `npm run build:native` och `npx cap open android`.
3. Kör på en telefon eller emulator.
4. **Build → Generate Signed Bundle (.aab)**. Skapa en uppladdningsnyckel och spara den säkert.
   Försvinner den går den att byta i Play Console (**Begär återställning**, cirka två dygns väntan).
5. Skapa appen i Play Console. Ladda upp `.aab` till spåret **Internal testing** först.
6. Google Play godtar som mest förhållandet 2:1. Skärmbilderna i `store/ios-6.9/` är högre än så och
   behöver beskäras för Play.

### Butikstexter och integritet

- Kategori: Hälsa och träning.
- **Apple Watch:** App Store kräver egna skärmbilder för klockan. De är inte gjorda. Klockappens version och
  byggnummer måste vara samma som iPhone-appens, så ändra dem för båda målen i Xcode.
- **Kontrollera före inskick:** Apples riktlinje 3.2.2 om att ta betalt för funktioner som är inbyggda i
  enheten. Puls och sammanfattning på klockan ingår i PRO, medan allt annat på klockan är gratis.
- Integritetspolicy: https://www.aequiv.com/integritet. Support: https://www.aequiv.com/support.
- Apples "App Privacy" och Googles "Data safety" ska stämma med integritetspolicyn:
  - **E-post:** för konto, om man skapar ett.
  - **Hälsa och träning** (pass, måltider, vikt): sparas på telefonen. Med konto synkas en kopia till
    molnet.
  - **Foton och text:** skickas till Google Gemini när man använder en AI-funktion. Vi sparar inte
    bilderna.
  - **Köp:** hanteras via RevenueCat.
  - Ingen spårning och inga annonser.
- **Radera konto:** krävs i appen och finns redan under Inställningar.

## Kontrollera på riktig telefon

- Starttid: från tryck på ikonen till startskärmen, både första gången och därefter.
- Notch, Dynamic Island och hemindikatorn: sidhuvud och flikrad.
- Flygplansläge: appen ska starta och allt utom AI fungera.
- Övningsfilmerna, i flygplansläge: öppna en övning i övningsbanken och en under ett pass. Filmen ska
  starta själv utan ljud, gå runt och stanna i sidan. Prova också i batterisparläge.
  Där ska den också starta, eftersom den öppnas med ett tryck. Startar den inte visar iPhone en
  startknapp på bilden.
- Vibration när du loggar mat, vatten och avslutar ett pass.
- Svep bakåt från Inställningar och Integritet. Sidan ska inte studsa när du drar förbi kanten.
- Android: bakåtknappen med ett öppet fönster, på en undersida, på en annan flik och på Hem.
- Kamera (fotologg och streckkod) och mikrofon (röstloggning).
- Inloggning med e-post, sedan en AI-funktion (anropet går till `app.aequiv.com`).
- Köp och "Återställ köp" i TestFlight med sandlådekonto.
- Vilotimern: starta en vila, lås telefonen. Notisen ska komma när vilan är slut, och tiden ska stämma när
  du låser upp.

### Apple Watch

Kräver watchOS 10 eller senare. Efter varje punkt: jämför antalet set på klockan och telefonen.

- Starta ett pass med **Starta på klockan** och kör hela passet med telefonen låst i fickan.
- Lämna telefonen i ett annat rum under några set och gå sedan tillbaka.
- Svep bort Aequiv på telefonen mitt i passet, logga två set på klockan och öppna appen igen.
- Starta om klockan mitt i passet och öppna Aequiv på klockan.
- Markera set omväxlande på telefonen och klockan. Bocka ur ett set på telefonen som klockan markerat.
- Vilan ska ge en vibration, inte två, med telefonen låst och handleden nere.
- Markera ett set på klockan, öppna Aequiv på telefonen, stäng appen direkt och öppna den igen. Setet ska
  vara kvar.
- Lägg in en vikt som inte går jämnt upp i 2,5 (till exempel 61 kg). Klockan ska visa 61 tills du vrider på
  kronan.
- "Släng mätningen" med telefonen utom räckhåll och starta sedan samma pass igen. Set ska synas på båda.
- Säg nej till Hälsa. Set, reps och vikt ska fungera ändå.
- Avsluta från klockan, från telefonen och med "Släng mätningen". Passet ska finnas i Hälsa en gång efter de
  två första och inte alls efter det sista.
- Gratis: ingen puls visas. PRO: puls, kalorier och sammanfattning visas.

## Internationellt efter Sverige

Appen lanseras i Sverige först. Inför fler länder:

- **Språk:** all text är svensk och skriven direkt i koden. Lägg in språkhantering och börja med
  engelska. Datum och tal formateras i dag som svenska (`sv-SE`) på många ställen.
- **Butikerna:** Apple och Google räknar om priset till varje lands valuta. Länder väljs under
  tillgänglighet. Butikstexter, skärmbilder och integritetspolicy behövs på varje språk.
- **Innehåll:** livsmedelsdatabasen och näringsråden utgår från Sverige (NNR 2023). Enheter som pund
  och kilojoule behöver stöd där de används.
- **Juridik:** villkor och integritetspolicy för varje marknad, och moms och skatt per land via butikerna.

## Senare

- HealthKit och Health Connect med ett riktigt tillägg, så att Hälsa-synken kan visas igen.
