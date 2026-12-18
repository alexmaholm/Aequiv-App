# Felfria övningsfigurer

## Varför

Ägaren tycker att övningsdemona inte håller måttet: i vissa övningar sitter ansiktet helt fel, i
andra buggar ett ben, och i en del kabelövningar går armen helt fel. Målet är "en perfekt väg
framåt": inga synliga fel i någon av de 353 övningarna, och inget sätt för samma slags fel att
komma tillbaka. Figuren i sig (2D-lerfiguren från 2026-12-02) är godkänd och ska behållas.

## Vad granskningen 2026-12-03 hittade

En mätning av alla 353 övningar i 21 lägen per repetition, plus en bildgranskning av de flaggade
och av alla 38 kabelövningar:

1. **Kroppen vänd åt fel håll (8 övningar).** Superman (3 varianter), Kroksrodd med hantlar och
   Reverse hyper visas på rygg fast texten säger "på magen" eller "bröstet mot bänken". Ringrodd
   (2 varianter) och Simning visas tvärtom. Orsak: `facingOf` gissar riktningen ur hur knä och
   armbåge böjer sig. Riktningen styr både ansiktet och kroppens fram- och baksida, så en fel
   gissning vänder hela kroppen.
2. **Det bortre benet viker sig bakåt (14 övningar).** Knäböj i alla varianter, goblet, front,
   box och zercher squat, Skidmaskin och Slam ball. Det bortre benet hoppar upp till 59° mellan
   två närliggande lägen. Trolig orsak: `full()` gör det bortre benet genom att flytta det främre
   3 enheter åt sidan, vilket ger andra benlängder och knävinklar än det främre benet.
3. **Armen går fel i kabel- och fly-övningar.** Latsdrag (5 varianter): armbågen viker sig nästan
   90° åt fel håll och stången hamnar framför ansiktet. Omvända flyes (band, kabel) och Rear delt
   cuff flyes: händerna åker upp vid ansiktet halvvägs. Kabelpress och Pallof press visas
   framifrån, så pressen framåt syns inte. Vedhuggare nerifrån visar samma rörelse som
   uppifrån. Dragkedja i kabel: kabeln kommer från sidan i höfthöjd i stället för nerifrån.
4. **Golvet.** Knä, hand eller fot går genom golvet i 30 övningar, oftast lite (utfall), tydligt i
   Turkish get-up, Hack squat, Vänd benpress, Mountain climbers, Sissy squat och Spanish squat.
5. **Enstaka.** Kabelcrunch: huvud och armar smälter ihop, nacken böjd 102°. Simning: armen går
   genom kroppen. Inchworm: foten glider 7 enheter. Dragon flag: nacken böjd 58°.

## Mål

- Alla 353 övningar är fria från de fem felklasserna ovan.
- Felen rättas vid källan (mönstret eller hjälpfunktionen), inte övning för övning, så att alla
  övningar som delar mönstret blir rätt.
- Varje mätbar felklass blir ett permanent test som går över alla övningar. En ny övning eller en
  ändrad pose som återinför felet får testerna att fallera.
- Ägaren godkänner varje övning i en översikt innan ändringen skeppas.

## Icke-mål

- Ny figur, nytt utseende, 3D, video eller köpta animationer.
- Nya övningar eller ändrade övningsdata (namn, muskler, utrustning).
- Annan rytm eller mjukare rörelser i allmänhet. Ägaren har pekat på fel, inte på rörelsekänslan.
- Att dela upp `ExerciseDemo.tsx` (punkt 13 i REVIEW.md). Det är en egen ändring.

## Anti-mål

- En rättning som lagar en övning och förstör en annan. Därför går testerna över alla övningar.
- Tester som går igenom medan bilden fortfarande ser fel ut. Därför en bildgranskning av allt.
- Testtoleranser som tänjs för att få grönt. En övning som inte klarar en kontroll rättas, eller
  får ett namngivet undantag med skäl i testet.
- Tyngre app eller nya beroenden.

## Angreppssätt

1. **Laga orsakerna och lås fast kvaliteten med tester och bildgranskning (valt av ägaren).**
   Behåller den godkända figuren, angriper exakt de fel ägaren ser, och hindrar att de kommer
   tillbaka.
2. Gör om rörelserna från filmer eller rörelsedata. Större projekt, lagar inte felklass 1 och 3 av
   sig själv, och ägaren har inte klagat på rörelsekänslan.
3. Köpta animationer eller video. 3D är redan prövat och förkastat. Tyngre app, licenser och
   ingen täckning för alla 353 övningar.

## Design

### Kroppens läge anges, gissas inte

- Ett nytt valfritt fält på `Scene`: `chest?: "up" | "down"`, åt vilket håll bröstet vetter när
  bålen är vågrät. Det anges för varje mönster och variant där bålen är mer vågrät än lodrät i
  något läge: liggande på rygg ("up"), på mage, i planka och på alla fyra ("down"), och
  framåtböjda övningar som marklyft och rodd ("down").
- Figurens riktning räknas då ur `chest` och bålens riktning i det läge där bålen är vågrät, och
  gäller hela repetitionen (även övningar som går från liggande till stående, som Turkish get-up).
  `facingOf` används bara för scener utan vågrät bål, där den redan stämmer (kontrollerat: 41 av
  41 gissade stående riktningar rätt).
- Sidoliggande övningar (Clamshells, Sidoliggande benlyft) har bröstet mot betraktaren. Byggaren
  väljer en vy som läses som sidoliggande och anger det i scenen.
- Test: varje scen med vågrät bål måste ha `chest`, och den ritade ansiktsriktningen måste stämma
  med den. Texter som "på magen" och "bröstet mot bänken" kräver `chest: "down"`.

### Det bortre benet och armen

- Byggaren tar reda på varför det bortre benet viker sig i knäböjen och rättar det i `full()`
  eller i posernas data, så att alla mönster som använder hjälpfunktionen blir rätt.
- Test: i sidovy böjer inget knä bakåt mer än 15°, och ingen armbåge bakåt mer än 25°, i något av
  21 lägen. Gäller båda benen och båda armarna.

### Arm- och kabelbanor

- Latsdrag: slutläget får armbågen nedåt-bakåt och stången vid övre bröstet.
- Omvända flyes och Rear delt cuff flyes: mellanläget tas bort eller görs om, så att händerna går
  ut åt sidorna i en båge utan att passera ansiktet.
- Kabelpress och Pallof press: visas i sidovy så att pressen framåt syns, med kabeln från
  stativet (byggarens val av exakt teckning).
- Vedhuggare nerifrån: en egen variant med lågt fäste som går nerifrån och upp.
- Dragkedja i kabel: kabeln fäst lågt, vid golvet.
- Test: ingen led roterar mer än 40° mellan två lägen som ligger 1/20 repetition isär.
- Riktade tester för det som den allmänna kontrollen inte ser:
  - omvända flyes och rear delt-flyes: händerna går aldrig över axelhöjd under repetitionen;
  - övningar med "nerifrån" i namnet: händerna börjar under höften och slutar över axlarna;
  - dragkedja i kabel: kabelns fäste sitter vid golvet;
  - kabelpress och Pallof press: visas i sidovy.

### Golv och enstaka fall

- Inget knä, ingen hand och ingen fot hamnar mer än 1 enhet under golvet (y = 91). Scener med
  egen golvnivå (maskiner som hack squat och benpress) prövas mot sin egen nivå.
- En fot eller hand som står i golvet i både start- och slutläge rör sig högst 1 enhet under
  repetitionen.
- Nacken (huvud mot bålens riktning) böjs högst 45°, utom där ett namngivet undantag motiveras.
- Kabelcrunch, Simning, Inchworm och Dragon flag görs om så att de klarar kontrollerna och ser
  rätt ut i bild.

### Bildgranskning

- En översikt visar alla 353 övningar i fem lägen (0, 0,25, 0,5, 0,75 och 1) i mörkt tema.
  Byggaren går igenom varje bild och rättar det som ser fel ut men inte fångas av testerna.
- Översikten byggs på den lokala granskningssidan `src/routes/dev-ovningar.tsx`. Den finns bara
  lokalt, är märkt "Not for commit" och hör till en annan session. Den committas inte. Finns den
  inte kvar återskapar byggaren en lokal kopia, som inte heller committas.
- Ägaren får samma översikt öppnad på sin dator för att godkänna, och en byggd app på telefonen.

### Leverans

- En gren, `feat/figure-quality`, med en commit per felklass i ordningen ovan, och en PR när allt
  är klart och godkänt.
- Efter godkännande: ny TestFlight-version.

## Klart när

- Alla nya tester och alla befintliga tester går igenom, och lint och typkontroll är rena.
- Mätningen visar noll fel i alla fem felklasser, utöver namngivna undantag med skäl.
- Byggaren har granskat alla 353 övningar i fem lägen.
- Ägaren har godkänt översikten och provat appen på telefonen.

## Kvar till byggaren

- Den exakta orsaken till benfelet och hur `full()` eller posedatan ska ändras.
- Exakta poser för latsdrag, flyes, vedhuggare nerifrån, kabelcrunch, simning och inchworm.
- Hur kabeln tecknas i sidovy för kabelpress och Pallof press.
- Vilka scener som har egen golvnivå.
- Vyn för sidoliggande övningar.

## Beslut som byggaren tog (kan ändras av ägaren)

- Toleranserna: knä 15°, armbåge 25°, led 40° per 1/20 repetition, golv 1 enhet, nacke 45°.
- Riktningen anges som bröstets riktning (`chest`), inte som liggande, så att framåtböjda
  övningar omfattas.
- Kabelpress och Pallof press byter till sidovy.
- Granskningssidan committas inte. Ägaren granskar den lokalt.
- En PR för hela arbetet, inte en per felklass.
