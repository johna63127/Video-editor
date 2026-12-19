"""HOTO short: synthesized SFX + a beat bed that loops (whole beats in DUR), mixed under the voice -> mix.wav."""
import sys, subprocess
import numpy as np
import soundfile as sf

SR = 48000
DUR = 28.90
VOICE = sys.argv[1]
OUT = sys.argv[2]
GAIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.87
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




def pssht(d=0.11, bright=0.35):
    """one mini-pump stroke: a short burst of air"""
    n = int(d * SR)
    x = rng.standard_normal(n)
    y = x - lp(x, bright)
    return y * env(n, 0.002, 0.035) * 1.4


def buzz(d, f=150):
    """electric pump motor"""
    n = int(d * SR); t = np.arange(n) / SR
    saw = 2 * ((f * t + 0.1 * np.sin(2 * np.pi * 7 * t)) % 1) - 1
    y = lp(saw, 0.25) + 0.3 * lp(rng.standard_normal(n), 0.3)
    e = np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.04)
    return y * e


CUTS = [1.52, 2.72, 4.30, 5.10, 6.55, 8.05, 9.00, 9.98, 11.40, 12.60, 14.00, 15.10, 16.40, 17.45, 18.35, 19.60,
        20.85, 22.25, 23.75, 25.40, 26.75, 27.95]
for c in CUTS:
    add(c - 0.16, whoosh(), 0.15)
    add(c, pop(1300, 0.05), 0.07)
# titles / banners / labels / pop texts
for t, f in [(0.0, 700), (0.15, 900), (1.52, 900), (4.40, 800), (9.10, 900), (10.13, 800), (11.55, 800),
             (14.35, 900), (15.25, 800), (17.60, 800), (18.50, 800), (19.65, 1000), (19.75, 800), (20.15, 1100),
             (21.25, 900), (22.25, 900), (26.75, 700), (27.05, 900), (27.25, 1000)]:
    add(t, pop(f), 0.2)
# frame 1: hard transient (stroke + thump), then the strokes keep coming
add(0.0, thump(60, 0.5), 0.3)
RATE = 4.2
for k in range(0, 7):
    add(k / RATE, pssht(), 0.45)
for k in range(1, 4):                       # loop shot: same phase, so the seam is one more stroke
    add(DUR - k / RATE, pssht(), 0.45)
for k in range(0, 14):                      # time-lapse pumping
    add(5.10 + k / 9.6, pssht(0.07), 0.25)
# desert wind (no fade at the seam), rides
noise_bed(0.0, 1.52, 0.04, 0.09, 0.3, fin=0.005)
noise_bed(DUR - 0.95, DUR, 0.04, 0.09, 0.3, fout=0.005)
noise_bed(2.72, 4.30, 0.05, 0.11, 0.4)
noise_bed(25.40, 26.75, 0.06, 0.12, 0.3)
# tyre going soft: hiss
n = int(0.8 * SR); x = rng.standard_normal(n); hiss = (x - lp(x, 0.5)) * np.exp(-np.arange(n) / SR / 0.45)
add(4.32, hiss, 0.16)
# shop door bell
add(7.55, tone(1318.5, 0.6, 0.3, (1, 0.3)), 0.09)
add(7.68, tone(1568.0, 0.7, 0.35, (1, 0.3)), 0.08)
# website click
add(13.35, click(0.025, 0.5), 0.5)
# pocket: fabric swish + settle
noise_bed(14.0, 14.55, 0.12, 0.08, fin=0.05, fout=0.1)
add(14.55, thump(110, 0.18), 0.25)
# electric pump motor
add(15.12, buzz(2.3), 0.05)
add(23.90, buzz(1.25, 160), 0.05)
# flick + screen on
add(17.71, click(0.03, 0.35), 0.7)
add(17.75, tone(1760, 0.09, 0.03, (1,)), 0.08)
# 5 second ticks
for k in range(5):
    add(18.40 + 0.2 * k, click(0.015, 0.6), 0.35)
# preset beeps
add(19.66, tone(1320, 0.08, 0.03, (1,)), 0.08)
add(20.16, tone(1320, 0.08, 0.03, (1,)), 0.08)
add(20.26, tone(1320, 0.08, 0.03, (1,)), 0.08)
# battery: slice + charge blips
add(20.85, whoosh(0.25), 0.2)
for k in range(3):
    add(21.3 + 0.16 * k, tone(880 * 2 ** (k / 4), 0.12, 0.04, (1, 0.2)), 0.07)
# top-up done
add(25.12, tone(1760, 0.07, 0.02, (1,)), 0.08)
add(25.22, tone(1760, 0.07, 0.02, (1,)), 0.08)
# jump: takeoff whoosh + landing
add(25.80, whoosh(0.4), 0.18)
add(26.40, thump(80, 0.3), 0.4)

# beat bed: a whole number of beats in DUR so the loop seam stays on the grid
beats = 56
beat = DUR / beats
bed = np.zeros(N)
def badd(t, s, g):
    i = int(round(t * SR)); j = min(N, i + len(s))
    if i < N: bed[i:j] += s[: j - i] * g
k_s, h_s = thump(55, 0.35), click(0.04, 0.15)
for b in range(beats):
    t = b * beat
    badd(t, k_s, 0.55 if b % 2 == 0 else 0.35)
    badd(t + beat / 2, h_s, 0.12)
chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (130.8, 164.8, 196.0), (196.0, 246.9, 293.7)]
bar = beat * 4
for c in range(beats // 4):
    t = c * bar
    n = int(bar * SR); tt = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt) for f in chords[c % 4])
    e = np.minimum(1, tt / 0.3) * np.minimum(1, (bar - tt) / 0.3)
    badd(t, s * e, 0.05)

v, sr = sf.read(VOICE)
if v.ndim > 1:
    v = v.mean(1)
assert sr == SR, sr
v = np.pad(v, (0, max(0, N - len(v))))[:N]
ve = np.abs(v)
win = int(0.05 * SR)
ve = np.convolve(ve, np.ones(win) / win, "same")
duck = 1 - 0.55 * np.clip(ve / 0.05, 0, 1)
mix = v + bus * 0.9 + bed * 0.22 * duck
mix = np.tanh(mix * 1.0) if np.abs(mix).max() > 0.98 else mix
mix = mix / max(1.0, np.abs(mix).max() / 0.97)
mix = mix * GAIN
sf.write(OUT, np.stack([mix, mix], 1), SR, subtype="PCM_16")
print("peak", round(float(np.abs(mix).max()), 3))
