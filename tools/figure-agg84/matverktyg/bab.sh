#!/bin/zsh
# bab.sh <out.png> <before dir> <after dir>: back before/after, rows before | after, columns back (180) | back 3/4 (150) | side (90) | side 80;
# boxes on the back view: A the upper back across the shoulder blades, B and C the back of each shoulder
M=/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg; F=/opt/homebrew/bin/ffmpeg
BK=$(python3 $M/boxes2.py 600 1 0 "A 110 370 490 470 red" "B 50 430 200 600 yellow" "C 400 430 550 600 cyan")
$F -y -loglevel error -i $2/h180.png -i $2/h150.png -i $2/h90.png -i $2/h80.png -i $3/h180.png -i $3/h150.png -i $3/h90.png -i $3/h80.png -f lavfi -i color=black:600x700 -filter_complex "[8]split=8[k0][k1][k2][k3][k4][k5][k6][k7];[k0][0]overlay=shortest=1,${BK}[v0];[k1][1]overlay=shortest=1[v1];[k2][2]overlay=shortest=1[v2];[k3][3]overlay=shortest=1[v3];[k4][4]overlay=shortest=1,${BK}[v4];[k5][5]overlay=shortest=1[v5];[k6][6]overlay=shortest=1[v6];[k7][7]overlay=shortest=1[v7];[v0][v1][v2][v3]hstack=4[r0];[v4][v5][v6][v7]hstack=4[r1];[r0][r1]vstack=2" -frames:v 1 -update 1 $1
stat -f '%Sm %N' $1
