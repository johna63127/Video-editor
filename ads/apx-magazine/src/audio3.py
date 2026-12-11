"""Minimal editorial score + soft UI sounds, all synthesized here (no licensed audio)."""
import json, numpy as np, soundfile as sf
from scipy.signal import butter, lfilter
O = "/tmp/claude-0/s/486157436847/scratchpad/apx3/"
SR = 48000
import os; SUF = os.environ.get("SUF", ""); LOOP = SUF == "_loop"
tl = json.load(open(O + f"timeline{SUF}.json")); T1, T2, TF, T3, T4, T5, TP, TT, TL, T7, T7b, T8, T9 = tl["T"]; T = tl["T_END"]
L = int(round(T * SR)); N = L + (3 * SR if LOOP else SR)
rng = np.random.default_rng(2)
def tt(d): return np.arange(int(d * SR)) / SR
def lpf(x, fc, o=2): b, a = butter(o, fc / (SR / 2)); return lfilter(b, a, x)
def hpf(x, fc, o=2): b, a = butter(o, fc / (SR / 2), "high"); return lfilter(b, a, x)
def bus(): return np.zeros(N)
def add(buf, x, at, g=1.0):
    s = int(max(0, at) * SR); e = min(N, s + len(x)); buf[s:e] += x[: e - s] * g
def hz(n): return 440 * 2 ** ((n - 69) / 12)

# ---- pad
pad = bus()
chords = [(0.0, T5, [45, 57, 60, 64, 67, 71]),        # Am9
          (T5, T7, [41, 53, 57, 60, 64]),              # Fmaj7
          (T7, T8, [48, 55, 60, 64, 67]),              # C
          (T8, T9, [43, 55, 59, 62, 69]),              # G6/9
          (T9, T, [45, 57, 60, 64, 71])]               # Am(add9)
for a, b, notes in chords:
    d = b - a + 0.8; t = tt(d); env = np.minimum(1, t / 0.6) * np.minimum(1, (d - t) / 0.8)
    x = np.zeros(len(t))
    for n in notes:
        f = hz(n)
        for det in (-0.12, 0.12):
            x += np.sin(2 * np.pi * f * (1 + det / 100) * t + rng.uniform(0, 6)) * 0.5 + 0.12 * np.sin(4 * np.pi * f * t)
    add(pad, lpf(x * env, 1800) / len(notes), max(0, a - 0.2), 0.5)
# duck the pad briefly on the freeze, then sub drop
k = np.ones(N); s0, s1 = int(TF * SR), int((TF + 0.9) * SR); k[s0:s1] = np.linspace(0.25, 1, s1 - s0); pad *= k

# ---- pluck pulse from the kit reveal (96 BPM 8ths)
pl = bus(); beat = 60 / 96
arp = [69, 72, 76, 72, 74, 72, 76, 79]
t0, i = T5, 0
while t0 < T - 1.0:
    n = arp[i % len(arp)] - (5 if T7 <= t0 < T8 else 0)
    t = tt(0.5); f = hz(n)
    x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t / 0.12)
    add(pl, lpf(x, 3500), t0, 0.16 if i % 2 == 0 else 0.11); i += 1; t0 = T5 + i * beat / 2
kick = bus(); t0 = T5
while t0 < T - 1.0:
    t = tt(0.35); f = 110 * np.exp(-t * 22) + 42
    add(kick, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.14), t0, 0.55); t0 += beat
fadeout = np.ones(N); e0 = int((T - 1.3) * SR); fadeout[e0:] = np.linspace(1, 0, N - e0)
if LOOP: fadeout[:] = 1.0

# ---- UI sounds
ui = bus()
def tick(g=1.0):
    n = int(0.03 * SR); x = hpf(rng.standard_normal(n), 2500) * np.exp(-np.arange(n) / (0.004 * SR))
    return x * 0.25 * g
def whoosh(d=0.5):
    n = int(d * SR); x = rng.standard_normal(n); env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return lpf(hpf(x, 400), 3000) * env * 0.12
def sub_drop():
    t = tt(1.2); f = 70 * np.exp(-t * 2.5) + 30
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.5) * 0.6
def chime():
    t = tt(1.6); x = np.zeros(len(t))
    for f, g in ((1318.5, 0.5), (1975.5, 0.3), (2637, 0.15)): x += np.sin(2 * np.pi * f * t) * g * np.exp(-t / 0.5)
    return x * 0.18
for at in (T1 + 0.12, T2 + 0.1, T3 + 0.08, T4 + 0.25, T5 + 0.05, TP, TT, TL, T7 + 0.35, T7b, T8 + 0.1, T9 + 0.2, T9 + 0.4):
    add(ui, tick(), at - 0.01)
for at in (T1, T2, T3): add(ui, whoosh(0.45), at - 0.05)
add(ui, whoosh(0.5), T4 - 0.05, 0.8); add(ui, whoosh(0.6), T9 - 0.1, 0.9)
add(ui, sub_drop(), TF - 0.02)
# price counter ticks, slowing like the ease-out
for j in range(22):
    p = j / 21; at = T8 + 0.15 + 0.9 * (1 - (1 - p) ** 0.35) * 0.85
    add(ui, tick(0.6), at)
add(ui, chime(), T8 + 0.9)

if LOOP: add(ui, whoosh(0.45), tl["TC"] - 0.05, 0.8)
music = (pad * 0.9 + pl + kick * 0.6) * fadeout
if LOOP:  # wrap everything that rings past the loop point back onto the start -> circular, seamless repeat
    def wrap(b): o = b[:L].copy(); o[:N - L] += b[L:]; return o
    music, ui = wrap(music), wrap(ui)
music /= max(1e-6, np.abs(music).max()); ui = np.clip(ui, -1, 1)
sf.write(O + f"music{SUF}.wav", music * 0.9, SR); sf.write(O + f"ui{SUF}.wav", ui, SR)
print("ok", T)
