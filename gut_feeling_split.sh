#!/usr/bin/env bash
# "Having a weird gut feeling I recognise this place" split-screen reel.
# Top half: the bike parked at the spot. Bottom half: riding the spot.
# Caption sits on the seam, white with a black outline.
#
# Usage:
#   ./gut_feeling_split.sh TOP_CLIP BOTTOM_CLIP OUT.mp4 [AUDIO_SRC] [FONT.ttf]
#
# Env overrides:
#   TOP_Y      crop offset (0..1) of the 960px top window inside the scaled top clip  (default 0.62)
#   BOT_X      crop offset (0..1) horizontally for the bottom clip                     (default 0.5)
#   BOT_START  seconds to skip into the bottom clip                                   (default 0)
#   AUDIO_START seconds to skip into AUDIO_SRC                                        (default 0)
#   DUR        output length in seconds (default: length of TOP_CLIP)
#   LINE1/LINE2 caption lines
set -euo pipefail

TOP=${1:?top clip}
BOT=${2:?bottom clip}
OUT=${3:?output file}
AUDIO=${4:-}
FONT=${5:-$(dirname "$0")/fonts/RobotoCondensed-SemiBold.ttf}

TOP_Y=${TOP_Y:-0.62}
BOT_X=${BOT_X:-0.5}
BOT_START=${BOT_START:-0}
AUDIO_START=${AUDIO_START:-0}
DUR=${DUR:-$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$TOP")}
LINE1=${LINE1:-"Having a weird gut feeling I"}
LINE2=${LINE2:-"recognise this place"}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '%s' "$LINE1" > "$tmp/l1.txt"
printf '%s' "$LINE2" > "$tmp/l2.txt"

FS=80
text="fontfile='$FONT':fontsize=$FS:fontcolor=white:borderw=5:bordercolor=black"

filter="
[0:v]scale=1080:-2:flags=lanczos,setsar=1,crop=1080:960:0:'(ih-960)*$TOP_Y'[top];
[1:v]scale=-2:960:flags=lanczos,setsar=1,crop=1080:960:'(iw-1080)*$BOT_X':0[bot];
[top][bot]vstack=inputs=2,fps=30,format=yuv420p,
drawtext=$text:textfile='$tmp/l1.txt':x=(w-text_w)/2:y=960-text_h-26,
drawtext=$text:textfile='$tmp/l2.txt':x=(w-text_w)/2:y=960+14[v]"

args=(-y -i "$TOP" -ss "$BOT_START" -stream_loop -1 -i "$BOT")
amap=()
if [[ -n "$AUDIO" ]]; then
  args+=(-ss "$AUDIO_START" -i "$AUDIO")
  fade_st=$(awk -v d="$DUR" 'BEGIN{print d-0.4}')
  filter+=";[2:a]afade=t=out:st=$fade_st:d=0.4[a]"
  amap=(-map "[a]" -c:a aac -b:a 192k)
fi

ffmpeg -v error "${args[@]}" -filter_complex "$filter" -map "[v]" "${amap[@]}" \
  -t "$DUR" -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p \
  -movflags +faststart "$OUT"

echo "wrote $OUT"
