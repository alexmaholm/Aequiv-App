#!/bin/zsh
# fe3.sh <out.png> <dirA> <dirB> <dirC>: rows ref, A, B, C in the 3/4, side (body 10 deg towards the camera) and back views
cd ~/Developer/ai-media/aequiv-figure/
F=/opt/homebrew/bin/ffmpeg
P="scale=600:700:force_original_aspect_ratio=decrease,pad=600:700:(ow-iw)/2:0:black,setsar=1"
A=$2; B=$3; C=$4
$F -y -loglevel error -i ref/mal_b.png -i ref/mal_a.png -i ref/mal_c.png -i $A/h40.png -i $A/h80.png -i $A/h180.png -i $B/h40.png -i $B/h80.png -i $B/h180.png -i $C/h40.png -i $C/h80.png -i $C/h180.png -f lavfi -i color=black:600x700 -filter_complex "[12]split=9[k3][k4][k5][k6][k7][k8][k9][k10][k11];[0]${P}[r0];[1]${P}[r1];[2]${P}[r2];[k3][3]overlay=shortest=1[a3];[k4][4]overlay=shortest=1[a4];[k5][5]overlay=shortest=1[a5];[k6][6]overlay=shortest=1[a6];[k7][7]overlay=shortest=1[a7];[k8][8]overlay=shortest=1[a8];[k9][9]overlay=shortest=1[a9];[k10][10]overlay=shortest=1[a10];[k11][11]overlay=shortest=1[a11];[r0][r1][r2]hstack=3,crop=1800:560:0:120[t0];[a3][a4][a5]hstack=3,crop=1800:560:0:120[t1];[a6][a7][a8]hstack=3,crop=1800:560:0:120[t2];[a9][a10][a11]hstack=3,crop=1800:560:0:120[t3];[t0][t1][t2][t3]vstack=4" -frames:v 1 -update 1 $1
stat -f '%Sm %N' $1
