# Apple Watch: sköt passet från handleden

Status: godkänd av ägaren 2026-12-26.

## Varför

Appen är inte lanserad, och ägaren vill ha klockstödet på plats före lanseringen om det går hyfsat fort. På gymmet ska telefonen kunna ligga låst i fickan medan klockan sköter passet.

**Klart när** ägaren har kört ett riktigt gympass från klockan, med telefonen låst i fickan, utan förlorade eller dubbla set.

## Det här ingår

1. Klockan visar passet som startats på telefonen: övning, set, reps och vikt. Man kan ändra reps och vikt och markera setet klart, och ångra.
2. Vilan räknas ner på klockan och avslutas med en vibration.
3. Passet sparas i Hälsa. Med PRO visas puls och aktiva kalorier under passet och en sammanfattning efteråt.
4. Kör man utan klocka får iPhone en notis när vilan är över, även när telefonen är låst.
5. Vilotimern på telefonen räknar mot en sluttid. I dag stannar den när appen ligger i bakgrunden.

## Det här ingår inte

- Att starta eller bygga pass på klockan, en klockapp utan telefon, matloggning och övningsbank.
- Komplikationer på urtavlan, Wear OS och vilonotis på Android.
- Puls i Aequiv eller i molnet. Den stannar i Hälsa.
- Steg, kalorier och vikt från Hälsa (den dolda Hälsa-synken). Det är ett eget arbete.

## Vad som vore ett misslyckande

- Ett set försvinner, räknas dubbelt eller hamnar på fel övning.
- Klockan slutar fungera för att telefonen är låst, utom räckhåll eller har stängt appen.
- Dubbla vibrationer när vilan är slut.

## Tillvägagångssätt

| Väg | För- och nackdelar |
| --- | --- |
| **A. Fjärrkontroll (vald av ägaren 2026-12-26)** | Telefonen äger passet, och klockan har en kopia och skickar ändringar. Minst att bygga. Passet måste startas på telefonen. |
| B. Fristående klockapp | Fungerar utan telefon, men kräver egen lagring, inloggning och synk på klockan. Kan byggas ovanpå A senare. |

## Så används det

Passet öppnas på telefonen som i dag. Finns en ihopparad klocka med Aequiv visas knappen **Starta på klockan**. Den öppnar klockappen och startar mätningen. Bara att öppna och titta på ett pass startar ingenting. Första gången frågar iPhone och klockan om tillgång till Hälsa.

```
┌────────────────────┐   ┌────────────────────┐
│ Bänkpress    ♥ 128 │   │ Vila         ♥ 141 │
│ Set 2 av 4         │   │                    │
│                    │   │       1:24         │
│  −    8 reps    +  │   │                    │
│  −    60 kg     +  │   │  −15s       +15s   │
│                    │   │ Sedan: 8 × 60 kg   │
│ [      Klar      ] │   │ [   Hoppa över   ] │
└────────────────────┘   └────────────────────┘
```

- Kronan ändrar det valda värdet, reps eller vikt. Vikten går i steg om 2,5 kg, som i telefonen.
- Ett svep åt sidan visar alla övningar. Där byter man övning och ångrar ett set.
- Övningar på tid visar sekunder i stället för reps. Kroppsviktsövningar utan vikt visar ingen viktrad.
- **Avsluta** frågar först: spara, släng mätningen eller fortsätt. "Släng" tar bara bort mätningen från Hälsa. Setten är kvar i Aequiv, och passet är inte avslutat där.
- Avslutas passet på klockan blir det klart i Aequiv med den verkliga tiden. Känsla och anteckning fylls i på telefonen efteråt.
- Avslutas passet på telefonen avslutar klockan också och sparar i Hälsa. Knappen "Alla pass" avslutar ingenting.
- Nekas Hälsa fungerar set, reps och vikt ändå. Pulsen visas inte, passet sparas inte i Hälsa, och vibrationen när vilan är slut är inte säker med handleden nere.

## Så fungerar det under ytan

iOS pausar webbvyn när telefonen är låst. Därför tar Swift-delen emot klockans ändringar och sparar dem på disk. Webbappen läser in dem när den vaknar.

```
Klocka: eget pass + kö ──► iPhone, Swift: kö på disk ──► webbappen: passet (sanningen)
        ▲                                                      │
        └───────────── ögonblicksbild + senaste nummer ◄───────┘
```

### Regler som skyddar setten

1. **Ändringarna är absoluta.** De säger "övning 2 (Bänkpress), set 3: 8 reps, 60 kg, klart", aldrig "växla".
2. **Löpnummer.** Varje ändring från klockan har ett stigande nummer. Passet sparar det senast tillämpade numret i samma skrivning som setet. Lägre eller samma nummer hoppas över, så att en sen dubblett inte kan bocka i ett set som bockats ur på telefonen.
3. **Ordningen hålls.** Varje ändring skickas med `transferUserInfo`, som Apple garanterar levereras i ordning. Är telefonen nåbar skickas dessutom hela listan med obekräftade ändringar direkt med `sendMessage`, så att telefonen uppdateras genast.
4. **Kön töms sist.** Swift tar bort en ändring först när webbappen har kontrollerat att passet verkligen är sparat. `update()` i `balans.ts` sväljer lagringsfel i dag, så skrivningen måste kontrolleras.
5. **Klockan klarar sig själv.** Den sparar hela passet och sin kö på disk. När en ögonblicksbild kommer från telefonen lägger klockan sina obekräftade ändringar ovanpå.
6. **Rätt övning.** Övningar saknar id. Ändringen bär därför pass-id, övningens plats och namn. Stämmer inte platsen söks namnet. Finns övningen inte längre läggs den till i passet, och ett borttaget set läggs tillbaka. Inget kastas tyst.
7. **Molnet får inte skriva över.** I dag vinner molnkopian alltid för ett pass med samma id (`cloudmerge.ts`). Då kan en gammal kopia radera klockans set när appen startar om. Pass får `updatedAt`, och den nyaste kopian vinner. Saknar båda kopiorna tiden vinner molnet, som i dag. Finns tiden bara på den ena vinner den.

### Delarna

| Del | Ansvar |
| --- | --- |
| `src/lib/watch.ts` | Ren funktion som lägger klockans ändringar på passen, och bygger ögonblicksbilden. Körs från appens rot, inte från `ActiveWorkout`, som kanske inte visas. |
| `src/lib/rest.ts`, `RestTimer` | Vila mot sluttid. |
| `src/lib/cloudmerge.ts`, `src/lib/balans.ts` | `updatedAt` och senaste nummer på passet. |
| `ios/App/App/` | Mottagare som startar i `AppDelegate`, även när iOS startar appen i bakgrunden, disk-kö och pluginet `WatchBridge`. Det ligger i appens eget mål, eftersom `cap sync` skriver om `CapApp-SPM`. |
| `ios/App/AequivWatch/` | Ny klockapp i SwiftUI, `com.aequiv.app.watchkitapp`, watchOS 10 eller senare. |

Pluginet får inte heta `Health`. Då skulle den dolda Hälsa-synken i `health.ts` dyka upp.

**Befintligt fel som måste rättas:** `SceneDelegate.swift` skapar `CAPBridgeViewController()` i stället för `AppViewController()`. Enligt koden laddas alltså aldrig `AppViewController`, och pluginet skulle inte heller göra det. När det rättas börjar även svep bakåt och "sidan studsar inte" gälla, så de måste provas.

### Vila och vibration

- Vilans sluttid sätts där setet markeras och skickas till den andra enheten.
- Under ett klockpass håller träningsmätningen klockappen igång med handleden nere, och klockan vibrerar.
- iPhone schemalägger sin notis bara om klockappen inte är nåbar när setet markeras på telefonen. Annars skulle båda vibrera. Notisen tas bort om vilan hoppas över, ändras eller passet avslutas.
- Tillåtelse för notiser efterfrågas första gången en vila startar på en iPhone utan aktiv klocka.

### Om något stängs av

- Kraschar klockappen återtar den mätningen (`recoverActiveWorkoutSession`) och läser passet från disk.
- Startas telefonen om väntar ändringarna på klockan tills telefonen har låsts upp en gång.

## Integritet och App Store

- HealthKit läggs till i båda apparna. Vi skriver passet till Hälsa, och med PRO läser vi puls och aktiva kalorier under passet.
- Texterna uppdateras i `src/routes/integritet.tsx`, `marketing/integritet.html` och `store/privacy-answers-sv.md`. De ska säga att puls från klockan aldrig lämnar klockan och Hälsa.
- App Store kräver egna skärmbilder för klockan.
- `STATUS.md`, `docs/release.md` och butikstexten uppdateras i samma PR.

## Så provas det

**Automatiskt:** dubblett, fel ordning, sen ändring efter ångrat set på telefonen, borttaget set, utbytt övning, full lagring, och kedjan "appen stängs, startar om, gammal molnkopia". Klockans kö får egna tester i Swift.

**På ägarens telefon och klocka, före lansering:**
1. Telefonen låst i fickan ett helt pass.
2. Telefonen i ett annat rum under några set, sedan tillbaka.
3. Aequiv bortsvept på telefonen mitt i passet.
4. Klockan omstartad mitt i passet.
5. Set markerade omväxlande på telefon och klocka.
6. Hälsa nekat.

Efter varje prov jämförs antalet set på klockan och telefonen.

## Beroenden och risker

- Datorn saknar klocksimulatorn, och bara cirka 7 GB är ledigt. Den behövs för skärmbilder och för att prova utseendet, och kan behövas för att bygga. Nedladdningen kräver ägarens ja och troligen mer ledigt utrymme.
- Leverans i bakgrunden kan bara bedömas på riktiga enheter.
- Klockan måste ha watchOS 10 eller senare och utvecklarläge på.

## Gratis och PRO

Ägaren har bestämt (2026-12-26) att grundfunktionerna är gratis och de avancerade betalda. Ägaren godkände gränsen nedan samma dag:

| Gratis | PRO |
| --- | --- |
| Set, reps och vikt, markera klart och ångra | Puls och aktiva kalorier på klockan under passet |
| Vila med vibration, och vilonotis på iPhone | Sammanfattning på klockan efter passet: snittpuls, maxpuls och kalorier |
| Avsluta passet och spara det i Hälsa | |

- Träningsmätningen körs även gratis. Den håller klockappen igång med handleden nere, och utan den fungerar varken vibrationen eller loggningen säkert.
- Ögonblicksbilden från telefonen säger om medlemmen har PRO (`isPro` i `src/lib/tiers.ts`). Klockan har ingen egen köpkontroll. Går PRO ut under ett pass gäller det från nästa pass.
- Tillgång till puls efterfrågas bara av PRO. Gratis frågar bara om att spara passet.
- Klockan visar ingen reklam för PRO. Det står i telefonen vid knappen "Starta på klockan", med befintlig `Paywall`.
- Risk: Apples regler tillåter inte att man tar betalt för funktioner som är inbyggda i telefonen eller klockan (riktlinje 3.2.2, kontrolleras före inskick). Därför är sparandet i Hälsa gratis, och PRO säljs som pulsvy och sammanfattning.

## Val gjorda utan att fråga

- Knappen "Starta på klockan" i stället för automatisk start, eftersom "Starta" och "Visa" öppnar samma vy i dag.
- Den verkliga tiden ersätter den planerade när passet avslutas på klockan.
- Swift-koden för notisen ligger i det egna pluginet, så inget nytt npm-paket behövs.
