#!/usr/bin/env bash
set -euo pipefail
B=/tmp/claude-0/s/486157436847/scratchpad/apx3; OUT=/home/user/Video-editor/ads/apx-magazine
cd $B
ffmpeg -y -v error -i video_noaudio.mp4 -i voice_norm.wav -i music.wav -i ui.wav -filter_complex "[2:a]volume=0.13[m];[3:a]volume=0.6[u];[1:a]volume=2dB[v];[v][m][u]amix=inputs=3:duration=longest:normalize=0,alimiter=limit=0.93:level=false[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest $OUT/APX_TrailJournal_Liam.mp4
ffmpeg -y -v error -i video_noaudio.mp4 -i voice_norm.wav -i ui.wav -filter_complex "[2:a]volume=0.6[u];[1:a]volume=2dB[v];[v][u]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.93:level=false[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest $OUT/APX_TrailJournal_Liam_no-music.mp4
