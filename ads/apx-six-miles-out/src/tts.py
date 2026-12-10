"""Generate the APX 'Six Miles Out' voiceover with Kokoro am_fenrir, one clip per line."""
import json, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

D = "/tmp/claude-0/s/486157436847/scratchpad/apx/"
k = Kokoro(D + "models/kokoro-v1.0.onnx", D + "models/voices-v1.0.bin")

# (id, spoken text, speed, pause_after_s, caption text)
LINES = [
    ("hook",   "You're six miles out, and your tire, just went flat.", 1.22, 0.10, "You're six miles out, and your tire just went flat."),
    ("hook2",  "No, seriously. What's the plan?",                      1.34, 0.06, "No, seriously. What's the plan?"),
    ("walk",   "Most riders, just walk it out.",                       1.20, 0.06, "Most riders just walk it out."),
    ("pump",   "I used to think a pump was enough.",                   1.26, 0.05, "I used to think a pump was enough."),
    ("hole",   "But a pump, can't fix a hole.",                        1.10, 0.10, "But a pump can't fix a hole."),
    ("reveal", "So now I carry this. The Trail Flat Fix Kit.",         1.20, 0.08, "So now I carry this. The Trail Flat Fix Kit."),
    ("plug",   "A plug tool, for tubeless punctures.",                 1.28, 0.05, "A plug tool for tubeless punctures."),
    ("tube",   "A light, tee pee you spare tube.",                     1.28, 0.05, "A light TPU spare tube."),
    ("levers", "And tire levers, to swap it fast.",                    1.30, 0.08, "And tire levers to swap it fast."),
    ("price",  "All three, forty one ninety nine.",                    1.18, 0.05, "All three, $41.99."),
    ("url",    "At, eh pee ex bike dot com.",                          1.12, 0.06, "At APXBIKE.COM"),
    ("cta",    "Don't walk it out.",                                   1.05, 0.70, "Don't walk it out."),
]

def trim(x, sr, thr=0.012):
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0:
        return x
    a = max(0, idx[0] - int(0.02 * sr)); b = min(len(x), idx[-1] + int(0.04 * sr))
    return x[a:b]

out, meta, t = [], [], 0.0
sr0 = None
for lid, text, speed, pause, cap in LINES:
    audio, sr = k.create(text, voice="am_fenrir", speed=speed, lang="en-us")
    sr0 = sr
    a = trim(np.asarray(audio, dtype=np.float32), sr)
    f = int(0.04 * sr)
    a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
    dur = len(a) / sr
    meta.append({"id": lid, "text": text, "caption": cap, "start": round(t, 3), "end": round(t + dur, 3)})
    out.append(a); out.append(np.zeros(int(pause * sr), np.float32))
    t += dur + pause
full = np.concatenate(out)
sf.write(D + "build/voice_raw.wav", full, sr0)
json.dump(meta, open(D + "build/lines.json", "w"), indent=1)
print(f"total {len(full)/sr0:.2f}s")
for m in meta:
    print(f"{m['start']:6.2f}-{m['end']:6.2f} {m['id']:7s} {m['text']}")
