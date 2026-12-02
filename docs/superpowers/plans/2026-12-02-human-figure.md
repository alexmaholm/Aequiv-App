# Människofigur i övningsdemos – implementeringsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Alla 353 övningar visar den nya anatomiska figuren, från sidan eller framifrån, med rätt riktning, grepp och muskelmarkering.

**Architecture:** Poserna i `ExerciseDemo.tsx` (93 mönster plus varianter) styr allt. Ren logik (vy, riktning, muskelval) ligger i `src/lib/` med test. Ritningen ligger i `HumanFigure.tsx` (sidovy) och en ny `FrontFigure.tsx` (framifrån), som delar material och muskelregioner. `ExerciseDemo` väljer figur.

**Tech Stack:** React 19, SVG, TypeScript, Vitest, `react-dom/server` för renderingstest.

**Spec:** `docs/superpowers/specs/2026-12-02-human-figure-design.md`

## Global Constraints

- Inga nya beroenden. SVG, inga bilder.
- Fungerar i mörkt och ljust tema (färger via `var(--foreground)`, `var(--card)`, `fill-coral`).
- All användartext på svenska. Kommentarer på engelska.
- Gamla figuren finns kvar bakom `body="classic"` tills ägaren godkänt den nya.
- Ingen merge till main. Arbetet läggs på grenen `feat/exercise-animations` och i en PR.

## Review Focus

1. **Trasig geometri i någon övning** (NaN eller tomma vägar vid någon tidpunkt). Förväntat: alla 353 renderas vid t = 0, 0,5 och 1 utan `NaN`. Testas i Task 4.
2. **Fel riktning** för figurer som är ritade åt vänster (Dips, Bencurl, Ringrodd). Förväntat: ansiktet åt rätt håll. Testas i Task 1.
3. **Fel muskel lyser,** till exempel Bencurl (baksida lår, inte biceps) och Hammarcurl (biceps). Testas i Task 2.
4. **Händer och fötter i golvet glider.** Redan testat i `pose-motion.test.ts`, och körs om i Task 4.
5. **Framifrånövningar med armar över bålen** (Pallof press, vedhuggare). Förväntat: armarna ritas framför bålen. Kontrolleras på kontaktarket i Task 5.

---

### Task 1: Vy och riktning

**Files:**

- Create: `src/lib/figurePose.ts`
- Test: `src/test/figure-pose.test.ts`

**Interfaces:**

- Produces: `viewOf(a: Record<string, [number, number]>): "side" | "front"`, `facingOf(a, b): 1 | -1`

- [ ] Test: `viewOf(sceneFor(Jumping jacks).sc.a) === "front"`, `viewOf(sceneFor(Knäböj).sc.a) === "side"`; `facingOf` ger `-1` för Dips, Bencurl och Ringrodd, och `1` för Knäböj, Bänkpress och Armhävningar.
- [ ] Implementera: framifrån när `|el.x − el2.x| > 8` eller `|kn.x − kn2.x| > 8`. Riktningen ges av tecknet på `cross(kn − hip, ft − kn)`, eftersom knät böjer bakåt, när det är tydligt (`|cross| > 60`) i a eller b. Annars används armbågen med motsatt tecken. Standard är `1`.
- [ ] Kör testet, committa.

### Task 2: Muskelregioner

**Files:**

- Create: `src/lib/muscleRegions.ts`
- Test: `src/test/muscle-regions.test.ts`

**Interfaces:**

- Produces: `type Region = "chest" | "upperBack" | "lats" | "delts" | "biceps" | "triceps" | "forearms" | "abs" | "obliques" | "glutes" | "quads" | "hamstrings" | "calves" | "adductors"`; `regionsFor(ex: { name: string; muscle: Muscle; secondary?: Muscle }, pattern: string): Region[]`

- [ ] Test:
  - Bänkpress → `chest`, `triceps`, `delts`
  - Hammarcurl → `biceps`, `forearms`
  - Bencurl → `hamstrings`, inte `biceps`
  - Marklyft → `hamstrings`, `glutes`, `upperBack`
  - Sidolyft → `delts`
  - Ryska twist → `obliques`
  - Vadpress (om den finns, annars en övning med vad i namnet) → `calves`
- [ ] Implementera med primär muskel, sekundär muskel och namnmönster: curl utan "ben" ger biceps, press, dips och extension ger triceps, marklyft, bencurl, RDL och nordic ger baksida lår, adduktor och sumo ger insida lår, rotation, twist, vedhugg, pallof och sidoböj ger sneda bukmuskler.
- [ ] Kör testet, committa.

### Task 3: Sidofiguren med regioner, och framifrånfiguren

**Files:**

- Modify: `src/components/HumanFigure.tsx` (props `regions: Region[]` ersätter `work`)
- Create: `src/components/FrontFigure.tsx`

**Interfaces:**

- Consumes: `Region` (Task 2)
- Produces: `HumanBody({ a, face, regions, t, grip, floor })` och `FrontBody({ a, regions, t, grip, floor })`, båda returnerar en `<g>`.

- [ ] I sidofiguren: regionformer för alla `Region` som syns från sidan. `adductors` syns inte och ritas inte.
- [ ] Framifrånfiguren:
  - **Axlar och höfter:** axelleder vid `sh ± 7`, höftleder vid `hip ± 4,5` mot respektive arm och ben.
  - **Kropp och huvud:** bålen symmetrisk (bröst, midja, höft), huvudet ovalt med hår och två öron, fötterna framifrån.
  - **Material och ljus:** samma som sidofiguren, med en kontur och skuggning per massa.
  - **Lemmar:** armarna ritas efter bålen.
- [ ] Gemensamma färger och hjälpfunktioner (`smooth`, `part`, färgerna) exporteras från `HumanFigure.tsx` och återanvänds. De kopieras inte.

### Task 4: Koppla in i demon

**Files:**

- Modify: `src/components/ExerciseDemo.tsx`
- Test: `src/test/exercise-figure.test.tsx`

**Interfaces:**

- Consumes: `viewOf`, `facingOf` (Task 1), `regionsFor` (Task 2), `HumanBody`, `FrontBody` (Task 3)

- [ ] Test: `renderToStaticMarkup` av `ExerciseDemo` med `still` = 0, 0,5 och 1 för alla 353 övningar innehåller inte `NaN`, och innehåller figurens kontur.
- [ ] `body` är som standard `"human"`. Figur väljs med `viewOf(sc.a)`, riktning med `facingOf(sc.a, sc.b)`, och muskler med `regionsFor(ex, pat)`.
- [ ] Grepp: knuten hand för skivstång, hantel, kettlebell, kabel och band, platt hand när handen ligger mot golvet, annars avslappnad.
- [ ] Redskapen kettlebell och ab-hjul i grafit för människofiguren, som skivstång och hantel.
- [ ] Kör alla tester, committa.

### Task 5: Granskning och justering

- [ ] Kontaktark för alla 93 mönster (`/dev-ovningar`) i mörkt och ljust tema, och ett urval varianter.
- [ ] Rätta det som syns: riktning, grepp, redskap som krockar med kroppen, och muskler. Committa varje rättning med vad den gäller.
- [ ] Typer, lint och alla tester. Öppna en PR mot main med skärmbilder och kvarstående brister. Ingen merge.
