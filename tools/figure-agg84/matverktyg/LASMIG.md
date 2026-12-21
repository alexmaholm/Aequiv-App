# Mätverktyg för figuren (kopierade från sessionens scratchpad 2026-12-21)

Alla sökvägar pekar på den här mappen. Kör numpy-skript inne i Blender (systemets python saknar numpy).
B=/Applications/Blender.app/Contents/MacOS/Blender, F=/opt/homebrew/bin/ffmpeg.

- runv.sh <mapp>: snabbtest. Mappen ska ha en kopia av alla projektets *.py där bara det du provar skiljer.
  Kör platetest.py på agg71-basen, renderar 0/40/80/180 och gör gråbilder. Snabbtestet ger sidobröstet ca 1-2 mm framför ett fullt bygge.
- hs_yaw.py: renderar huvud och bål (HS_BLEND=<blend> HS_ANGLES=0,40,80,90,180 $B -b -P hs_yaw.py -- <utmapp>).
- torso.py: samma men hela bålen (t<vinkel>.png).
- gray.sh <mapp>...: g0/g40/g80/g180.gray från h*.png, på svart.
- meas.py <mapp>...: konturmätning mot referenserna (refS/refQ/refF.gray). Positivt = vi ligger bakom eller innanför referensen. mal_a slutar vid z 1.447.
- ba.sh <ut.png> <före-mapp> <efter-mapp>: före/efter med rutorna A, B, C (ref | före | efter, vinklar 40 | 0 | 80).
- chestcmp.sh <ut.png> <mapp>...: bröstutsnitt, vanligt och högpass.
- anal.sh <mapp>: probe.py, sedan flatmap.py (PL_DIR=<mapp>), sedan border.py: var skuggan under bröstet ligger, ref mot vår.
- cross.py -- <prefix> <vinkel>: skuggprofiler per z. px2plates.py: pixel till plates-koordinat.
- rowdiff.py a.gray b.gray: medelskillnad per 50 rader (var två renderingar skiljer).
- frontedge.py a.gray b.gray: framkantens läge per rad i t80 (sidoprofil, även under referensens slut).
- liftwhere.py pekar på en gammal variantmapp (vF2) och används inte längre.
- disp.py -- a.npz b.npz (i Blender): hur långt den bakåtvända huden flyttats bakåt (mm) per |x| och z, plus ryggkonturen per z. Visar branta kanter i en push.
- outline80.py -- a.npz b.npz a_gNN.gray [vinkel max|min]: vilken vertex som bildar konturen per rad och hur mycket a flyttat den mot b.
- cmpv.py -- v6.npz b1.npz c.npz v6_gNN.gray [vinkel]: för v6:s konturvertexar, pushen i v6 mot c.
- mkfield.py: skrev första versionen av SHOULDER_BACK-tabellen ur outline80-utdata (historik, behövs inte för att bygga).
- bab.sh <ut.png> <före-mapp> <efter-mapp>: ryggen före/efter, vinklar 180 | 150 | 80, rutor A (övre ryggen), B och C (skuldrornas baksida). Kräver h150.png.
- hookmeas.py -- a.gray ... (i Blender): hur skarpa vecken vid armhålan (B, C) och linjen över övre ryggen (A) är i ryggvyn, som medel av |högpass|. agg82 A 2.66, agg83 1.83, agg84 1.52, utan skjutning 1.46.
- OBS: disp.py, outline80.py och cmpv.py jämför hörn för hörn. Det fungerar bara mellan snabbtest från samma bas (runv.sh), inte mellan två fulla byggen: där har hörnen olika ordning och siffrorna blir fel. Mellan fulla byggen, jämför renderade konturer (alfakanten per rad i h90/h80).
- fullbody.py -- <mapp> (i Blender, HS_BLEND=<blend>): hela figuren f0/f40/f90/f180.png och app.png med appens klippkamera (58 mm, från (-1, -0.6, 0.15), 720x720, figuren 75 % av höjden som i squat-klippet).
