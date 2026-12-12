#!/usr/bin/env bash
# Final pass: restamp to exact 30 fps CFR (223 frames), text until the sync point, quiet natural sound for adding a sound in-app.
set -euo pipefail
cd /tmp/claude-0/s/486157436847/scratchpad/ride2
ffmpeg -y -v error -i seg/base.mkv -i build/text.png -filter_complex \
 "[0:v]setpts=N/30/TB,trim=end_frame=223[b];[1:v]format=rgba[t];[b][t]overlay=x=(W-w)/2:y=300:enable='lt(t,2.867)'[v];[0:a]asetpts=N/SR/TB,highpass=f=90,volume=19.7dB,alimiter=limit=0.7:level=false,apad,atrim=0:7.433333333333334[a]" \
 -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 -t 7.433333333333334 -movflags +faststart /home/user/Video-editor/shorts/wait-for-the-drop/WaitForTheDrop_Short.mp4
