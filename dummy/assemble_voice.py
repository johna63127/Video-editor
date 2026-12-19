#!/usr/bin/env python3
"""Join per-sentence voice clips: trim to voiced range, atempo 1.12, 0.12 s gaps, 0.7 s tail (TAIL env var; 0 for an invisible loop).
Writes voice.wav (-14 LUFS) and marks.json (sentence start/end), then Whisper word timings."""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
D = sys.argv[1]
SR = 48000
parts, marks, t = [], [], 0.0
for i in range(1, 10):
    tmp = os.path.join(D, f"c{i}_fast.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(D, f"c{i}.mp3"), "-af", "atempo=1.12",
                    "-ac", "1", "-ar", str(SR), tmp], check=True)
    a, _ = sf.read(tmp, dtype="float32")
    idx = np.where(np.abs(a) > 0.02 * np.abs(a).max())[0]
    a = a[max(0, idx[0] - int(0.015 * SR)): idx[-1] + int(0.04 * SR)]
    d = len(a) / SR
    marks.append({"i": i, "start": round(t, 3), "end": round(t + d, 3)})
    parts.append(a); t += d
    gap = float(os.environ.get("TAIL", "0.7")) if i == 9 else 0.12
    parts.append(np.zeros(int(gap * SR), np.float32)); t += gap
sf.write(os.path.join(D, "voice_cat.wav"), np.concatenate(parts), SR)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(D, "voice_cat.wav"), "-af",
                "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), os.path.join(D, "voice.wav")], check=True)
json.dump(marks, open(os.path.join(D, "marks.json"), "w"), indent=1)
print(f"total {t:.2f}s"); [print(m) for m in marks]
from faster_whisper import WhisperModel
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(D, "voice.wav"), "-ac", "1", "-ar", "16000",
                os.path.join(D, "v16.wav")], check=True)
a, _ = sf.read(os.path.join(D, "v16.wav"), dtype="float32")
m = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = m.transcribe(a, word_timestamps=True, beam_size=5)
words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open(os.path.join(D, "words.json"), "w"), indent=0)
print(" ".join(f'{w["w"]}@{w["s"]}' for w in words))
