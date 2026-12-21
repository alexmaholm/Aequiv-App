#!/bin/zsh
# gray.sh <dir>...: g0/g40/g80/g180.gray from the renders, on black
F=/opt/homebrew/bin/ffmpeg
for d in "$@"; do for a in 0 40 80 180; do [ -f $d/h$a.png ] && $F -y -loglevel error -f lavfi -i color=black:600x700 -i $d/h$a.png -filter_complex "[0][1]overlay=shortest=1,format=gray" -frames:v 1 -f rawvideo $d/g$a.gray; done; done
