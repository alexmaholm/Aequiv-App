#!/bin/zsh
# ba.sh <out.png> <before dir> <after dir>: rows ref | before | after, columns 3/4 (40), front (0), side (80), boxes A B C on the 3/4 and front
cd ~/Developer/ai-media/aequiv-figure
M=/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg; F=/opt/homebrew/bin/ffmpeg
P="scale=iw*1.205:ih*1.205"
BX=$(python3 $M/boxes2.py 600 1 0 "C 180 250 468 417 cyan" "B 20 380 198 577 yellow" "A 190 450 558 648 red")
BF=$(python3 $M/boxes2.py 600 1 0 "C 170 250 428 417 cyan" "B 0 370 118 577 yellow" "A 90 430 508 648 red")
BS=$(python3 $M/boxes2.py 600 1 0 "A 150 440 330 690 red")
$F -y -loglevel error -i ref/mal_b.png -i ref/mal_c.png -i ref/mal_a.png -i $2/h40.png -i $2/h0.png -i $2/h80.png -i $3/h40.png -i $3/h0.png -i $3/h80.png -f lavfi -i color=black:600x700 -filter_complex "[9]split=9[k0][k1][k2][k3][k4][k5][k6][k7][k8];[0]${P}[s0];[1]${P}[s1];[2]${P}[s2];[k0][s0]overlay=33:8:shortest=1,${BX}[v0];[k1][s1]overlay=33:8:shortest=1,${BF}[v1];[k2][s2]overlay=23:10:shortest=1,${BS}[v2];[k3][3]overlay=shortest=1,${BX}[v3];[k4][4]overlay=shortest=1,${BF}[v4];[k5][5]overlay=shortest=1,${BS}[v5];[k6][6]overlay=shortest=1,${BX}[v6];[k7][7]overlay=shortest=1,${BF}[v7];[k8][8]overlay=shortest=1,${BS}[v8];[v0][v1][v2]hstack=3[r0];[v3][v4][v5]hstack=3[r1];[v6][v7][v8]hstack=3[r2];[r0][r1][r2]vstack=3" -frames:v 1 -update 1 $1
stat -f '%Sm %N' $1
