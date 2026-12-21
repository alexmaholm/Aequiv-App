#!/bin/zsh
# meas.sh <dir> ... : back-edge gap in the side view at 80, near-shoulder gap in 3/4, back-view gap (ref minus ours, + = ref further out)
S=/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg; F=/opt/homebrew/bin/ffmpeg
for d in "$@"; do for a in 40 80 180; do $F -y -loglevel error -f lavfi -i color=black:600x700 -i $d/h$a.png -filter_complex "[0][1]overlay=shortest=1,format=gray" -f rawvideo $d/g$a.gray; done; done
hdr="z     "; for d in "$@"; do hdr="$hdr $(basename $d | cut -c1-6)"; done
echo "== side (80): back edge gap"; echo $hdr
paste -d' ' <(python3 $S/silh3.py $S/ref_a.gray 467 $1/g80.gray | awk '/^1\.[456]/{print $1}') $(for d in "$@"; do echo "<(python3 $S/silh3.py $S/ref_a.gray 467 $d/g80.gray | awk '/^1\.[456]/{printf \"%6s\\n\", \$9}')"; done | tr '\n' ' ' | sed 's/^/ /') 2>/dev/null
