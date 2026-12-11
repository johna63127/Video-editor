"""Synthesized SFX + royalty-free beat bed for the APX ad (all generated here, nothing licensed)."""
import json, numpy as np, soundfile as sf

D = "/tmp/claude-0/s/486157436847/scratchpad/apx2/"
SR = 48000
tl = json.load(open(D + "timeline.json"))
words = json.load(open(D + "words.json"))
lines = json.load(open(D + "lines.json"))
T = tl["T_END"]
N = int(T * SR) + SR
rng = np.random.default_rng(1)
tt = lambda d: np.arange(int(d * SR)) / SR

def env(n, a=0.002, r=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)

def lp(x, k):  # crude one-pole lowpass, k in (0,1)
    y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc); y[i] = acc
    return y

def whoosh(d=0.28):
    n = int(d * SR); x = rng.standard_normal(n)
    sweep = np.sin(np.linspace(0, np.pi, n)) ** 2
    hp = x - lp(x, 0.08)
    return hp * sweep * 0.22

def pop():
    t = tt(0.09); f = 900 * np.exp(-t * 30) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.03) * 0.35

def hiss(d=0.9):
    n = int(d * SR); x = rng.standard_normal(n)
    x = x - lp(x, 0.35)
    e = np.minimum(1, np.arange(n) / (0.01 * SR)) * np.exp(-np.arange(n) / (0.45 * SR))
    return x * e * 0.28

def thud():
    t = tt(0.35); f = 120 * np.exp(-t * 12) + 45
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.12)
    click = rng.standard_normal(len(t)) * env(len(t), 0.0005, 0.008)
    return (body * 0.9 + click * 0.3) * 0.75

def impact():
    t = tt(1.2); f = 70 * np.exp(-t * 3) + 32
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.002, 0.45)
    nz = rng.standard_normal(len(t)); nz = lp(nz, 0.15) * env(len(t), 0.001, 0.15)
    return (sub + nz * 0.8) * 0.8

def kaching():
    t = tt(0.9); out = np.zeros(len(t))
    for f0, dl in [(2093, 0.0), (2637, 0.06), (3136, 0.06)]:
        s = int(dl * SR)
        out[s:] += np.sin(2 * np.pi * f0 * t[: len(t) - s]) * np.exp(-t[: len(t) - s] / 0.25) * 0.18
    cl = rng.standard_normal(int(0.05 * SR)) * env(int(0.05 * SR), 0.0005, 0.01) * 0.4
    out[: len(cl)] += cl
    return out

sfx = np.zeros(N)
def add(x, at, g=1.0):
    s = int(max(0, at) * SR); e = min(N, s + len(x)); sfx[s:e] += x[: e - s] * g

scenes = tl["scenes"]; names = tl["names"]
L = {l["id"]: l for l in lines}
def rumble(d):
    n = int(d * SR); x = rng.standard_normal(n); x = lp(lp(x, 0.02), 0.05) * 6
    m = 0.7 + 0.3 * np.sin(np.arange(n) / SR * 2 * np.pi * 1.7)
    e = np.minimum(1, np.arange(n) / (0.05 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.08 * SR))
    return x * m * e * 0.5
for i, s in enumerate(scenes):
    if i > 0: add(whoosh(0.2), s - 0.32, 0.5)
add(rumble(tl["T_FLAT"]), 0, 0.55)                                   # tires on dirt until the flat
add(hiss(1.2), tl["T_FLAT"] - 0.05, 1.1)                              # flat
add(thud(), tl["T_CANT"] - 0.06, 0.9)                                 # punch-in on "can't"
add(impact(), L["reveal"]["start"], 0.9)                              # kit reveal
for w in words:
    if L["reveal"]["start"] + 0.2 < w["t"] < L["reveal"]["start"] + 1.4 and w["w"].lower().strip(",.") in ("carry", "this"):
        add(pop(), w["t"] - 0.11, 0.3)
for lid in ("plug", "tube", "levers"): add(pop(), L[lid]["start"] - 0.11, 0.35)
add(kaching(), tl["T_PRICE"] - 0.05, 1.0)                             # price
ride_s = scenes[names.index("ride")]
add(rumble(T - ride_s), ride_s, 0.45)                                 # riding again at the end
add(thud(), tl["T_OUT"] + 0.15, 0.8)                                  # stamp

# ---- beat bed, 100 BPM; drops out on the twist line, slams back on the reveal
bpm = 100; beat = 60 / bpm
bed = np.zeros(N)
def kick():
    t = tt(0.4); f = 150 * np.exp(-t * 25) + 48
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.18)
def clap():
    n = int(0.2 * SR); x = rng.standard_normal(n); x = x - lp(x, 0.2)
    return x * env(n, 0.001, 0.05) * 0.5
def hat():
    n = int(0.05 * SR); x = rng.standard_normal(n); x = x - lp(x, 0.6)
    return x * env(n, 0.0005, 0.012) * 0.3
def bass(f, d):
    t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(len(t), 0.005, d * 0.6) * 0.5
drop_a, drop_b = L["hole"]["start"], L["reveal"]["start"]
notes = [55.0, 55.0, 65.41, 49.0]  # A1 A1 C2 G1 per bar
def badd(x, at, g):
    if drop_a - 0.05 <= at < drop_b - 0.02: return
    s = int(at * SR); e = min(N, s + len(x)); bed[s:e] += x[: e - s] * g
step = 0
t0 = 0.0
while t0 < T - 0.3:
    b = step % 8  # 8th notes
    if b in (0, 3, 4): badd(kick(), t0, 1.0)
    if b in (2, 6): badd(clap(), t0, 0.8)
    badd(hat(), t0, 0.7 if b % 2 else 0.4)
    if b in (0, 3, 4, 7):
        badd(bass(notes[(step // 8) % 4], beat * 0.45), t0, 0.7)
    step += 1; t0 = step * beat / 2
# restart bar exactly on reveal
fade = np.ones(N); e0 = int((T - 0.9) * SR); fade[e0:] = np.linspace(1, 0, N - e0)
bed *= fade

sf.write(D + "sfx.wav", np.clip(sfx, -1, 1), SR)
sf.write(D + "bed.wav", np.clip(bed / max(1e-6, np.abs(bed).max()) * 0.9, -1, 1), SR)
print("ok", T)
