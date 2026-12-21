#!/bin/zsh
# runv.sh <variant dir>: platetest on the agg71 blend with the dir's own *.py, then renders 0/40/80/180 and gray images
M=/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg; B=/Applications/Blender.app/Contents/MacOS/Blender
cd ~/Developer/ai-media/aequiv-figure
d=$1
$B -b --python-exit-code 1 -P $d/platetest.py -- versions/v_huvud_agg71_mjuk_form/out/aequiv_athlete.blend $d/pt.blend > $d/pt.log 2>&1 || { echo "PLATETEST FAILED"; tail -20 $d/pt.log; exit 1; }
grep -E "CHEST outline|PLATES|SHELF|SHOULDER" $d/pt.log
HS_BLEND=$d/pt.blend HS_ANGLES=0,40,80,180 $B -b --python-exit-code 1 -P $M/hs_yaw.py -- $d > $d/hs.log 2>&1 || { echo "RENDER FAILED"; tail -20 $d/hs.log; exit 1; }
$M/gray.sh $d
echo "$d done $(date +%T)"
