# Felfria övningsfigurer – implementeringsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Alla 353 övningsdemos fria från de fem felklasserna i specen, med tester över alla övningar som hindrar att felen kommer tillbaka, godkända av ägaren och skeppade i TestFlight.

**Architecture:** Poserna i `src/components/ExerciseDemo.tsx` (mönster i `SCENES`, varianter i `VARIANTS`, upplösta i `sceneFor`) styr allt. Ren geometri (vy, riktning, bortre lem) ligger i `src/lib/figurePose.ts`, rörelsen i `src/lib/poseMotion.ts`. Testerna samplar varje övning i 21 lägen med en delad hjälpfil `src/test/figureChecks.ts`.

**Tech Stack:** React 19, SVG, TypeScript, Vitest.

**Spec:** `docs/superpowers/specs/2026-12-03-figure-quality-design.md`

## Global Constraints

- Inga nya beroenden. Figuren förblir SVG. Utseende, färger och rytm (2,4 s per repetition) ändras inte.
- Toleranser, exakt: knä bakåt högst 15°, armbåge bakåt högst 25°, en led vrider sig högst 40° mellan två lägen 1/20 repetition isär, ingen led mer än 1 enhet under golvet (y = 91), en fot eller hand i golvet glider högst 1 enhet, nacken böjs högst 45°.
- En övning som inte klarar en kontroll rättas. Undantag bara som namngiven post med skäl i testfilen. Toleranser tänjs aldrig.
- Ny text i appen skrivs på svenska.
- Före varje commit: `npm run test`, `npm run lint` och `npx tsc --noEmit -p .` utan fel.
- Committa aldrig `src/routes/dev-ovningar.tsx` eller `src/routeTree.gen.ts`. De hör till en annan session. Lägg till filer med namn, aldrig `git add -A`.
- Commit-meddelanden slutar med `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Appbyggen görs från en ren kopia (git worktree) av commiten, med `node_modules` länkad och `.env`/`.env.local` kopierade, och ska innehålla PR #49 (inloggning och meddelanden).

## Review Focus

1. En variant med egna liggande poser ärver fel `chest` från sitt mönster. Den ska ange `chest` själv (test i Task 1).
2. Texten säger "på magen" eller "på rygg" men `chest` säger annat (test i Task 1).
3. Ett mönsters `cableAt` skriver över "nerifrån"/"uppifrån" i övningens namn, som i Vedhuggare nerifrån (test i Task 4).
4. Ändringen i `full()` flyttar bortre lemmar i övningar som såg rätt ut (enhetstest av `farJoint` i Task 2; befintligt längdtest; bildgranskning i Task 6).
5. Enarms- och enbensövningar, där den passiva lemmen låses mot kroppen och kan böjas bakåt när kroppen lutar (täcks av knä- och armbågstesterna över alla övningar i Task 2 och 3).

---

### Task 1: Bröstets riktning anges i stället för att gissas

**Files:**

- Modify: `src/lib/figurePose.ts`
- Modify: `src/components/ExerciseDemo.tsx` (`interface Scene` rad 135, `SCENES`, `VARIANTS`, `HumanBody`-anropet rad 4479)
- Test: `src/test/figure-pose.test.ts`, `src/test/figure-orientation.test.ts` (ny)

**Interfaces:**

- Produces: `export type Chest = "up" | "down"`; `export function torsoHorizontal(p: Pose): boolean` (sant när `|sh.x − hip.x| > 1,3 · |sh.y − hip.y|`); `export function faceOf(a: Pose, b: Pose, chest?: Chest, mid?: Pose): 1 | -1`; fältet `chest?: Chest` på `Scene`.

- [ ] **Step 1: Skriv enhetstester för `faceOf` i `figure-pose.test.ts`**

```ts
it("på rygg med huvudet åt vänster vänds bröstet uppåt", () => {
  const p = {
    head: [20, 70],
    sh: [30, 70],
    hip: [55, 70],
    kn: [70, 60],
    ft: [80, 91],
    el: [30, 60],
    ha: [30, 50],
  };
  expect(faceOf(p, p, "up")).toBe(1);
  expect(faceOf(p, p, "down")).toBe(-1);
});
it("utan chest används facingOf", () => {
  expect(faceOf(squatA, squatB)).toBe(facingOf(squatA, squatB));
});
```

Regel: ta första av `a`, `mid`, `b` där `torsoHorizontal` är sant; `u = enhetsvektor(sh − hip)`; `"up"` ger `face = −sign(u.x)`, `"down"` ger `face = sign(u.x)`. Utan `chest`, eller utan vågrät bål: `facingOf(a, b)`.

- [ ] **Step 2: Kör `npx vitest run src/test/figure-pose.test.ts`.** Förväntat: FAIL, `faceOf` finns inte.

- [ ] **Step 3: Implementera `Chest`, `torsoHorizontal` och `faceOf` i `figurePose.ts`, lägg `chest?: Chest` på `Scene` och byt `face={facingOf(sc.a, sc.b)}` mot `face={faceOf(sc.a, sc.b, sc.chest, sc.mid)}`.**

- [ ] **Step 4: Kör testet.** Förväntat: PASS.

- [ ] **Step 5: Skriv `figure-orientation.test.ts` med fyra tester**

```ts
it("varje sidovy med vågrät bål anger chest", () => {
  // för varje övning: sc = sceneFor(ex).sc; vy = sc.view ?? viewOf(sc.a, sc.b)
  // om vy === "side" och torsoHorizontal(a|mid|b) → sc.chest måste vara satt
  expect(missing).toEqual([]);
});
it("de åtta vända övningarna ligger åt rätt håll", () => {
  const want = {
    Superman: "down",
    "Superman med armlyft": "down",
    "Ryggresning på golvet": "down",
    "Kroksrodd med hantlar": "down",
    "Reverse hyper": "down",
    Ringrodd: "up",
    "Ringrodd med fötterna upp": "up",
    Simning: "down",
  };
  // för varje: bröstets normal n = [−face·u.y, face·u.x] i den vågräta posen; "up" ⇔ n.y < 0
  expect(wrong).toEqual([]);
});
it("texten och chest säger samma sak", () => {
  // /på magen|bröstet mot bänken/i i namn eller labels ⇒ chest "down"; /på rygg/i ⇒ chest "up"
  expect(wrong).toEqual([]);
});
it("en variant med egna liggande poser anger chest själv", () => {
  // för varje [re, , v] i VARIANTS med v.a eller v.b där torsoHorizontal är sant: v.chest satt
  expect(missing).toEqual([]);
});
```

- [ ] **Step 6: Kör `npx vitest run src/test/figure-orientation.test.ts`.** Förväntat: FAIL, listan över scener utan `chest` och de åtta vända övningarna.

- [ ] **Step 7: Sätt `chest` i `SCENES` och `VARIANTS`.** Utgångsläge från granskningen: `"up"` för ballcurl, bench, bridge, core, crab, deadbug, floorfly, floorpress, fly, getup, hollow, invrow, legraise, pullover, skullcrusher, sidelie (sidelie behåller dagens utseende och tas upp i Task 6). `"down"` för birddog, climber, hinge, kickback, legcurl, plank, pushup, quadkick, renegade, revhyper, row, sealrow, sled, spidercurl, superman, samt varianterna Simning, Kroksrodd med hantlar, Devil press, Man makers, Hantelsnatch och Rensa och pressa. Scener som testet listar utöver dessa avgörs av övningens text.

- [ ] **Step 8: Kör hela sviten, lint och typkontroll.** Förväntat: allt grönt.

- [ ] **Step 9: Commit** `Exercise figure: chest up or down is stated, not guessed` med `src/lib/figurePose.ts`, `src/components/ExerciseDemo.tsx` och de två testfilerna.

---

### Task 2: Det bortre benet böjer som det främre

**Files:**

- Modify: `src/lib/poseMotion.ts`, `src/lib/figurePose.ts`, `src/components/ExerciseDemo.tsx` (`full()` rad 112, beräkningen av `a` rad 3997–4003)
- Create: `src/test/figureChecks.ts` (hjälpfil, inget test)
- Test: `src/test/figure-pose.test.ts`, `src/test/figure-quality.test.ts` (ny)

**Interfaces:**

- Consumes: `faceOf`, `torsoHorizontal` från Task 1.
- Produces:
  - `export type SceneMotion<K extends string> = { a: Record<K, Point>; b: Record<K, Point>; mid?: Record<K, Point>; turn?: Partial<Record<K, 1 | -1>>; depth?: K[] }` och `export function poseAt<K extends string>(sc: SceneMotion<K>, t: number): Record<K, Point>` i `poseMotion.ts` (samma uppdelning i två halvor kring `mid` som komponenten har idag; komponenten använder den).
  - `export function farJoint(root: P, joint: P, end: P, shift = 3): P` i `figurePose.ts` (`P` är modulens egen punkttyp, samma form som `Point`).
  - I `figureChecks.ts`: `export const T: number[]` (21 värden, 0 till 1 i steg om 0,05); `export function framesOf(ex: ExercisePreset): { name: string; pat: string; sc: ReturnType<typeof sceneFor>["sc"]; view: "side" | "front"; face: 1 | -1; frames: Record<string, Point>[] }`; `export function bendSin(root: Point, joint: Point, end: Point): number` (kryssprodukten av `joint − root` och `end − joint` delad med båda längderna); `export const deg: (rad: number) => number`.

Orsaken är bekräftad. `full()` flyttar både knä och fot 3 enheter åt vänster medan höften står kvar. I knäböjens startläge (höft [50,55], knä [48,73], fot [47,91]) hamnar det bortre knät därför 0,5 enhet bakom linjen höft–fot, alltså bakåtböjt. Rörelsen behåller den bakåtböjningen fram till mellanläget, där knät slår om (t = 0,45: knät vid x 35,4; t = 0,5: vid x 52,4).

- [ ] **Step 1: Enhetstest för `farJoint` i `figure-pose.test.ts`** (`Point` från `@/lib/poseMotion`, `bendSin` från `./figureChecks`)

```ts
it("det bortre knät böjer åt samma håll som det främre", () => {
  const hip: Point = [50, 55],
    kn: Point = [51, 73],
    ft: Point = [50, 91];
  const kn2 = farJoint(hip, kn, ft);
  const ft2: Point = [ft[0] - 3, ft[1]];
  expect(Math.sign(bendSin(hip, kn2, ft2))).toBe(Math.sign(bendSin(hip, kn, ft)));
  expect(kn2[1]).toBe(73);
});
```

Regel: `s` = projektionen av `joint − root` på `end − root`, delad med `|end − root|²`, begränsad till [0, 1]; resultat `[joint.x − shift·s, joint.y]`. Då behåller den bortre leden sitt avstånd till linjen när änden flyttas `shift` åt vänster.

- [ ] **Step 2: Skriv knätestet i `figure-quality.test.ts`**

```ts
it("inget knä böjer bakåt mer än 15°, i någon övning", () => {
  // för varje övning med view "side", varje bild i frames, för (hip,kn,ft) och (hip,kn2,ft2):
  // bendSin(...) · face ≥ −Math.sin(15°)
  expect(bad).toEqual([]);
});
```

- [ ] **Step 3: Kör `npx vitest run src/test/figure-pose.test.ts src/test/figure-quality.test.ts`.** Förväntat: FAIL. `farJoint` finns inte, och knätestet listar knäböjsfamiljen, Skidmaskin och Slam ball.

- [ ] **Step 4: Implementera `poseAt`, `farJoint` och `figureChecks.ts`. Låt `full()` använda `farJoint` för `kn2` (rot `hip`, ände `ft`) och `el2` (rot `sh`, ände `ha`), med `ft2`/`ha2` flyttade 3 åt vänster som i dag. Låt komponenten använda `poseAt`.**

- [ ] **Step 5: Kör testerna.** Förväntat: PASS. Knän som fortfarande listas rättas i sina poser.

- [ ] **Step 6: Kör hela sviten, lint och typkontroll.** Förväntat: grönt, även det befintliga längdtestet i `exercise-motion.test.ts`.

- [ ] **Step 7: Commit** `Exercise figure: the far leg bends the way the near leg does`.

---

### Task 3: Armbågar och leder som hoppar

**Files:**

- Modify: `src/components/ExerciseDemo.tsx` (`vpull` rad 335 och de poser testerna listar)
- Test: `src/test/figure-quality.test.ts`

**Interfaces:**

- Consumes: `framesOf`, `bendSin`, `deg`, `T` från Task 2.

- [ ] **Step 1: Lägg till två tester**

```ts
it("ingen armbåge böjer bakåt mer än 25°, i någon övning", () => {
  // view "side"; (sh,el,ha) och (sh,el2,ha2); hoppa över en arm vars el eller ha står i sc.depth
  // (armen rör sig mot eller från betraktaren och kan inte mätas i bild)
  // −bendSin(...) · face ≥ −Math.sin(25°)
  expect(bad).toEqual([]);
});
it("ingen led vrider sig mer än 40° mellan två lägen 1/20 repetition isär", () => {
  // alla vyer; segmenten hip-kn, kn-ft, hip-kn2, kn2-ft2, sh-el, el-ha, sh-el2, el2-ha2, hip-sh, sh-head
  expect(bad).toEqual([]);
});
```

- [ ] **Step 2: Kör testet.** Förväntat: FAIL. Bland annat listas latsdragen (5 varianter plus band), Dips, Hyperextension, Clean-varianterna och Omvänd flyes med band.

- [ ] **Step 3: Rätta poserna.** Latsdrag: i slutläget pekar armbågen nedåt-bakåt och stången ligger vid övre bröstet. Gå igenom varje listad övning på granskningssidan (`/dev-ovningar?names=…`). Är bilden fel rättas posen. Är bilden rätt men armen rör sig i djupled läggs lederna i scenens `depth`.

- [ ] **Step 4: Kör testerna.** Förväntat: PASS.

- [ ] **Step 5: Kör hela sviten, lint och typkontroll, och commit** `Exercise figure: elbows bend forward and no joint jumps`.

---

### Task 4: Kabelbanor och vyer

**Files:**

- Modify: `src/components/ExerciseDemo.tsx` (`crossover` rad 701, `cablepress` 805, `pallof` 813, `chop` 821, `revfly` 937, `reardelt` 947, `uprightrow` 1522, `VARIANTS`, kabelns fäste rad 4159–4163)
- Test: `src/test/exercise-scenes.test.ts`

**Interfaces:**

- Consumes: `poseAt`, `T` från Task 2.
- Produces: `export function cableAnchor(sc: Pick<Scene, "cableAt">, su: Pick<Setup, "cable">): P | null` i `ExerciseDemo.tsx` (`null` utan kabel, annars `sc.cableAt ?? [88, y0]` med `y0` 8, 86 eller 45 som i dag). Komponenten använder den. I testerna: `sc = sceneFor(ex).sc`, `su = setupFor(ex)`.

- [ ] **Step 1: Lägg till tester i `exercise-scenes.test.ts`**

```ts
it("omvända flyes och rear delt-flyes: händerna går aldrig över axelhöjd", () => {
  // mönster revfly och reardelt; alla T; ha.y ≥ sh.y − 2 och ha2.y ≥ sh.y − 2
});
it("nerifrån börjar under höften och slutar i axelhöjd eller högre", () => {
  // kabelövningar med /nerifrån/ i namnet: läge 0 ha.y > hip.y; läge 1 ha.y ≤ sh.y + 3
});
it("kabelns fäste stämmer med nerifrån och uppifrån i namnet", () => {
  // /nerifrån/ ⇒ cableAnchor(...)[1] ≥ 80; /uppifrån/ ⇒ ≤ 20
});
it("dragkedja i kabel drar från golvet", () => {
  expect(cableAnchor(sc, su)![1]).toBeGreaterThanOrEqual(85);
});
it("kabelpress och Pallof press visas från sidan", () => {
  expect(sceneFor(ex).sc.view ?? viewOf(sc.a, sc.b)).toBe("side");
});
```

Avvikelse från specens ordalydelse, motiverad: "nerifrån" slutar i axelhöjd eller högre (inte över axlarna), så att Kryssdrag nerifrån, som slutar vid bröstet, mäts rätt.

- [ ] **Step 2: Kör testet.** Förväntat: FAIL för alla fem.

- [ ] **Step 3: Implementera `cableAnchor` och rätta scenerna.**
  - `revfly`/`reardelt`: ta bort eller gör om `mid` så att händerna går ut i en båge.
  - Ny variant för vedhuggare nerifrån: eget lågt `cableAt`, händerna från motsatt höft upp över motsatt axel.
  - Kryssdrag nerifrån: händerna från sidorna nere vid höften upp och ihop i brösthöjd.
  - `uprightrow` i kabel: fäste vid golvet.
  - `cablepress` och `pallof` med sidoposer (`S()`): pressen framåt syns, kabeln tecknas från stativet bakom figuren.

- [ ] **Step 4: Kör testerna.** Förväntat: PASS. Titta på de ändrade scenerna på granskningssidan.

- [ ] **Step 5: Kör hela sviten, lint och typkontroll, och commit** `Exercise figure: cable paths, anchors and views match the exercise`.

---

### Task 5: Golv, fötter som står still, nacken och de enstaka fallen

**Files:**

- Modify: `src/components/ExerciseDemo.tsx` (`kneelcrunch`, varianten Simning, `inchworm`, `legraise`-varianten Dragon flag, och poser testerna listar)
- Test: `src/test/figure-quality.test.ts`

**Interfaces:**

- Produces: valfritt fält `floorAt?: number` på `Scene`. Golvnivån för scenens figur, standard 91. I dag har ingen scen en egen golvnivå. Fältet sätts bara på en scen som ritar en egen yta som figuren står eller ligger på, och den ytan ritas då i samma höjd.

- [ ] **Step 1: Lägg till tre tester**

```ts
it("ingen led hamnar mer än 1 enhet under golvet", () => {
  // alla vyer, alla T, lederna head, kn, kn2, ft, ft2, ha, ha2: y ≤ (sc.floorAt ?? 91) + 1
});
it("en fot eller hand i golvet glider inte", () => {
  // ft, ft2, ha, ha2 med y ≥ 86 i både läge 0 och läge 1 och högst 1,5 isär:
  // avståndet till läge 0 ≤ 1 i alla T
});
it("nacken böjs högst 45°", () => {
  // vinkeln mellan sh − hip och head − sh ≤ 45° i alla T
});
```

- [ ] **Step 2: Kör testet.** Förväntat: FAIL. Utfallen, Turkish get-up, Hack squat, Vänd benpress, Mountain climbers, Sissy squat, Spanish squat, Inchworm, Kabelcrunch och Dragon flag listas.

- [ ] **Step 3: Rätta poserna.** Kabelcrunch: knästående, repet vid huvudet, bålen rullar ner med huvudet i linje med bålen och armbågarna mot knäna. Simning: crawl på mage där den dragande armen går under kroppen och inte genom den (kontrollera i bild). Inchworm: fötterna står still medan händerna går fram.

- [ ] **Step 4: Kör testerna.** Förväntat: PASS.

- [ ] **Step 5: Kör hela sviten, lint och typkontroll, och commit** `Exercise figure: floor contact, planted feet and neck`.

---

### Task 6: Bildgranskning och ägarens godkännande

**Files:**

- Lokalt, committas inte: `src/routes/dev-ovningar.tsx` (läs `?stills=0,0.25,0.5,0.75,1`; i dag fast `[0, 0.5, 1]`)
- Modify vid behov: `src/components/ExerciseDemo.tsx`, med ett riktat test för varje fel som går att mäta

- [ ] **Step 1: Låt granskningssidan ta lägena från `?stills=` och starta `npm run dev -- --port 5199`.** Finns sidan inte kvar: återskapa en lokal kopia med samma innehåll.

- [ ] **Step 2: Gå igenom alla 353 övningar**, med `/dev-ovningar?mode=all&cols=3&stills=0,0.25,0.5,0.75,1&from=N&n=24`, i omgångar om 24 och i mörkt tema. Ta en skärmbild per omgång och läs varje bild. Skriv ner varje fel som övning, läge och vad som är fel. Gå också igenom de sidoliggande övningarna (Clamshells, Sidoliggande benlyft) och välj en vy som läses som sidoliggande.

- [ ] **Step 3: Rätta felen.** För varje fel som går att mäta: ett riktat test i `exercise-scenes.test.ts` som fallerar före rättelsen. Kör hela sviten, lint och typkontroll, och committa per felgrupp.

- [ ] **Step 4: Öppna översikten i Safari på ägarens dator och installera ett bygge på telefonen** (bygget enligt Global Constraints, `CURRENT_PROJECT_VERSION=4`, installeras med `xcrun devicectl device install app`). Be ägaren godkänna och ta emot ändringar. Ändringar går tillbaka till Step 3.

---

### Task 7: Skeppa

- [ ] **Step 1: Kontrollera att PR #49 är sammanslagen i `main`** (`gh pr view 49 --json state` ger `MERGED`). Om inte: be ägaren slå ihop den, och vänta.

- [ ] **Step 2: Slå ihop `origin/main` i `feat/figure-quality`, kör hela sviten, lint och typkontroll, pusha och öppna en PR** med specen, planen, granskningens siffror före och efter, och testerna.

- [ ] **Step 3: Kör granskningsskriptets kontroller en sista gång** (testerna i `figure-quality.test.ts`, `figure-orientation.test.ts`, `exercise-scenes.test.ts`). Förväntat: noll fel utöver namngivna undantag.

- [ ] **Step 4: Bygg 1.0 (4) från en ren kopia av PR-grenen, kontrollera att `dev-ovningar` inte finns i bunten, ladda upp till App Store Connect och städa bort byggkopian och byggfilerna.**
