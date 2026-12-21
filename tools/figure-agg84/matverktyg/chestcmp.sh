#!/bin/zsh
# chestcmp.sh <out.png> <dir>...: chest crops, ref row then one row per dir, views front 0 | 3/4 40 | side 80; plain on top half, high-pass below
cd ~/Developer/ai-media/aequiv-figure
F=/opt/homebrew/bin/ffmpeg
out=$1; shift
CR="crop=600:330:0:370"
ins=(-i ref/mal_c.png -i ref/mal_b.png -i ref/mal_a.png)
for d in "$@"; do ins+=(-i $d/h0.png -i $d/h40.png -i $d/h80.png); done
n=$(( 3 + 3 * $# ))
fc="color=black:600x700,split=$n"
for k in $(seq 0 $((n-1))); do fc="${fc}[k$k]"; done
fc="$fc;[0]scale=iw*1.205:ih*1.205[s0];[1]scale=iw*1.205:ih*1.205[s1];[2]scale=iw*1.205:ih*1.205[s2]"
fc="$fc;[k0][s0]overlay=33:8:shortest=1,${CR}[v0];[k1][s1]overlay=33:8:shortest=1,${CR}[v1];[k2][s2]overlay=23:10:shortest=1,${CR}[v2]"
for k in $(seq 3 $((n-1))); do fc="$fc;[k$k][$k]overlay=shortest=1,${CR}[v$k]"; done
rows=""
for r in $(seq 0 $(( n/3 - 1 ))); do a=$((3*r)); fc="$fc;[v$a][v$((a+1))][v$((a+2))]hstack=3[row$r]"; rows="${rows}[row$r]"; done
fc="$fc;${rows}vstack=$(( n/3 )),format=gray,split[top][h];[h]split[x][y];[y]gblur=sigma=10[bl];[x][bl]blend=all_expr='clip(128+3*(A-B),0,255)'[hp];[top][hp]vstack"
$F -y -loglevel error "${ins[@]}" -filter_complex "$fc" -frames:v 1 -update 1 $out
stat -f '%Sm %N' $out
