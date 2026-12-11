#!/usr/bin/env bash
# Seamless story loop: voice (two-pass loudnorm) + circular score/UI, trimmed to the exact video length.
set -euo pipefail
B=/tmp/claude-0/s/486157436847/scratchpad/apx3; OUT=/home/user/Video-editor/ads/apx-magazine
cd $B
D=$(python3 -c "import json;print(json.load(open('timeline_loop.json'))['T_END'])")
PRE="highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80"
J=$(ffmpeg -hide_banner -i voice_raw_loop.wav -af "$PRE,loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')
# static gain to -14 LUFS (sample-exact length, keeps the loop seam where it is; the mix limiter catches peaks)
GAIN=$(python3 -c "import json,sys;print(-14-float(json.loads(sys.argv[1])['input_i']))" "$J")
ffmpeg -y -v error -i voice_raw_loop.wav -af "$PRE,volume=${GAIN}dB,apad=whole_len=$(python3 -c "print(round($D*48000))")" -ar 48000 voice_norm_loop.wav
mix() { # $1 out, $2 music gain (0 = none)
  ffmpeg -y -v error -i video_noaudio_loop.mp4 -i voice_norm_loop.wav -i music_loop.wav -i ui_loop.wav -filter_complex \
  "[2:a]volume=$2[m];[3:a]volume=0.6[u];[1:a]volume=0.8dB[v];[v][m][u]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.93:level=false,atrim=0:$D[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -t $D -movflags +faststart "$OUT/$1"; }
mix APX_TrailJournal_StoryLoop.mp4 0.13
mix APX_TrailJournal_StoryLoop_no-music.mp4 0
