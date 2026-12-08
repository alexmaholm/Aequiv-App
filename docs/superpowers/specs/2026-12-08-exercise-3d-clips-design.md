# Övningsfiguren i 3D: färdiga videoklipp

## Varför

Ägaren tycker att 2D-figuren ser platt och tråkig ut i en app som ska konkurrera med de stora apparna. Målet är samma nivå som MoveKit: en realistisk 3D-figur i en loop som visar rörelsen och de muskler som arbetar. Ett test med knäböj, där en figur från MPFB animerades i Blender, godkändes som riktning. Ägaren påpekade senare att fingrarna såg brutna ut och att axlarna gick in i kroppen. Ägaren sa: "jag gillar verkligen riktningen". Kravet är att inga missar syns. Fingrarna som inte höll om stången i första versionen är exemplet på vad som inte får hända.

Ägarens beslut:
- **Alla övningar ska ha 3D-klipp när appen lanseras.** iOS 1.0 skickas inte in förrän det är klart.
- **Färdiga videoklipp** (alternativ A) i stället för 3D som telefonen ritar själv (B).
- **Arbetet ska göras snabbare** på tre sätt: snabbare rendering, de vanligaste övningarna först och automatiska kontroller.
- **Figuren** är en muskulös man med slätt huvud utan ansiktsdrag, som en skulptur. Det finns en figur, inte val mellan man och kvinna.
- **Bakgrunden** är en egen ljusgrå ruta med mjuk skugga under figuren. Samma klipp används i ljust och mörkt läge.
- **Kameran** har en vinkel per övning, den där rörelsen syns tydligast.

Den tidigare specen `2026-12-03-figure-look-design.md` valde 2D och avvisade 3D. Den ersätts av den här.

## Mål

1. Alla 353 inbyggda övningar visar en 3D-loop i teknikvyn (`TechniqueCoach`).
2. Inga synliga fel i något klipp:
   - Inget går igenom något annat, till exempel händer genom stången, armar genom bålen eller kroppen genom bänken.
   - Fötterna glider inte.
   - Greppet sitter rätt.
   - Loopen hoppar inte när den börjar om.
3. Rätt muskler lyser upp i korall under ansträngningen, som i knäböjen.
4. Klippen följer med i appen och fungerar utan internet.

## Utanför målet

- Att vrida figuren med fingret, och 3D som ritas i telefonen.
- Egna övningar som användaren skapar. De behåller 2D-figuren, eftersom det inte går att förrendera något som inte finns.
- Kroppskartan och återhämtningsvyn. Där kan samma figur ge stillbilder senare, men det är ett eget projekt.
- Kvinnlig figur eller val av figur.

## Det som gör att det misslyckas även om det fungerar

- Ett enda klipp med ett synligt fel. Det gäller även ovanliga övningar.
- Figuren ser ut som en riktig person med ansikte, så att det blir obehagligt ("uncanny"), i stället för en ren träningsfigur.
- Klippen hackar, laddar långsamt eller gör appen märkbart tung. Gränsen är cirka 60 MB extra.
- Klipp och övning stämmer inte överens, till exempel att klippet visar hantel när övningen görs med stång.

## Begränsningar

- Appen är Capacitor med en WKWebView på iOS och en WebView på Android. Klippen spelas med `<video autoplay loop muted playsinline>` i H.264 MP4, som spelas överallt.
- Allt görs på ägarens M1 Mac med Blender 5.3 och MPFB 2. Disken har varit full en gång, så renderingar städas efter sig.
- Inget kopieras från MoveKit eller andra bibliotek. Figuren, rörelserna och utrustningen är egna.
- Appens text är på svenska.

## Underlag: hur många klipp

Uppmätt från appens data via `patternFor`, `variantFor` och `setupFor`:

| | Antal |
|---|---|
| Övningar | 353 |
| Rörelsemönster | 93 |
| Mönster + variant | 198 |
| Mönster + variant + utrustning (= unika klipp) | cirka 262 |

Utrustning per övning:

| Utrustning | Antal övningar |
|---|---|
| Ingen | 154 |
| Hantel | 62 |
| Skivstång | 45 |
| Kabel | 38 |
| Gummiband | 20 |
| Maskin | 19 |
| Kettlebell | 13 |
| Övrigt | 5 |

Flera övningar delar klipp när rörelsen och utrustningen är samma.

## Alternativ

- **A. Färdiga videoklipp från Blender. Valt.** Kvaliteten är densamma som i testet. Klippen fungerar utan internet och är lätta för telefonen att spela. Nackdelarna är att appen blir cirka 30–40 MB större, att kameravinkeln är fast och att varje ändring kräver ny rendering.
- **B. 3D i telefonen (glTF och three.js).** Appen blir mindre och figuren går att vrida. Ljuset och skuggorna blir sämre, batteriet går åt snabbare och det blir mycket ny kod i appen. Det går emot själva skälet till projektet.
- **C. Bildsekvenser eller sprites.** Valdes bort: de är större och sämre än video.

## Hur det byggs

### Verktygskedjan (i repot, `tools/figure3d/`)

Skripten från testet flyttas från scratchpad in i repot och blir permanenta. Varje del görs en gång och används av alla klipp:

- **Studio:** ljus, kamera, golv med skugga och renderinställningar.
- **Figur:** MPFB med riggen `game_engine`, muskulös kropp och huvud utan ansiktsdrag.
- **Grepp:** handen vrids mot det den håller i, och varje fingerled böjs tills den nuddar. Det fungerar för stång, hantel, handtag och chinsstång.
- **Muskelmasker:** de 15–20 muskelgrupper som appens `PRIMARY` och `Muscle` behöver.
- **Utrustning:** skivstång, hantel, kettlebell, bänk (plan, lutande och nedåtlutande), chinsstång, gummiband, kabeltorn och maskinerna.
- **Rörelsebeskrivning per mönster:** poser, tempo, vad som ska hållas fast (fötter, händer, stång) och vilka muskler som arbetar.

### Kontroller som körs automatiskt på varje klipp

- Inget går igenom något annat: kroppen mot utrustningen, kroppen mot sig själv och kroppen mot golvet.
- Fötterna och händerna står still där de ska.
- Loopen sluter sig: första och sista bildrutan har samma pose.
- Antalet bildrutor stämmer och filen är inte större än gränsen.

Ett klipp som inte klarar kontrollerna levereras inte. Efter kontrollerna tittar jag själv på närbilder av händer och fötter.

### Snabbare rendering

Eevee (Blenders snabbare motor) ska ge några minuter per klipp i stället för cirka 30 minuter med Cycles. Knäböjen renderas med båda och jämförs först. Om skillnaden syns i appens storlek används Cycles bara där den behövs.

### Ordning

1. Verktygskedjan, kontrollerna och Eevee-testet, på knäböjen.
2. De vanligaste familjerna efter antal övningar:
   1. axelpress
   2. curl
   3. höftfällning och marklyft
   4. knäböj
   5. utfall
   6. kondition
   7. drag uppifrån
   8. bänkpress
   9. armhävningar
   10. rodd

   Varje klipp granskas två gånger: först av mig (automatiska kontroller och närbilder), sedan av ägaren. Ägaren får klippen samlade per familj.
3. Resten av mönstren, med maskinerna sist.
4. Kopplingen i appen, och ett test som kräver att alla 353 övningar har ett klipp.

### I appen

- `TechniqueCoach` visar redan `VIDEOS[ex.id]` om det finns en video och annars 2D-figuren. Kopplingen är alltså att fylla `VIDEOS` i `src/lib/technique.ts` med övnings-id → klippfil.
- Klippen läggs i `public/` så att de följer med in i `native-dist` och hamnar i appen.
- 2D-figuren (`ExerciseDemo`) behålls för egna övningar.

## Mina beslut, som ägaren kan ändra

- **Bildstorlek:** 720×720 i 30 bilder per sekund, cirka 120 KB per klipp. Klippet visas högst 256 punkter brett.
- **Klippen ligger i git.** Det är cirka 30–40 MB små filer, och de behövs för att bygga appen.

- **Ensidiga och alternerande övningar** (cirka 26 stycken): ensidiga visar höger sida. Alternerande visar båda sidorna efter varandra i samma loop. Klippnyckeln innehåller varianten, så de får egna klipp.
- **Koppling mellan övning och klipp:** den räknas fram automatiskt med `patternFor`, `variantFor` och `setupFor`. Om två övningar delar nyckel men ser olika ut, till exempel för att grepp eller lutning skiljer sig, delas nyckeln och de får ett klipp var. Ägaren ser klippen per familj och kan säga till.
- **Muskler som lyser:** samma muskler som 2D-figuren lyser upp i dag (scenens `work`), i full styrka under den tunga delen av repetitionen. Ingen svagare färg för sekundära muskler.
- **Golvövningar:** figuren ligger direkt på golvet, utan matta. Kontrollen ser till att kroppen vilar på golvet utan att sjunka in.
- **Kondition:** cykel, roddmaskin, battle ropes, släde, hopp, burpees och liknande ingår. Utrustningen modelleras som allt annat. Det finns inga stretchövningar i listan.
- **Granskning:** ägaren har bestämt att både jag och ägaren granskar varje klipp innan det godkänns. Ett klipp som underkänns görs om. Om felet sitter i en gemensam del, som grepp eller axlar, rättas den delen och alla klipp som använder den renderas om.
- **Storleken:** 60 MB är en mjuk gräns. Ett klipp får vara större om rörelsen kräver det.

## Lärdomar från knäböjen (gäller alla klipp)

- **Fingrar:** varje finger söker gemensamt fram vinklarna i sina tre leder, så att lederna böjer sig tillsammans som i ett riktigt grepp. Om en led i taget böjs tills den nuddar ser fingrarna brutna ut. Tummen går runt stången och möter pekfingret.
- **Axlar:** nyckelbenet tar en del av armens rörelse, bakåt och uppåt. Annars hamnar hela vridningen i överarmen och axelmuskeln sjunker in i kroppen. Huden följer med utan att tappa volym (dual quaternion).
- **Kontakt:** utrustning som vilar mot kroppen, som stången på ryggen, placeras med en beräkning så att den ligger precis på huden. En automatisk kontroll mäter avståndet i varje bildruta.
- **Närbilder:** varje klipp kontrolleras med närbilder av händer, axlar och fötter från flera vinklar, inte bara från huvudkameran.

## Lämnas till den som bygger

- Hur rörelsebeskrivningarna formas, och hur mycket som kan delas mellan mönster.
- Exakta gränser för kontrollerna, till exempel hur många millimeter som räknas som "igenom".
- Hur maskinerna modelleras, så länge de ser ut som riktiga gymmaskiner utan att kopiera ett märke.
- Hur filerna namnges.
