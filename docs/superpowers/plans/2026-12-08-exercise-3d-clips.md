# Övningsfiguren i 3D: färdiga videoklipp — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Alla 353 inbyggda övningar visar en felfri 3D-loop, renderad i Blender, i teknikvyn när appen lanseras.

**Architecture:** Appens data avgör vilka klipp som behövs. `clipKey(ex)` bygger nyckeln av mönster, variant och utrustning. Ett snapshot-test skriver listan till `tools/figure3d/clips.json`.

Python-skript i `tools/figure3d/` körs i Blender. Gemensamma delar används av alla klipp: studio, figur, grepp, muskler, utrustning och kontroller. Varje mönster får en egen rörelsemodul i `motions/`.

`render.py` renderar ett klipp, kör kontrollerna och skriver MP4 och affisch till `src/assets/clips/` bara om alla kontroller går igenom. Appen hittar klippen med `import.meta.glob` och visar 2D-figuren när ett klipp saknas.

**Tech Stack:**
- Blender 5.3 (headless) med MPFB 2 och riggen `game_engine`, Python i Blender (`bpy`, `mathutils`) och `unittest` i Blender.
- ffmpeg med H.264.
- React 19, Vite (`import.meta.glob`), Vitest med Testing Library och TypeScript strict.

**Spec:** `docs/superpowers/specs/2026-12-08-exercise-3d-clips-design.md`

## Global Constraints

- **Gren:**
  - Arbeta på `feat/exercise-3d`, skapad från `feat/figure-look`.
  - Commit endast på den grenen. Ingen push och ingen merge utan att ägaren ber om det.
  - Committa aldrig `src/routes/dev-ovningar.tsx`, `src/routeTree.gen.ts`, `.figure-spike/` eller `.figure3d-out/`.
- **Före varje commit:** `npm run test`, `npm run lint` och `npx tsc --noEmit -p .` ska gå igenom. Python-delen kontrolleras med `npm run figure3d:test`.
- **Klipp:**
  - H.264 MP4, `yuv420p`, CRF 22, `+faststart`, 720×720, 30 bilder per sekund. Varje klipp är en repetition som loopar sömlöst.
  - Affisch: första bildrutan som JPEG, 720×720, kvalitet 85.
- **Bakgrund:** ljusgrå `#F4F5F7` med mjuk skugga under figuren. Samma klipp används i ljust och mörkt läge.
- **Figur och kamera:**
  - En enda figur: en muskulös man med slätt huvud utan ansiktsdrag.
  - En kameravinkel per övning, den där rörelsen syns tydligast.
- **Muskler:** arbetande muskler lyser i korall `(0.80, 0.11, 0.07)` på lera `(0.47, 0.47, 0.49)`, i full styrka under den tunga delen av repetitionen. Ingen svagare färg för sekundära muskler.
- **Storlek:** alla klipp tillsammans bör vara högst cirka 60 MB. Det är en mjuk gräns.
- **Upphovsrätt:** inget kopieras från MoveKit eller andra bibliotek, varken modeller, rörelsedata eller bilder. Maskinerna får inte likna ett visst märke.
- **Text:** all text i appen är på svenska.
- **Granskning:** ett klipp är klart först när:
  1. kontrollerna i `render.py` har gått igenom,
  2. Claude har tittat på närbilderna,
  3. ägaren har godkänt klippet.
- **Blender:** körs med `${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}`. Läs aldrig om fabriksinställningar, eftersom det stänger av MPFB.

## Review Focus

1. **Egna övningar** (`custom: true`) har inget klipp. 2D-figuren ska visas och ingen trasig video. Testas i Task 1.
2. **iOS strömsparläge och "minska rörelse":** iOS kan stoppa autoplay, och användaren kan ha valt minskad rörelse. Affischen ska synas, och med `prefers-reduced-motion` ska videon inte spela automatiskt utan ha kontroller. Testas i Task 1.
3. **Inaktuell lista:** om en övning byter namn eller variantregel ska `clips.json` inte tyst bli fel. Snapshot-testet ska fallera tills listan har uppdaterats. Testas i Task 1.
4. **Delade nycklar:** två övningar som delar nyckel men ser olika ut ska upptäckas i granskningen. Varje klipp i granskningsfilmen ska visa namnen på alla övningar som använder det. Testas i Task 4.
5. **Fel i en gemensam del**, till exempel greppet, ska inte bara rättas i det klipp där det syntes. `render.py --all-using <modul>` renderar om alla klipp som använder modulen. Testas i Task 4.

---

### Task 1: Klipplistan och visningen i appen

**Files:**
- Create: `src/lib/exerciseClips.ts`
- Create: `src/assets/clips/.gitkeep`
- Modify: `src/components/TechniqueCoach.tsx:3,12,26-37`
- Modify: `src/lib/technique.ts:672-676` (ta bort `VIDEOS` och dess kommentar)
- Test: `src/test/exercise-clips.test.tsx`
- Generated: `tools/figure3d/clips.json`

**Interfaces:**
- Produces:
  - `clipKey(ex: Pick<ExercisePreset,"name"|"muscle"|"eq">): string` returnerar `` `${pattern}.${variant ?? "base"}.${gear}${incline?"-incline":""}${decline?"-decline":""}${machine?"-machine":""}` `` från `patternFor`, `variantFor` och `setupFor`.
  - `clipSlug(key: string): string` gör om nyckeln till ett filnamn med `[a-z0-9-]`. Punkter blir `--`.
  - `interface ClipEntry { key: string; slug: string; pattern: Pattern; variant: string | null; gear: string; incline: boolean; decline: boolean; machine: boolean; primary: string; exercises: { id: string; name: string }[] }`
  - `clipManifest(list = EXERCISES): ClipEntry[]` sorteras efter antal övningar (flest först) och sedan efter nyckel.
  - `clipFor(ex, files = CLIP_FILES): { video: string; poster: string } | null`
  - `CLIP_FILES: Record<string, string>` kommer från `import.meta.glob("../assets/clips/*.{mp4,jpg}", { eager: true, query: "?url", import: "default" })`, med filnamnet utan ändelse som nyckel.

- [ ] **Step 1: Skriv de fallerande testerna** i `src/test/exercise-clips.test.tsx`:
  - `clip keys cover every built-in exercise`: `clipManifest()` innehåller varje `EXERCISES`-id exakt en gång. Det ger 353 id:n och cirka 262 nycklar.
  - `clip manifest is up to date`: `await expect(JSON.stringify(clipManifest(), null, 2)).toMatchFileSnapshot("../../tools/figure3d/clips.json")`.
  - `slugs are file-safe and unique`: varje slug matchar `/^[a-z0-9-]+$/`, och `new Set(slugs).size === manifest.length`.
  - `technique view plays the clip when one exists`: rendera `TechniqueCoach` för knäböj med `clipFor` mockad till `{video:"/k.mp4",poster:"/k.jpg"}`. Kontrollera att `<video>` har `src="/k.mp4"`, `poster="/k.jpg"`, `loop`, `muted` och `playsinline`.
  - `custom exercise falls back to the 2D figure`: en övning med `custom: true` och okänt namn ger ingen `<video>`, men `[data-figure]` finns.
  - `reduced motion shows the poster with controls`: med `matchMedia("(prefers-reduced-motion: reduce)")` satt till true ska `autoplay` saknas och `controls` finnas.
- [ ] **Step 2: Kör testerna och se att de fallerar.** Kör `npx vitest run src/test/exercise-clips.test.tsx`. Förväntat resultat: FAIL, `exerciseClips` finns inte.
- [ ] **Step 3: Skriv `src/lib/exerciseClips.ts`** enligt Interfaces. Byt sedan `VIDEOS[ex.id]` i `TechniqueCoach` mot `clipFor(ex)`. Videon behåller sina nuvarande klasser och får `poster`. Läs reduced motion med `window.matchMedia` en gång vid rendering.
- [ ] **Step 4: Kör testerna.** Kör `npx vitest run src/test/exercise-clips.test.tsx -u` en gång så att `clips.json` skrivs. Kör sedan utan `-u`. Förväntat resultat: PASS. Kör därefter `npm run test` och `npm run lint`.
- [ ] **Step 5: Commit.** `git add src/lib/exerciseClips.ts src/assets/clips/.gitkeep src/components/TechniqueCoach.tsx src/lib/technique.ts src/test/exercise-clips.test.tsx tools/figure3d/clips.json && git commit -m "feat: exercise clip manifest and clip playback"`

### Task 2: Verktygskedjan i repot, med det rättade greppet och axlarna

Flytta testskripten från scratchpad (`stage.py`, `figure.py`, `grip.py` och hjälpfunktionerna i `squat.py`) till repot och dela upp dem efter ansvar. Beteendet ska vara detsamma som i den senast godkända knäböjen:
- Ledsökningen i `grip.wrap`.
- `shrug` på nyckelbenet med 14° bakåt och 8° uppåt.
- Dual quaternion-skinning.
- `seat_bar`.

**Files:**
- Create: `tools/figure3d/stage.py` (studio, ljus, golv, kamera, material, renderinställningar)
- Create: `tools/figure3d/figure.py` (`build_human`, `body_material`, muskelmaskens infrastruktur `work_mask`)
- Create: `tools/figure3d/rig.py` (`update`, `world`, `empty`, `ik`, `calibrate_pole`, `shrug`)
- Create: `tools/figure3d/grip.py` (från scratchpad, utan miljövariabler)
- Create: `tools/figure3d/contact.py` (`body_points`, `gap_to_cylinder`, `seat_on_skin`)
- Create: `tools/figure3d/tests/run.py` (hittar och kör `tests/test_*.py` med `unittest`, avslutar med kod 1 vid fel)
- Create: `tools/figure3d/tests/test_grip.py`, `tools/figure3d/tests/test_contact.py`
- Modify: `package.json` (script `"figure3d:test": "${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b --python tools/figure3d/tests/run.py"`)
- Modify: `.gitignore` (lägg till `.figure3d-out/`)

**Interfaces:**
- Produces:
  - `grip.hold(rig, side: str, origin: Vector, axis: Vector, radius: float, palm_w: Vector, along_w: Vector, at: Vector) -> bpy.types.Object` skapar handens mål-empty och lindar fingrarna.
  - `grip.wrap(rig, side, axes, origin, axis, radius) -> dict[str, list[float]]` returnerar lederna i grader per finger.
  - `contact.gap_to_cylinder(points: list[Vector], origin: Vector, axis: Vector, radius: float, half_length: float) -> float` returnerar meter. Ett negativt värde betyder att föremålet går in i kroppen.
  - `contact.seat_on_skin(obj, body, radius: float, direction: Vector, clearance: float = 0.001) -> float`
  - `rig.shrug(rig, side, back_deg: float, up_deg: float) -> None`

- [ ] **Step 1: Skriv de fallerande testerna.**
  - `test_grip.py::test_fingers_close_round_a_bar`: bygg figuren och en cylinder med radie 0,014 m. Kör `hold` för båda händerna. Kontrollera för varje finger och segment att `dist_to_axis >= radius + SKIN - 0.002`.
  - `test_grip.py::test_thumb_meets_index`: tummens spets ligger högst 0,03 m från huvudet på `index_03`.
  - `test_grip.py::test_no_broken_finger`: för varje finger skiljer sig lederna 2 och 3 åt med högst 60°, och ingen led är över 105°.
  - `test_contact.py::test_seated_bar_rests_on_skin`: `seat_on_skin` ger `0 <= gap_to_cylinder(...) <= 0.003`.
- [ ] **Step 2: Kör testerna och se att de fallerar.** Kör `npm run figure3d:test`. Förväntat resultat: FAIL med ImportError.
- [ ] **Step 3: Flytta koden** till filerna ovan. Byt miljövariablerna `GRIP`, `CLAV`, `DQS` och `ENGINE` mot parametrar.
- [ ] **Step 4: Kör testerna.** Kör `npm run figure3d:test`. Förväntat resultat: `OK`.
- [ ] **Step 5: Commit.** `git commit -m "feat: figure3d toolchain in repo (grip, shoulders, contact)"`

### Task 3: Kontrollerna

**Files:**
- Create: `tools/figure3d/checks.py`
- Test: `tools/figure3d/tests/test_checks.py`

**Interfaces:**
- Consumes: `contact.body_points`, `contact.gap_to_cylinder`
- Produces:
  - `@dataclass Contact: name: str; kind: Literal["cylinder","floor","surface"]; obj: Object | None; radius: float = 0; half_length: float = 0; max_gap: float = 0.004`. Typen `surface` betyder att kroppen ska vila på ett plan, till exempel en bänkdyna. Planet är den översta ytan på objektets bounding box.
  - `@dataclass Anchor: bone: str; max_slide: float = 0.004`. Benet får inte röra sig mer än detta, till exempel foten på golvet.
  - `run_checks(body, rig, frames: range, contacts: list[Contact], anchors: list[Anchor], step: int = 2) -> Report`
  - `@dataclass Report: ok: bool; failures: list[str]; worst: dict[str, float]` med `to_json()`.
  - Kontroller och gränser:

    | Kontroll | Godkänt när |
    |---|---|
    | Kontakt med föremål | `gap >= -0.002` för alla bildrutor och, för föremål som ska ligga an, `gap <= max_gap` |
    | Golv | lägsta hudpunkt `>= -0.003` |
    | Glidning | ankarets förflyttning `<= max_slide` |
    | Loop | rotationsskillnaden mellan första och sista bildrutans pose är högst 1° per ben |
    | Kroppen genom sig själv | inga överlappande trianglar i `BVHTree.overlap` mellan arm-, bål- och benregioner, utom vid lederna (trianglar som delar viktgrupp med över 0,3 i vikt) |

- [ ] **Step 1: Skriv de fallerande testerna**, ett per kontroll, i små uppställda scener:
  - Figuren sänks 2 cm under golvet. Förväntat: FAIL med `"floor"`.
  - En stång flyttas in i ryggen. Förväntat: `"contact:bar"`.
  - En fot flyttas 1 cm mellan bildruta 1 och 10. Förväntat: `"slide:foot_l"`.
  - Sista bildrutan avviker 5°. Förväntat: `"loop"`.
  - Överarmen roteras in i bålen. Förväntat: `"self"`.
  - Varje kontroll testas också med en ren pose, som ska ge `ok`.
- [ ] **Step 2: Kör testerna och se att de fallerar.** Kör `npm run figure3d:test`. Förväntat resultat: FAIL.
- [ ] **Step 3: Skriv `checks.py`.**
- [ ] **Step 4: Kör testerna.** Kör `npm run figure3d:test`. Förväntat resultat: `OK`.
- [ ] **Step 5: Commit.** `git commit -m "feat: automatic clip checks"`

### Task 4: Renderingsverktyget, figuren och granskningsfilmen

Inget klipp kan bli godkänt utan det här verktyget.

**Files:**
- Create: `tools/figure3d/render.py` (kommandoradsverktyg)
- Create: `tools/figure3d/motion.py` (gränssnittet för rörelsemoduler)
- Create: `tools/figure3d/closeups.py` (närbilder och kontaktark)
- Create: `tools/figure3d/review.sh` (granskningsfilm för en familj)
- Modify: `tools/figure3d/figure.py`:
  - huvud utan ansiktsdrag
  - mer muskler
- Modify: `tools/figure3d/stage.py`:
  - Eevee med ett golv i bakgrundsfärgen och skugga, så att det inte syns någon grå skiva
  - kameran närmare
- Test: `tools/figure3d/tests/test_render.py`

**Interfaces:**
- Consumes: `checks.run_checks`, `clips.json`
- Produces:
  - `motion.py`:
    - `@dataclass Clip: frames: int; camera: tuple[Vector, Vector, float]; contacts: list[Contact]; anchors: list[Anchor]; muscles: list[str]; uses: list[str]`. Fältet `uses` listar de gemensamma moduler klippet använder, till exempel `["grip", "barbell"]`.
    - Varje rörelsemodul `motions/<pattern>.py` exporterar `build(entry: dict, ctx: Ctx) -> Clip`.
    - `Ctx` innehåller `body`, `rig` och `effort`.
  - `render.py`:
    - `blender -b --python tools/figure3d/render.py -- --clip <slug> [--engine eevee|cycles] [--frames 1,62] [--closeups]`
    - `... -- --all-using <module>`
    - `... -- --family <pattern,pattern,...>`
    - Varje klipp skriver PNG-bilder, `report.json` och närbilder till `.figure3d-out/<slug>/`. Bara när `report.ok` är sant skrivs `src/assets/clips/<slug>.mp4` och `<slug>.jpg`.
    - Avslutar med kod 2 när en kontroll fallerar.
  - `review.sh <slug>...` skriver `.figure3d-out/review-<datum>.mp4`. Klippen spelas efter varandra, två gånger var. Varje klipp har en svensk etikett med slug och namnen på alla övningar som använder det.

- [ ] **Step 1: Skriv de fallerande testerna** i `test_render.py`:
  - `test_failed_check_writes_no_clip`: en rörelsemodul som sänker figuren under golvet ger exit 2, och ingen fil skrivs i `src/assets/clips/`.
  - `test_all_using_selects_clips`: `--all-using grip` väljer alla klipp vars `Clip.uses` innehåller `"grip"`, och bara dem.
  - `test_review_label_lists_exercises`: etiketten som byggs för knäböjsnyckeln innehåller namnen på alla dess övningar.
  - `test_faceless_head`: huvudets vertexar framför ansiktsplanet har en största djupavvikelse på högst 4 mm från en slät form, alltså ingen näsa och inga läppar. Huvudet ska dessutom vara symmetriskt.
- [ ] **Step 2: Kör testerna och se att de fallerar.** Kör `npm run figure3d:test`. Förväntat resultat: FAIL.
- [ ] **Step 3: Skriv koden.**
  - Det ansiktslösa huvudet görs genom att släta ut ansiktets vertexar mot en ellipsoid som passar huvudet. Det görs med en shape key på MPFB-kroppen, så att riggen fungerar som förut.
  - Eevee-golvet byggs så här: ett plan med emission i bakgrundsfärgen, som ger färgen `#F4F5F7` efter AgX. Planet får en skuggpass som multipliceras in. Kontrollera att pixeln långt från figuren blir `#F4F5F7 ± 2`.
- [ ] **Step 4: Kör testerna.** Kör `npm run figure3d:test`. Förväntat resultat: `OK`.
- [ ] **Step 5: Jämför Eevee mot Cycles.** Rendera knäböjen med båda motorerna, bildruta 1 och 62. Skicka en jämförelse sida vid sida till ägaren. Eevee används bara om ägaren inte ser någon skillnad i appens storlek. Annars är Cycles standard.
- [ ] **Step 6: Commit.** `git commit -m "feat: render tool, faceless figure, review reel"`

### Task 5: Knäböj, det första riktiga klippet i appen

**Files:**
- Create: `tools/figure3d/motions/squat.py` (rörelsen från testet, alla knäböjsnycklar i `clips.json`)
- Create: `tools/figure3d/equipment.py` (`barbell()` från testet)
- Create: `src/assets/clips/squat--*.mp4` och `.jpg` (genererade)

- [ ] **Step 1: Kör kontrollerna.** Kör `render.py --family squat`. Förväntat resultat: exit 0 för varje knäböjsnyckel, och `report.json` är `ok` för alla.
- [ ] **Step 2: Claudes granskning.** Titta på kontaktarket med närbilder av händer, axlar och fötter från fem vinklar i bildruta 1, i botten och vid två mellanlägen. Varje fel rättas i den gemensamma delen, och klippen renderas om med `--all-using`.
- [ ] **Step 3: Ägarens granskning.** Skicka granskningsfilmen med `SendUserFile`. Skriv ägarens kommentar för varje klipp i `tools/figure3d/review-log.md`. Underkända klipp går tillbaka till Step 2.
- [ ] **Step 4: Kontrollera i appen.** Kör `npm run build:native`. Öppna en knäböjsövning på iPhone eller i simulatorn och kontrollera att klippet loopar utan hack i både ljust och mörkt läge.
- [ ] **Step 5: Commit** av klippen, rörelsemodulen och granskningsloggen. `git commit -m "feat: squat 3D clips"`

### Task 6: Muskelmasker för hela kroppen

**Files:**
- Create: `tools/figure3d/muscles.py`
- Test: `tools/figure3d/tests/test_muscles.py`

**Interfaces:**
- Produces:
  - `MUSCLES: dict[str, MaskFn]` med id:n `quads`, `glutes`, `glute_med`, `hamstrings`, `adductors`, `calves`, `soleus`, `hip_flexors`, `abs`, `lower_abs`, `obliques`, `lower_back`, `lats`, `upper_back`, `traps`, `chest`, `front_delt`, `side_delt`, `rear_delt`, `rotator`, `biceps`, `triceps` och `forearms`.
  - `apply(body, ids: list[str]) -> None` skriver `work_d` och `work_g` som i testet.
  - Formerna följer anatomin: kanterna går längs muskelgränserna, och mjuka spår delar musklernas huvuden.

- [ ] **Step 1: Skriv de fallerande testerna.**
  - För varje id: masken täcker minst 200 vertexar efter subdivision.
  - Masken ligger i rätt kroppsregion, enligt närmaste ben i riggen. `biceps` ligger till exempel på `upperarm`, och normalen pekar framåt i viloposen.
  - Vänster och höger sida är spegelsymmetriska inom 5 %.
- [ ] **Step 2: Kör testerna och se att de fallerar.**
- [ ] **Step 3: Skriv maskerna.**
- [ ] **Step 4: Kör testerna.** Förväntat resultat: PASS.
- [ ] **Step 5: Granska maskerna.** Rendera varje mask framifrån och bakifrån med full ansträngning i `maskdebug` och skicka bilderna till ägaren.
- [ ] **Step 6: Commit.**

### Task 7: Utrustning

Varje föremål är en funktion i `tools/figure3d/equipment.py`, eller i `equipment_machines.py` om filen blir för lång. Funktionen returnerar objektet och dess greppaxlar `grips: list[tuple[Vector, Vector, float]]` (mitt, axel, radie) i objektets lokala koordinater, så att `grip.hold` kan användas direkt.

Test i `tests/test_equipment.py`: varje föremål har rimliga mått, till exempel en hantel med greppdiameter 28–34 mm och en bänkdyna 42–46 cm över golvet. Greppaxlarna ska ligga inuti greppytan.

Föremålen kommer i fyra delsteg, ett commit per delsteg:
1. **Fria vikter:** hantel, kettlebell, viktskiva, medicinboll, magrulle, gummiband (en kurva mellan två ankarpunkter), låda eller steg, chinsstång, dipsställning, bänk (plan, lutande 30° och nedåtlutande 15°) och skivstångsställning.
2. **Kabeltorn:** trissa i justerbar höjd, rep, rakt handtag, enhandsgrepp och fotledsband.
3. **Maskiner:**
   - benpress
   - bensträck
   - liggande och sittande lårcurl
   - pec deck och omvänd pec deck
   - latsdrag
   - sittande rodd
   - bröstpress
   - abduktor och adduktor
   - vadmaskin
   - crunchmaskin
   - hyperextension-bänk

   Rörliga delar ska vara riggade, så att rörelsemodulen kan styra dem.
4. **Kondition:** cykel, roddmaskin, battle ropes och släde.

### Task 8 och framåt: en familj i taget

Samma uppbyggnad för varje familj som Task 5:
1. Rörelsemoduler i `motions/<pattern>.py`.
2. `render.py --family`.
3. Claudes granskning.
4. Ägarens granskning, med loggen i `review-log.md`.
5. Kontroll i appen.
6. Commit med `feat: <familj> 3D clips`.

Rörelsemodulen anger i `Clip` vilka muskler som arbetar, med id:n från Task 6. Det ska stämma med `PRIMARY[pattern]` i `ExerciseDemo.tsx`.

Ordning efter antal övningar, från `clipManifest`:

| Task | Familj (mönster) |
|---|---|
| 8 | ohp, lateral, front, reardelt, uprightrow, shrug |
| 9 | curl, ballcurl, conccurl, spidercurl, triceps, overheadtri, skullcrusher, kickback, benchdip, dips |
| 10 | hinge, hyperext, revhyper, nordic, legcurl, seatedlegcurl, standlegcurl |
| 11 | lunge, sidelunge, latstep, pistol, wallsit, legpress, legext, calf, seatedcalf |
| 12 | vpull, row, seatedrow, invrow, sealrow, straightarm, pullover, facepull |
| 13 | bench, floorpress, pushup, fly, floorfly, crossover, cablepress, machinepress, pecdeck, revpecdeck, revfly |
| 14 | hipthrust, bridge, glute, quadkick, abduct, cableabd, sidelie, birddog, superman |
| 15 | core, plank, legraise, hang, lsit, hollow, deadbug, twist, sidebend, chop, pallof, rollout, kneelcrunch, machinecrunch, climber |
| 16 | cardio, bike, ergrow, ropes, sled, jump, jack, burpee, march, punch, crab |
| 17 | extrot, renegade, getup, svend, pike, handstand |

Om ett mönster i `clips.json` inte finns i tabellen läggs det till i den familj det liknar mest.

Ensidiga övningar visar höger sida. Alternerande övningar visar båda sidorna efter varandra i samma loop. Båda fallen avgörs av varianten.

### Sista task: Klart för lansering

**Files:**
- Test: `src/test/exercise-clips.test.tsx`

- [ ] **Step 1: Skriv de fallerande testerna.**
  - `every built-in exercise has a clip`: `clipFor(ex)` är inte `null` för alla 353 `EXERCISES`.
  - `clips stay within budget`: summan av filstorlekarna i `src/assets/clips/` är högst 60 MB. Det är en mjuk gräns, så om den överskrids skriver testet ut summan och ägaren avgör om gränsen ska höjas.
- [ ] **Step 2: Kör testerna.** Kör `npx vitest run src/test/exercise-clips.test.tsx`. Förväntat resultat: PASS. Om något fallerar visar felet vilka övningar som saknar klipp.
- [ ] **Step 3: Kontrollera hela appen.** Kör `npm run build:native` och öppna appen på iPhone. Bläddra genom minst en övning per familj. Kontrollera också storleken på `native-dist`.
- [ ] **Step 4: Commit.** `git commit -m "test: every exercise ships a 3D clip"`
