# Övningsfiguren: utseendet

## Varför

Ägaren tycker att animationerna inte håller måttet bredvid Hevy och Motra, och vill "vakna upp till en wow-känsla". Vi jämförde med att köpa licensierade animationer (MoveKit, RepDB, Vector Fitness). Inget bibliotek täcker alla 353 övningar, och ägaren valde att i stället göra vår egen figur bättre. Rörelserna rättades i `2026-12-03-figure-quality`. Nu gäller det hur figuren ser ut.

## Mål

1. **Arbetande muskler** ritas som skarpa, anatomiska former med volym och fiberriktning och lyser upp med repetitionen, i stället för suddiga fläckar som ser ut som blåmärken. Framifrån blir magen sex rutor och bröstet två bröstmuskler.
2. **Kroppen** ser skulpterad ut: tydligare axlar, bröst, rygg, rumpa och vader, muskelgränser som syns i ljuset och en tydligare kantbelysning mot den mörka bakgrunden.
3. **Händer och fötter:** stången går genom näven, inte genom handloven, och figuren har skor med sula.
4. **Utrustning:** viktskivor med kant och nav, hantlar med formade huvuden, en kettlebell med fot och glans, en bänk med dyna och stålben, och ett kabeltorn med trissa och viktmagasin.
5. **Tempo** om tiden räcker.

## Utanför målet

- Poser, scener och rörelsebanor. De är testade i `figure-quality` och ändras inte.
- 3D, nya övningar och gränssnitt utanför övningsdemon.

## Det som får det att misslyckas även om det fungerar

- Musklerna ser ut som klistermärken eller serietidning: hårda konturer och tjocka linjer.
- Plottrig linjeteckning. Detaljerna ska synas i ljuset, inte som streck.
- Animationen hackar på iPhone.
- Kroppskartan (`BodyFigure`) går sönder eller tappar sina färger.
- Sidovyn och framvyn ser ut som två olika figurer.

## Begränsningar

- React-SVG. Varje bildruta ritas om (`requestAnimationFrame`).
  - Suddfilter kostar mest. En figur får inte använda fler filter än i dag: 30 från sidan och 36 framifrån med alla muskler tända.
  - Antalet element får växa med högst 50 %. I dag är det 288 från sidan och 299 framifrån med alla muskler tända.
- Testerna förutsätter följande, som ska finnas kvar:
  - konturgruppen med `stroke="rgba(0,0,0,0.32)"` och de nio delarna på den nära sidan i ordning
  - alla `data-gear`-markeringar
  - kettlebellens `circle` och handtagets `path` med `V`-kommandon
  - `data-figure`, `data-band`, `data-machine` och `data-pad`
- Ljus och mörkt tema. Figurens färger blandas från `--foreground` och `--card`, och accenten är `fill-coral`.
- Svensk text i gränssnittet. Inga ändringar i iOS- eller Android-projekten.

## Riktning (mitt beslut, ägaren delegerade)

- **Material:** matt lera som i dag (`SKIN`). Ljuset kommer uppifrån vänster.
  - Muskelgränser syns som mjuka fåror och höjdpunkter, aldrig som streck.
  - Kanten mot bakgrunden får en svag kall kantbelysning.
- **Det minnesvärda är den arbetande muskeln.** Den får en skarp korallfärgad form med ljus och skugga över sig och fibrer som följer muskeln. Den lyser starkare ju längre in i repetitionen figuren är.
  - Allt annat är lugnt: inga nya färger.
  - Utrustningen är grafit (`IRON`) med en metallglans.
- **Skor** i en mörkare lerton med mörk sula. Nävarna sluter sig om stången.

## Tillvägagångssätt

Vi har tre vägar: köpa animationer, gå över till 3D, eller förbättra den befintliga 2D-figurens rendering.

- Ägaren avböjde att köpa animationer på grund av kostnaden.
- 3D är för stort för en natt och skulle kasta bort testade poser.
- Kvar blir att förbättra den befintliga 2D-figuren. Skelettet och poserna behålls, och bara renderingen byts: `figureKit`, `HumanFigure`, `FrontFigure` och utrustningen i `ExerciseDemo`.

## Kvar till den som bygger

Exakta profilvärden, färgstopp och former bestäms med skärmbilder som facit. Varje ändring granskas i bild före commit.
