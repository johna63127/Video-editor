#!/usr/bin/env bash
# A: original beat + lap beeps + a little natural sound.  B: natural sound + lap beeps only (add a trending sound in the Shorts app).
set -euo pipefail
R=/tmp/claude-0/s/486157436847/scratchpad/ride; OUT=/home/user/Video-editor/shorts/last-lap
mkdir -p $OUT; cd $R
ffmpeg -y -v error -i seg/base.mkv -vn -ac 1 -ar 48000 -af "highpass=f=90,loudnorm=I=-24:TP=-3" build/nat.wav
# static gain to about -14 LUFS (no dynamic loudnorm, keeps the loop seam clean)
I=$(ffmpeg -nostats -i build/beat.wav -i build/fx.wav -i build/nat.wav -filter_complex "[0:a]volume=0.9[m];[1:a]volume=0.8[f];[2:a]volume=0.5[n];[m][f][n]amix=inputs=3:duration=first:normalize=0,ebur128" -f null - 2>&1 | grep -E '^\s+I:' | tail -1 | awk '{print $2}')
G=$(python3 -c "print(-14.3-($I))")
ffmpeg -y -v error -i build/video.mp4 -i build/beat.wav -i build/fx.wav -i build/nat.wav -filter_complex \
 "[1:a]volume=0.9[m];[2:a]volume=0.8[f];[3:a]volume=0.5[n];[m][f][n]amix=inputs=3:duration=first:normalize=0,volume=${G}dB,alimiter=limit=0.89:level=false,aresample=48000,atrim=0:18[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t 18 -movflags +faststart $OUT/LastLap_Short_beat.mp4
ffmpeg -y -v error -i build/video.mp4 -i build/fx.wav -i build/nat.wav -filter_complex \
 "[1:a]volume=0.6[f];[2:a]volume=1.0[n];[f][n]amix=inputs=2:duration=first:normalize=0,aresample=48000,atrim=0:18[a]" \
 -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t 18 -movflags +faststart $OUT/LastLap_Short_for-trending-sound.mp4
