#!/bin/zsh
# anal.sh <dir>: probe the dir's pt.blend, lay ref and render onto the plates plane with the dir's own outline, trace the shadow under the pec
M=/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg; B=/Applications/Blender.app/Contents/MacOS/Blender
cd ~/Developer/ai-media/aequiv-figure
d=$1
$B -b -P $M/probe.py -- $d/pt.blend $d/probe.npz 2>&1 | grep -E "Error|Traceback"
PL_DIR=$d $B -b --factory-startup -P $M/flatmap.py -- $d/probe.npz $d $d/fm 2>&1 | grep -E "Error|Traceback"
$B -b --factory-startup -P $M/border.py -- $d/fm 2>&1 | grep -E "^==|^x |Error|Traceback"
