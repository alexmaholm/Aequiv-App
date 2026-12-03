# Människofigur i övningsdemos

## Varför

Ägaren vill att övningsdemon visar en riktig människa med wow-känsla, inte en stiliserad gubbe.
3D prövades (three.js med Xbot, Michelle och en egen kropp från TRELLIS) och förkastades: billig 3D
blev robotlik eller loj. En välgjord 2D-figur prövades på knäböj, bänkpress och armhävningar och
godkändes ("det ser bättre ut", "det ser bra ut").

## Mål

- Alla 353 övningar visar den nya figuren: en matt lerskulptur i appens färger, en sammanhängande
  kropp, ljus uppifrån vänster, svagt kantljus, kontaktskuggor, händer med fingrar och tumme.
- Rörelsen är fast: leder roterar med bevarad längd, händer och fötter i golvet står still,
  mellanlägen där rörelsen behöver en båge, rytm 2,4 s per repetition.
- Arbetande muskler lyser i sin anatomiska form, valda efter övningens primära och sekundära muskel.
- Figuren fungerar i mörkt och ljust tema och vid stor text.

## Icke-mål

- 3D, video eller köpta animationer.
- Nya övningar eller ändrade övningsdata.
- Nya rörelsemönster. Befintliga 93 mönster och varianter behålls.

## Anti-mål

- En figur som ser ledad ut som en skyltdocka (synliga skarvar mellan kroppsdelar).
- Händer eller fötter som glider när de ska stå still.
- Muskelmarkering som lyser på fel muskel.
- Tyngre app: figuren är SVG utan nya beroenden.

## Angreppssätt

1. **2D-figur ritad från skelettet (valt).** Allt räknas fram ur befintliga poser. Gratis, lätt,
   enhetligt för alla övningar.
2. 3D med köpt modell och riktiga 3D-rörelser. Förkastat av ägaren efter prototyp.
3. Köpt animationsbank. Inte prövat. Kan utvärderas senare om 2D inte räcker.

## Design

- **Sidovy (283 övningar):** `HumanBody` i `src/components/HumanFigure.tsx`. Riktningen härleds ur
  knäts böjning (knät böjer alltid bakåt), med armbågen som reserv och höger som standard.
- **Framifrån (70 övningar):** en ny `FrontBody` med samma material, ljus och muskelregioner.
  Axlar och höfter läggs ut åt sidorna från skelettets mittpunkter.
- **Muskelregioner:** bröst, övre rygg, lats, deltoider, biceps, triceps, underarmar, mage,
  sneda bukmuskler, säte, framsida lår, baksida lår, vader och insida lår. De väljs ur
  `muscle`, `secondary` och övningens namn och mönster, i `src/lib/` med test.
- **Redskap:** i grafit (inte kroppens färg), grepp med knuten hand för stång, hantel, kettlebell,
  kabel och band, platt hand när handen är i golvet.
- **Den gamla figuren** finns kvar bakom en växel tills ägaren godkänt den nya i appen, och tas
  sedan bort i en egen ändring.

## Kontroll

- Test: inga kroppsdelar ändrar längd, händer och fötter i golvet står still, riktning och
  muskelval för ett urval övningar.
- Kontaktark för alla 93 mönster i båda teman, granskade bild för bild.
- Typer, lint och alla tester gröna.

## Kvar till byggaren

Detaljform på framifrånfiguren, exakta muskelformer, och vilka mönster som behöver mellanlägen
utöver knäböj.
