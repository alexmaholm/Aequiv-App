# Figuren och övningsklippen

Figuren **agg84** är godkänd av ägaren och är mallen för alla övningsklipp i appen. Nya övningar görs med den. Den ska inte byggas om eller bytas ut, då ser nya klipp annorlunda ut än de gamla.

## Det här behövs

- **Blender 5.3** (klippen är gjorda med 5.3.0). Inga tillägg behövs.
- **ffmpeg**.
- **Figurens två filer**, 69 MB. De är för stora för git och ligger i ägarens privata arkiv, i mappen `RAW/figur-agg84/` (där står också var reservkopian finns). Lägg båda i `tools/figure3d/agg84/` och kontrollera att de är rätt:

```bash
(cd tools/figure3d && shasum -c agg84.sha256)
```

Skripten som byggde figuren finns i PR 61 (`tools/figure-agg84/`). De behövs inte för nya övningar.

I kommandona nedan är `blender` programmet självt. På en Mac: `/Applications/Blender.app/Contents/MacOS/Blender`.

## Lägg till en övning

1. **Lägg in övningen** i `src/lib/exercises.ts`: namn, muskler, redskap och texter.
2. **Ge den ett eget klipp** med en rad i `OWN_KEY` i `src/lib/exerciseClips.ts`: `"övningens-id": "mönster.variant.redskap"`. Utan raden väljer appen klipp efter namnet och kan visa fel rörelse. Två övningar får bara dela klipp om de ser likadana ut.
3. **Uppdatera listan över klipp.** Testet om saknade klipp är rött tills steg 6 är klart, det ska det vara.

```bash
npx vitest run src/test/exercise-clips.test.tsx -u
```

4. **Bygg rörelsen** i `motions/<mönster>.py`. Utgå från den övning som liknar mest, det går mycket fortare än att börja om. En enkel rörelse är inte större än så här (hantellyft åt sidan):

```python
def raise_(ctx):
    P = kit.Poser(ctx.rig)
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):  # s går från 0, början, till 1, slutet
        kit.stand(P)
        a = mix(13, 88, s)  # armens vinkel från kroppen
        return {gear[side]: P.carry(side, swing(a, 14, side), swing(a, 27, side), FORWARD, blade=(kit.follow_blade(a), 0))
                for side in "lr"}

    return kit.make(ctx, pose, kit.reps(), ["shoulders"], ["traps"], P=P, held=kit.each_held(gear), allow=[("upperarm", "torso")])
```

   De två listorna är musklerna som arbetar (stark korall) och hjälper till (svagare korall). De ska följa `muscle` och `secondary` i `src/lib/exercises.ts`. Namnen finns i `muscles_agg84.py`.

5. **Titta snabbt**, ungefär en minut per klipp. Kommandot ritar en rad med enkla bilder i `.figure3d-out/sheets/` och skriver två rader. `SHEET` ska säga OK. `NATURAL` visar kroppsdelar som går in i varandra eller svävar över golvet: titta på bildrutan som står efter `@` vid varje `!`.

```bash
blender -b --python tools/figure3d/sheet.py -- <klippets-namn> --frames 5
```

6. **Rendera klippet**, 3 till 8 minuter. Det sparas bara om alla mätningar är gröna.

```bash
blender -b --python tools/figure3d/render.py -- --clip <klippets-namn>
```

7. **Titta på det färdiga klippet** i full fart, inte bara på stillbilder.

```bash
python3 tools/figure3d/review.py <klippets-namn>
```

8. **Kör testerna**, och titta på övningen i appen.

```bash
blender -b --python tools/figure3d/tests/run.py
npm run test && npm run lint && npx tsc --noEmit -p .
```

## Så ska alla klipp se ut

- Bara snett framifrån (`kit.FRONT`, eller nära den om något skyms). Ingen bakvy.
- 720x720, 30 bilder per sekund, bakgrund `#F4F5F7`, mörka shorts. Det sköter `render.py`.
- Första bildrutan är stillbilden i appen: den ska gå att känna igen övningen på.
- Klippet går runt utan hopp. Övningar med paus ska hålla kvar läget 2 sekunder.
- Läs övningens text i appen när klippet är klart och jämför: grepp, ställning, redskap och håll ska stämma ord för ord.

## Så ska rörelsen se ut

Kroppen är mjuk, så lite får kroppsdelar tryckas ihop. `natural.py` har gränserna, tagna från närbilder på de färdiga klippen:

| Naturligt | Ser fel ut |
| --- | --- |
| låret mot magen i djupa böj, upp till 78 mm | låret djupt in i bröstkorgen |
| vaden mot det egna låret, upp till 85 mm | ett knä inne i ett annat ben eller en arm |
| underarmen mot den egna överarmen, upp till 55 mm | underarm eller hand mer än 25 mm in i mage eller lår |
| överarmen mot revbenen, upp till 45 mm | armen nedsjunken i bröstet |

## Vanliga fel

- Det en hand håller i måste vara tjockt som `equipment.BAR_RADIUS`, annars sluter fingrarna inte om det.
- `allow` säger att två kroppsdelar får röra varandra, men inte hur mycket. Lägg bara till par som verkligen möts, och läs `NATURAL`.
- Den som ligger eller sitter ska vila på golvet eller bänken. Mätningarna i `render.py` märker inte om kroppen svävar någon centimeter, det gör `NATURAL`.
- En hand som vilar eller håller i något ska ligga an på riktigt. `NATURAL` säger till om den svävar över det. Lägg den med `P.hold` (runt en stång) eller `lifts.cup` (på en yta).
- När armen är nästan rak måste armbågens riktning (`pole`) vara lugn, annars snurrar hela armen och triceps hamnar på insidan. `NATURAL` säger till över 90 grader.
- Handtaget ska ligga ungefär vinkelrätt mot underarmen, som i ett riktigt grepp. Pekar det längs armen bryts handleden i sidled. `NATURAL` säger till över 45 grader: vrid handtaget eller flytta armbågen.
- Smalbenet får inte luta för långt över tårna. `NATURAL` säger till över 57 grader: låt överkroppen luta mer framåt, eller flytta fram foten. En bakre fot på en bänk ligger på vristen, inte på tårna.
- Muskler på ryggsidan syns nästan inte i vår vy. Vrid kameran lite hellre än att ändra färgen.
- Blicken följer rörelsen. Vrid huvudet mjukt, över ungefär 45 grader blir halsen ojämn.
- Ändrar du en delad fil (`kit.py`, `equipment.py`, `hands.json`, `figure.py`) påverkas alla klipp som använder den nästa gång de renderas. Kör `sheet.py` på några av dem.
