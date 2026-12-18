"""Synthesized SFX + quiet beat bed, mixed under the -14 LUFS voice in numpy -> mix.wav."""
import sys, subprocess
import numpy as np
import soundfile as sf

SR = 48000
DUR = 29.70
VOICE = sys.argv[1]
OUT = sys.argv[2]
rng = np.random.default_rng(7)
N = int(DUR * SR)
bus = np.zeros(N)


def env(n, a=0.005, r=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if r:
        e *= np.exp(-t / r)
    return e


def lp(x, k):
    """one-pole low-pass, k in (0,1): smaller = darker"""
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc); y[i] = acc
    return y


def add(t, sig, gain=1.0):
    i = int(t * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    bus[i:j] += sig[: j - i] * gain


def whoosh(d=0.32):
    n = int(d * SR)
    x = rng.standard_normal(n)
    t = np.arange(n) / n
    k = 0.02 + 0.25 * np.sin(np.pi * t) ** 2
    y = np.empty(n); acc = 0.0
    for i in range(n):
        acc += k[i] * (x[i] - acc); y[i] = acc
    return y * np.sin(np.pi * t) ** 1.5 * 2.2


def pop(f0=900, d=0.07):
    n = int(d * SR); t = np.arange(n) / SR
    f = f0 * np.exp(-t * 18)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.02)


def tone(f, d, r=0.25, harm=(1, 0.4, 0.15)):
    n = int(d * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(harm))
    return s * env(n, 0.003, r)


def thump(f=70, d=0.3):
    n = int(d * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(f * np.exp(-t * 8) + 30) / SR)
    return s * env(n, 0.002, 0.08) + lp(rng.standard_normal(n), 0.1) * env(n, 0.001, 0.02) * 0.6


def click(d=0.03, bright=0.6):
    n = int(d * SR)
    x = rng.standard_normal(n) * env(n, 0.0005, 0.004)
    hp = x - lp(x, bright)
    return hp * 1.5 + np.sin(2 * np.pi * 3200 * np.arange(n) / SR) * env(n, 0.0005, 0.006) * 0.5


def noise_bed(t0, t1, k, gain, flutter=0.0, fin=0.15, fout=0.15):
    n = int((t1 - t0) * SR)
    y = lp(rng.standard_normal(n), k)
    tt = np.arange(n) / SR
    e = np.minimum(1, tt / max(fin, 1e-3)) * np.minimum(1, (t1 - t0 - tt) / max(fout, 1e-3))
    if flutter:
        e *= 1 + flutter * np.sin(2 * np.pi * 0.7 * tt + rng.uniform(0, 6))
    add(t0, y / (np.abs(y).max() + 1e-9) * e, gain)


CUTS = [1.95, 2.78, 3.90, 5.45, 6.84, 8.33, 10.48, 11.95, 13.35, 14.80, 16.55, 18.45, 19.58, 21.62, 22.85, 24.12,
        25.15, 26.35, 27.05, 28.65]
for c in CUTS:
    add(c - 0.16, whoosh(), 0.16)
    add(c, pop(1300, 0.05), 0.07)
# title / banners / labels / pop-texts
for t, f in [(0.0, 700), (0.15, 900), (1.95, 900), (5.45, 900), (7.0, 800), (8.5, 800), (14.95, 800), (16.75, 800),
             (21.77, 800), (23.0, 800), (24.12, 900), (26.35, 900), (27.05, 700), (27.4, 900), (27.65, 1000),
             (13.77, 1000)]:
    add(t, pop(f), 0.22)
# hook impact on frame 1
add(0.0, thump(60, 0.5), 0.3)
# rides: wind / tyre roar
noise_bed(0.0, 1.95, 0.05, 0.10, 0.3, fin=0.005)
noise_bed(2.78, 5.45, 0.04, 0.10, 0.4)
noise_bed(16.55, 18.45, 0.6, 0.06)            # rain hiss
noise_bed(25.15, 26.35, 0.06, 0.13, 0.3)
noise_bed(28.65, DUR, 0.05, 0.10, 0.3, fout=0.005)       # same wind as the opening, so the loop seam is invisible
# screen: mouse click
add(13.65, click(0.025, 0.5), 0.5)
add(12.2, click(0.02, 0.5), 0.15)
# porch: box thud, ding-dong, door
add(18.60, thump(90, 0.25), 0.35)
add(18.76, tone(659.3, 0.5, 0.25), 0.14)
add(19.05, tone(523.3, 0.8, 0.35), 0.14)
# install: mount click, button blip as the light comes on
add(19.70, click(0.03, 0.35), 0.75)
add(19.70, thump(160, 0.08), 0.2)
add(20.20, tone(1760, 0.09, 0.03, (1,)), 0.08)
# charge blips as the bars fill
for k in range(4):
    add(22.85 + 0.3 * k, tone(880 * 2 ** (k / 4), 0.12, 0.04, (1, 0.2)), 0.08)
add(21.9, click(0.02, 0.4), 0.3)  # cable click

# quiet beat bed: 112 bpm kick + hat + soft minor pad (Am - F - C - G)
bpm = 112; beat = 60 / bpm
bed = np.zeros(N)
def badd(t, s, g):
    i = int(t * SR); j = min(N, i + len(s))
    if i < N: bed[i:j] += s[: j - i] * g
k_s, h_s = thump(55, 0.35), click(0.04, 0.15)
t = 0.0; b = 0
while t < DUR:
    badd(t, k_s, 0.55 if b % 2 == 0 else 0.35)
    badd(t + beat / 2, h_s, 0.12)
    t += beat; b += 1
chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (130.8, 164.8, 196.0), (196.0, 246.9, 293.7)]
bar = beat * 4; t = 0.0; c = 0
while t < DUR:
    n = int(bar * SR); tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) for f in chords[c % 4])
    e = np.minimum(1, tt / 0.3) * np.minimum(1, (bar - tt) / 0.3)
    badd(t, s * e, 0.05)
    t += bar; c += 1
# end: bed fades out

v, sr = sf.read(VOICE)
if v.ndim > 1:
    v = v.mean(1)
assert sr == SR, sr
v = np.pad(v, (0, max(0, N - len(v))))[:N]
# duck the bed under speech
ve = np.abs(v)
win = int(0.05 * SR)
ve = np.convolve(ve, np.ones(win) / win, "same")
duck = 1 - 0.55 * np.clip(ve / 0.05, 0, 1)
mix = v + bus * 0.9 + bed * 0.22 * duck
pk = np.abs(mix).max()
mix = np.tanh(mix * 1.0) if pk > 0.98 else mix
mix = mix / max(1.0, np.abs(mix).max() / 0.97)
mix = mix * 0.87  # whole mix lands at about -14 LUFS
sf.write(OUT, np.stack([mix, mix], 1), SR, subtype="PCM_16")
print("peak", round(float(np.abs(mix).max()), 3))
