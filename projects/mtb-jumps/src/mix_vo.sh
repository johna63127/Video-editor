#!/usr/bin/env bash
# Mix the generated VO (vo_track.f32, 48k mono) into the v5 picture: VO cleanup, +6.8 dB on the
# on-camera clips, louder cold open, music-up breathers, sidechain duck under VO, -14 LUFS master.
# See the session notes for the exact filter graph; syncexpr.txt / upexpr.txt hold the time windows.
