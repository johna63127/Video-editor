"""Re-time every card from your recorded voice-over.

  python3 align_vo.py VO.wav [--offset SECONDS] [--model small] [--out words.json]

Transcribes the VO with faster-whisper word timestamps and writes words.json as
[{"word", "start", "end"}] on the VIDEO timeline (--offset = where the VO starts in the edit).
Then re-run:  python3 broll.py BASE.mp4 OUT.mp4
overlays.json is keyed to words, so nothing else needs changing. If broll.py reports an anchor
word it can't find (you ad-libbed), change that one entry's word in overlays.json.
"""
import json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

a = sys.argv[1:]
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
off = float(opt('--offset', 0))
m = WhisperModel(opt('--model', 'small'), device='cpu', compute_type='int8')
pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', a[0], '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                     capture_output=True, check=True).stdout          # any audio/video file
segs, _ = m.transcribe(np.frombuffer(pcm, np.float32), language='en', word_timestamps=True, vad_filter=True,
                       initial_prompt='Mountain bike jump tutorial: tabletop, lip, preload, pop, casing, nose-dive, run-in, downslope.')
W = [dict(word=w.word.strip(), start=round(w.start + off, 3), end=round(w.end + off, 3))
     for s in segs for w in s.words if w.word.strip()]
json.dump(W, open(opt('--out', 'words.json'), 'w'), indent=0)
print(len(W), 'words ->', opt('--out', 'words.json'))
