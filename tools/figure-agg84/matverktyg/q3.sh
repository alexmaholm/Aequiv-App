# 3/4 near shoulder aligned (K 1.205, head top + neck): ref | A | B, plain + high-pass. usage: zsh q3.sh out.png dirA dirB
S=/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg; F=/opt/homebrew/bin/ffmpeg; cd ~/Developer/ai-media/aequiv-figure
C="crop=300:330:290:300,scale=500:550:flags=lanczos"
$F -y -loglevel error -i ref/mal_b.png -f lavfi -i color=black:600x700 -i $2/h40.png -i $3/h40.png -filter_complex "[0]scale=iw*1.205:ih*1.205[s];[1]split=3[b1][b2][b3];[b1][s]overlay=33:8:shortest=1,${C}[r];[b2][2]overlay=shortest=1,${C}[a];[b3][3]overlay=shortest=1,${C}[b];[r][a][b]hstack=3,format=gray,split[top][h];[h]split[x][y];[y]gblur=sigma=12[bl];[x][bl]blend=all_expr='clip(128+3*(A-B),0,255)'[hp];[top][hp]vstack" -frames:v 1 -update 1 $1
