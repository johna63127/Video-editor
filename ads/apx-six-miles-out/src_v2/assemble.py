"""Join the picked Chatterbox takes into one voice track, then get word timings with Parakeet."""
import json, subprocess, numpy as np, soundfile as sf
D = "/tmp/claude-0/s/486157436847/scratchpad/"
O = D + "apx2/"
takes = json.load(open(O + "takes.json"))
ORDER = ["hook", "hook2", "walk", "pump", "hole", "reveal", "plug", "tube", "levers", "price", "url", "cta"]
PAUSE = {"hook": 0.18, "hook2": 0.14, "walk": 0.14, "pump": 0.08, "hole": 0.26, "reveal": 0.14, "plug": 0.08,
         "tube": 0.08, "levers": 0.16, "price": 0.08, "url": 0.14, "cta": 0.8}
out, lines, t, sr0 = [], [], 0.0, None
for lid in ORDER:
    x, sr = sf.read(takes[lid]["file"]); sr0 = sr
    f = int(0.03 * sr); x = x.copy(); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    d = len(x) / sr
    lines.append({"id": lid, "start": round(t, 3), "end": round(t + d, 3)})
    out += [x, np.zeros(int(PAUSE[lid] * sr))]; t += d + PAUSE[lid]
full = np.concatenate(out)
sf.write(O + "voice_raw.wav", full, sr0)
json.dump(lines, open(O + "lines.json", "w"), indent=1)
subprocess.run(["python3", "-I", D + "apx/asr.py", O + "voice_raw.wav", "0", O + "words.json"], check=True)
print(f"total {len(full)/sr0:.2f}s")
for l in lines: print(l)
