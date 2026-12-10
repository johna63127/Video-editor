#!/usr/bin/env bash
set -euo pipefail
B=/tmp/claude-0/s/486157436847/scratchpad/apx/build; OUT=/home/user/Video-editor/ads/apx-six-miles-out
cd $B
ffmpeg -y -v error -i video_noaudio.mp4 -i voice_norm.wav -i sfx.wav -i bed.wav -filter_complex "[2:a]volume=0.55[s];[3:a]volume=0.11[b];[1:a][s][b]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.93:level=false[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest $OUT/APX_SixMilesOut_AD.mp4
ffmpeg -y -v error -i video_noaudio.mp4 -i voice_norm.wav -i sfx.wav -filter_complex "[2:a]volume=0.55[s];[1:a][s]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.93:level=false[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest $OUT/APX_SixMilesOut_voice-sfx-only.mp4
