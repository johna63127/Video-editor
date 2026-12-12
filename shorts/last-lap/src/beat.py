"""Original 120 BPM phonk-style beat for the 'LAP 2/1' Short, synthesized here (no samples, nothing to claim).
Loops seamlessly: anything ringing past the end is wrapped onto the start."""
import json, numpy as np, soundfile as sf
from scipy.signal import butter, lfilter, sosfilt
O = "/tmp/claude-0/s/486157436847/scratchpad/ride/"
SR = 48000; BPM = 120; B = 60 / BPM; S16 = B / 4
plan = json.load(open(O + "seg/plan.json"))
cuts = np.cumsum([0] + [p["dur"] for p in plan]); T = float(cuts[-1])
L = int(T * SR); N = L + 3 * SR
rng = np.random.default_rng(7)
def tt(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi): return sosfilt(butter(2, [lo / (SR / 2), hi / (SR / 2)], "band", output="sos"), x)
def hp(x, f): return sosfilt(butter(2, f / (SR / 2), "high", output="sos"), x)
def lp(x, f): return sosfilt(butter(2, f / (SR / 2), "low", output="sos"), x)
def bus(): return np.zeros(N)
def add(b, x, at, g=1.0):
    s = int(at * SR) % L if at >= 0 else 0
    e = min(N, s + len(x)); b[s:e] += x[:e - s] * g
def hz(n): return 440 * 2 ** ((n - 69) / 12)

def kick():
    t = tt(0.45); f = 150 * np.exp(-t * 30) + 48
    return np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)) * 0.9
def clap():
    t = tt(0.25); x = bp(rng.standard_normal(len(t)), 900, 4500)
    env = np.exp(-t / 0.06) + 0.6 * np.exp(-((t - 0.012) % 0.011) / 0.004) * (t < 0.035)
    return x * env * 0.5
def hat(open_=False):
    t = tt(0.18 if open_ else 0.05); return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t / (0.06 if open_ else 0.012)) * 0.22
def cowbell(n):
    r = hz(n) / hz(76); t = tt(0.35)
    x = sum(np.sign(np.sin(2 * np.pi * f * r * t)) for f in (587, 845))
    return bp(x, 500 * r, 3500 * r) * (np.exp(-t / 0.09) * 0.8 + 0.2 * np.exp(-t / 0.25)) * 0.16
def b808(n, d):
    t = tt(d + 0.2); f = hz(n) * (1 + 0.6 * np.exp(-t * 40))
    env = np.minimum(1, t / 0.005) * np.exp(-t / 0.9) * np.minimum(1, np.maximum(0, (d + 0.2 - t) / 0.2))
    return np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * env * 0.55
def riser(d):
    t = tt(d); x = hp(rng.standard_normal(len(t)), 2000) * (t / d) ** 2.5 * 0.25
    return x
def boom():
    t = tt(1.2); f = 60 * np.exp(-t * 3) + 28
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.45) * 0.9 + hp(rng.standard_normal(len(t)), 300) * np.exp(-t / 0.08) * 0.25
def beep(f=1320):
    t = tt(0.16); return np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.004) * np.exp(-t / 0.07) * 0.22
def whoosh(d=0.35):
    t = tt(d); x = bp(rng.standard_normal(len(t)), 500, 4000) * np.sin(np.pi * t / d) ** 2
    return x * 0.08

drums, mel, bass, fx = bus(), bus(), bus(), bus()
SLOW = (cuts[2], cuts[3])            # slow-mo lap: beat drops out
OUTRO = cuts[7]                      # "...one more": filtered, kick out
melody = [76, 0, 76, 0, 79, 0, 76, 0, 74, 0, 74, 71, 0, 72, 0, 74]   # 16ths, one bar (E minor-ish)
bassline = [(0, 40, 1.4), (6, 40, 0.4), (8, 43, 0.9), (12, 38, 0.9)]     # (16th, note, dur)
nb = int(round(T / B))
for k in range(nb * 4):                       # 16th-note grid
    t0 = k * S16; step = k % 16
    if SLOW[0] <= t0 < SLOW[1]: continue
    intro = t0 < cuts[1]; outro = t0 >= OUTRO
    if melody[step]: add(mel, cowbell(melody[step]), t0, 0.7 if (intro or outro) else 1.0)
    if step % 2 == 0: add(drums, hat(step % 8 == 6), t0, 0.6 if intro else 1.0)
    elif not intro and not outro: add(drums, hat(), t0, 0.5)
    if not outro:
        if step in (0, 8) or (step == 10 and not intro): add(drums, kick(), t0, 0.6 if intro else 1.0)
        if step in (4, 12) and not intro: add(drums, clap(), t0)
    if not intro and not outro:
        for s16, n, d in bassline:
            if step == s16: add(bass, b808(n, d), t0)
# slow-mo: long 808 drone + riser into the landing, boom when the beat comes back
add(bass, b808(36, SLOW[1] - SLOW[0] - 0.4), SLOW[0], 0.8)
add(fx, riser(1.6), SLOW[1] - 1.6); add(fx, boom(), SLOW[1])
# lap beeps on every new lap (HUD tick), whoosh into each cut
for i, c in enumerate(cuts[:-1]):
    add(fx, beep(1320 if i < 7 else 990), c + 0.03)
    if i: add(fx, whoosh(), c - 0.2)

def wrap(b): o = b[:L].copy(); o[:N - L] += b[L:]; return o
mel_f = mel.copy()                                # outro + intro melody through a low-pass (radio-ish), loops into itself
lo_mask = np.zeros(N); lo_mask[int(OUTRO * SR):] = 1; lo_mask[:int(cuts[1] * SR)] = 1
mel_f = mel * (1 - lo_mask) + lp(mel, 1400) * 1.6 * lo_mask
music = wrap(drums + mel_f + bass)
fxw = wrap(fx)
music = music / np.abs(music).max() * 0.85
sf.write(O + "build/beat.wav", music, SR); sf.write(O + "build/fx.wav", np.clip(fxw, -1, 1), SR)
json.dump({"cuts": [float(c) for c in cuts], "T": T}, open(O + "build/cuts.json", "w"))
print("beat", T, "s")
