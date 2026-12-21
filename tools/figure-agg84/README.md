# Figur agg84: den godkända övningsfiguren

Ansiktslös, grå lerfigur med Mixamo-rigg, byggd i Blender med MPFB (gratis, CC0). **Godkänd av ägaren 2026-12-21.** Det här är källan: det är figuren som ska användas för övningsklippen.

Status: figuren är godkänd. Följande är **inte gjort än** och görs av nästa session, i ordning:
1. `iou.py` (siluett mot referensen i `assets/figure-reference/`).
2. Lägg figuren i en kopia av `tools/figure3d` (verktyget finns på `feat/exercise-3d-curl`, PR #55) och testa en bicepscurl.
3. Först när curl-klippet är godkänt av ägaren: övningsklippen.

## Innehåll
| Sökväg | Vad |
| --- | --- |
| `aequiv_athlete.blend` | Den färdiga figuren (kropp `AequivAthlete.body`, rigg, kläder). Byte för byte lika med checkpointen `v_agg84_mjuk_overrygg` i `~/Developer/ai-media/aequiv-figure/versions/`. |
| `src/` | Byggskripten (`build_figure.py` är ingången, `plates.py` formar bålen) och `tune.json` / `warp.json`. |
| `matverktyg/` | Mätverktyg och `LASMIG.md` (hur man mäter siluetten, renderar vyer och jämför versioner). `fullbody.py` renderar hela figuren och en ruta med appens klippkamera. |
| `preview/` | `helfigur_agg84.png` (framifrån, 3/4, sida, bakifrån) och `app_ruta_agg84.png` (720×720 med appens kamera och bakgrund). |

## Så används den
- Blender 5.3 med tillägget MPFB (installerat som extension) krävs. Blenden pekar på MPFB:s egna texturer, men lerutseendet läggs på av `look.apply(ClayBody)`, så figuren ser rätt ut efter att verktyget lagt på det.
- `definition_map.exr` (50 MB, bakad textur) ligger **inte** i git. Den skapas av bygget (`definition.py`, `bake_definition_map`): kör `blender -b --python-exit-code 1 -P src/build_figure.py` (ca 4–5 minuter).
- Skripten har absoluta sökvägar till `~/Developer/ai-media/aequiv-figure/`, där den fulla arbetsmappen finns (inte ett git-repo, 102 sparade versioner).

## Appens klippformat (för klippen)
720×720 mp4 plus jpg-poster i `src/assets/clips/`. Kameran tittar från `(-1, -0.6, 0.15)` med 58 mm objektiv, bakgrund `#F4F5F7`, figuren fyller ca 75 % av höjden. Bara 3/4 framifrån, mörka shorts, primär stark korall och sekundär svagare. Visas i `TechniqueCoach` högst 256 pt bred.

## Kända begränsningar
- Armhålevecken bakifrån (B/C i arbetsanteckningarna) kommer från hudvikterna i rigg och bas, inte från formen. De kan bara rättas genom att ändra vikterna, vilket påverkar rörelserna, så det gjordes inte.
- Figuren är mätt mot två referenser (framifrån och från sidan). Någon bakifrån-referens finns inte.
