# Underlag: App Privacy (Apple) och Data safety (Google)

Framtaget 2026-12-18 ur koden på `main` och `marketing/integritet.html`. Det är ett **förslag att kontrollera** i butikernas konsoler, inte ett inskickat svar. Rader märkta **Ägaren avgör** beror på något koden inte kan svara på.

## Det koden gör
- Allt sparas lokalt (`balans:v1`). Utan konto lämnar ingenting telefonen, utom sökningar mot Open Food Facts (bara söktexten) och AI-anrop (se nedan).
- Med konto: en kopia av all data (profil, måltider, pass, vikt, vanor, medlemskap) i Supabase, tabellen `user_state`, plus e-postadressen i inloggningen.
- AI (foto, text, coach) skickas via `app.aequiv.com` till Google Gemini, först när användaren har tillåtit det i appen. Coachen skickar även vikt, kostval, allergier och logg. Bilder sparas inte av oss. Servern sparar bara räknare per användare och dag (`photo_usage`, `ai_usage`).
- Köp: RevenueCat får köphistorik och, vid inloggning, konto-id (`Purchases.logIn`).
- Inga annonser, inga analys- eller spårningsbibliotek, ingen delning för marknadsföring.

## Apple App Privacy
Spårning (tracking): **Nej**.

| Datatyp | Samlas in | Kopplad till användaren | Syfte |
| --- | --- | --- | --- |
| E-postadress | Ja (med konto) | Ja | Appens funktion (konto) |
| Användar-id | Ja (med konto) | Ja | Appens funktion |
| Hälsa och träning (pass, vikt, vatten, sömn) | Ja (med konto, synkad kopia) | Ja | Appens funktion |
| Mat och dryck (måltider) | Ja (med konto) | Ja | Appens funktion (kategori: Annat användarinnehåll) |
| Köp | Ja | Ja (vid inloggning) | Appens funktion (RevenueCat) |
| Foton | **Ägaren avgör** | – | Appens funktion. Bilden skickas till Gemini och sparas inte av oss, men Apple räknar uppladdning som insamling om mottagaren kan komma åt den längre än själva svaret. Försiktigt val: ange Foton som insamlat, ej kopplat, syfte appens funktion |
| Annat användarinnehåll (fritext till AI och coach) | **Ägaren avgör** | – | Samma resonemang som foton |

## Google Data safety
- Delas data med tredje part? **Ja, med tjänsteleverantörer** (Google Gemini för AI, RevenueCat för köp). Leverantörer som behandlar data för vår räkning räknas hos Google inte som "delning", men svara efter Googles egna definition i konsolen.
- Krypterad vid överföring: **Ja** (HTTPS).
- Kan användaren begära radering: **Ja**, i appen (Inställningar, "Radera konto och all data"). Ange även länk till raderingsinformation om konsolen frågar: https://www.aequiv.com/integritet.
- Insamlade typer: e-post, användar-id, hälsa och kondition, måltider (annan användarinformation), köphistorik, foton (se ovan). Inget är obligatoriskt för kärnfunktionerna: appen fungerar utan konto.

## Luckor mellan policy, kod och svaren
1. **RevenueCat-kunden raderas inte automatiskt** vid kontoradering. Policyn säger det sedan 2026-12-26 och erbjuder radering på begäran. Någon måste alltså göra det för hand i RevenueCat när en begäran kommer.
2. **AI-träning:** policyn lovar inte att Google avstår från att träna på datan, eftersom det beror på om Gemini-nyckeln hör till ett projekt med betalning på. Ägaren bekräftar.

Åtgärdat 2026-12-26: Vercel och Supabase står i policyn, datumet är uppdaterat, texten om hälsodata stämmer med vad coachen skickar, och appen frågar om lov före första AI-anropet. Räknartabellerna raderas sedan #59.
