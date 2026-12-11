"""Loop version of the voice: original Liam take through "you're covered.", then the new tail take
"Forty-one ninety-nine. Grab yours at A-P-X Bike dot com, before you're" cut right before "six" —
so on replay the file's first words ("Six miles out.") finish the sentence."""
import json, subprocess, numpy as np, soundfile as sf
O = "/tmp/claude-0/s/486157436847/scratchpad/apx3/"
SR = 48000
def load(p): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout, np.float32).copy()
A, B = load(O+"el/liam.mp3"), load(O+"el/tail.mp3")
EL = json.loads(open(O+"el_words_main.json").read())
TB = [("Forty-one",0,0.56),("ninety-nine.",0.64,1.6),("Grab",1.72,1.84),("yours",1.92,2.16),("at",2.24,2.32),
      ("A-P-X",2.4,2.88),("Bike",2.96,3.2),("dot",3.28,3.36),("com,",3.52,4.0),("before",4.16,4.32),("you're",4.36,4.48)]
win = int(0.005*SR)
def quietest(x, a, b):
    a, b = int(a*SR), int(b*SR); e = np.convolve(x[a:b]**2, np.ones(win), "valid"); return a + int(np.argmin(e)) + win//2
GAP_A = {2:0.25, 4:0.55, 9:0.35, 13:0.6, 18:0.3, 19:0.12, 20:0.12, 21:0.35}
out, words, prev, shift = [], [], 0, 0.0
cuts = sorted((quietest(A, EL[i][2], EL[i+1][1]), g) for i, g in GAP_A.items()); ci = 0
for w, s, e in EL[:27]:
    while ci < len(cuts) and cuts[ci][0] <= s*SR:
        c, g = cuts[ci]; out += [A[prev:c], np.zeros(int(g*SR), np.float32)]; prev = c; shift += g; ci += 1
    words.append({"w": w, "s": round(s+shift, 3), "e": round(e+shift, 3)})
endA = quietest(A, EL[26][2], EL[27][1]); out.append(A[prev:endA])
out.append(np.zeros(int(0.45*SR), np.float32))
off = sum(len(o) for o in out)/SR
cutB = quietest(B, 4.43, 4.50)                      # between "you're" and the "s" of "six"
gB = quietest(B, 1.6, 1.72)                          # after "ninety-nine."
segB = [B[:gB], np.zeros(int(0.35*SR), np.float32), B[gB:cutB]]
for w, s, e in TB:
    sh = off + (0.35 if s >= gB/SR else 0)
    words.append({"w": w, "s": round(s+sh, 3), "e": round(e+sh, 3)})
y = np.concatenate(out + segB)
# 4 ms fade at the seam only (end of file) to avoid a click; start of file already starts in near-silence
n = int(0.004*SR); y[-n:] *= np.linspace(1, 0.3, n)
sf.write(O+"voice_raw_loop.wav", y, SR); json.dump(words, open(O+"words_loop.json","w"), indent=1)
print(f"{len(y)/SR:.3f}s  cutB={cutB/SR:.3f}"); print(" ".join(f"{w['w']}@{w['s']}" for w in words[-12:]))
