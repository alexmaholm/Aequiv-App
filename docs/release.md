# Publicera Aequiv i App Store och Google Play

## Läget

Apparna är ett Capacitor-skal som laddar `https://app.aequiv.com`. Allt som publiceras på webben syns
därför direkt i apparna, utan ny version i butikerna.

Klart i projektet:

- Aequivs ikon och startbild för iOS och Android (källfiler i `assets/`).
- Mörk bakgrund från första bildrutan, och startbilden ligger kvar tills första skärmen är ritad.
- Egen sida när nätet saknas (`native-shell/offline.html`), som försöker igen när telefonen är online.
- Safe area sköts i CSS (`contentInset: "never"`), så sidhuvudet ligger lika på alla flikar.
- Vibration via iOS och Androids inbyggda motor (`@capacitor/haptics`).
- Behörigheter: kamera, mikrofon och taligenkänning på iOS, kamera och mikrofon på Android.
- `ITSAppUsesNonExemptEncryption = NO`, så App Store Connect inte frågar om export vid varje uppladdning.
- Hälsa-synken är dold tills ett riktigt HealthKit- och Health Connect-tillägg finns.
- Skärmbilder för App Store, 6,9 tum (1320 × 2868): `store/ios-6.9/`.

Testat i iOS-simulatorn (iPhone 17 och iPhone 18 Pro Max). Inte testat på en riktig telefon.
Android är inte byggt, eftersom Android Studio inte är installerat på datorn.

## Det bara du kan göra

### Konton

- Apple Developer Program, 99 USD per år: https://developer.apple.com/programs/
- Google Play Console, 25 USD en gång: https://play.google.com/console

### iOS

1. Kör `bun install`, `npx cap sync ios` och `npx cap open ios`.
2. I Xcode: välj målet **App**, sedan **Signing & Capabilities**, och välj ditt team. Bundle id är
   `com.aequiv.app`.
3. Koppla in din iPhone och tryck **Run**. Gå igenom listan under "Kontrollera på riktig telefon".
4. Skapa appen i App Store Connect med samma bundle id.
5. Lägg upp produkterna för PRO i App Store Connect och koppla dem i RevenueCat. Loggen visar idag
   att RevenueCat inte hittar några erbjudanden ("offerings").
6. I Xcode: **Product → Archive → Distribute App → TestFlight**.

### Android

1. Installera Android Studio. JDK och Android SDK ingår.
2. Kör `npx cap sync android` och `npx cap open android`.
3. Kör på en telefon eller emulator.
4. **Build → Generate Signed Bundle (.aab)**. Skapa en uppladdningsnyckel och spara den säkert.
   Utan den går det inte att uppdatera appen.
5. Skapa appen i Play Console. Ladda upp `.aab` till spåret **Internal testing** först.
6. Google Play godtar som mest förhållandet 2:1. Skärmbilderna i `store/ios-6.9/` är högre än så och
   behöver beskäras för Play.

### Butikstexter och integritet

- Kategori: Hälsa och träning.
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
- **Logga in med Apple:** Apple kräver det när Google-inloggning finns. Knappen finns, men Apple och
  Google måste vara aktiverade som providers i Supabase.

## Kontrollera på riktig telefon

- Första starten: hur lång tid tills startskärmen syns? I en helt ny simulator tog det upp till
  50 sekunder. En riktig iPhone är sannolikt snabbare, men det behöver mätas.
- Notch, Dynamic Island och hemindikatorn: sidhuvud och flikrad.
- Vibration när du loggar mat, vatten och avslutar ett pass.
- Kamera (fotologg och streckkod) och mikrofon (röstloggning).
- Flygplansläge: sidan "Ingen anslutning" och "Försök igen".
- Köp och "Återställ köp" i TestFlight med sandlådekonto.

## Före lansering (rekommenderat)

1. **Bygg in gränssnittet i appen** i stället för att ladda det från webben. Då startar appen utan nät
   och snabbare första gången, och risken minskar att Apple avvisar den som "en webbsida"
   (riktlinje 4.2). Server-funktionerna (AI, synk) anropas då direkt mot `app.aequiv.com`.
2. **HealthKit och Health Connect** med ett riktigt tillägg, så att Hälsa-synken kan visas igen.
3. **Migrering 0003** (`drizzle/migrations/0003_ai_usage.sql`) körs innan PR #37 slås ihop.
