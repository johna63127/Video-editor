"""Add breathing room between sentences of the Liam take (never inside a sentence). Shift EL word timings."""
import json, subprocess, numpy as np, soundfile as sf
O = "/tmp/claude-0/s/486157436847/scratchpad/apx3/"
EL = [("Six",0,0.32),("miles",0.4,0.64),("out.",0.72,1.16),("One",1.36,1.52),("flat.",1.6,2.2),("Most",2.4,2.64),("riders",2.76,3.04),("walk",3.12,3.28),("it",3.36,3.44),("out.",3.56,3.88),("You",4.08,4.16),("don't",4.2,4.32),("have",4.4,4.56),("to.",4.64,4.96),("The",5.2,5.24),("Trail",5.28,5.52),("Flat",5.68,5.92),("Fix",6.0,6.24),("Kit.",6.32,6.56),("Plug.",6.88,7.36),("Tube.",7.52,7.96),("Levers.",8.08,8.68),("Tubeless",8.8,9.28),("or",9.36,9.44),("tubes,",9.52,10.08),("you're",10.16,10.32),("covered.",10.48,11.04),("Forty-one",11.12,11.44),("ninety-nine.",11.6,12.48),("A-P-X",12.52,13.04),("Bike",13.08,13.28),("dot",13.36,13.44),("com.",13.6,14.16)]
GAP_AFTER = {2:0.25, 4:0.55, 9:0.35, 13:0.6, 18:0.3, 19:0.12, 20:0.12, 21:0.35, 26:0.45, 28:0.35}
TAIL = 1.4
raw = subprocess.run(["ffmpeg","-v","error","-i",O+"el/liam.mp3","-ac","1","-ar","48000","-f","f32le","-"],capture_output=True).stdout
x = np.frombuffer(raw, np.float32).copy(); sr = 48000
win = int(0.01*sr)
def quietest(a, b):
    a, b = int(a*sr), int(b*sr)
    if b - a < win*2: return (a+b)//2
    e = np.convolve(x[a:b]**2, np.ones(win), "valid")
    return a + int(np.argmin(e)) + win//2
cuts = []
for i, g in GAP_AFTER.items():
    cuts.append((quietest(EL[i][2], EL[i+1][1]), g))
cuts.sort()
out, words, prev, shift = [], [], 0, 0.0
ci = 0
for wi, (w, s, e) in enumerate(EL):
    while ci < len(cuts) and cuts[ci][0] <= s*sr:
        c, g = cuts[ci]; out += [x[prev:c], np.zeros(int(g*sr), np.float32)]; prev = c; shift += g; ci += 1
    words.append({"w": w, "s": round(s+shift, 3), "e": round(e+shift, 3)})
out += [x[prev:], np.zeros(int(TAIL*sr), np.float32)]
y = np.concatenate(out)
sf.write(O+"voice_raw.wav", y, sr)
json.dump(words, open(O+"words.json","w"), indent=1)
print(f"{len(y)/sr:.2f}s"); print(" ".join(f"{w['w']}@{w['s']}" for w in words))
