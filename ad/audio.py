#!/usr/bin/env python3
"""Synthesised soundtrack: cold wind, riser into the light snap, click + impact,
then a dark punchy 120 bpm beat with whooshes on scene cuts. numpy only."""
import sys, wave
import numpy as np

SR = 48000
DUR = 17.0
N = int(SR * DUR)
rng = np.random.default_rng(3)
t = np.arange(N) / SR


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = ((f >= lo) & (f <= hi)).astype(float)
    # soft edges
    m = np.convolve(m, np.hanning(41) / np.hanning(41).sum(), mode="same")
    return np.fft.irfft(X * m, len(x))


def env(n, a, d):
    e = np.ones(n)
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-np.arange(n - na) / (d * SR))
    return e


def place(buf, sig, at, gain=1.0):
    i = int(at * SR)
    j = min(len(buf), i + len(sig))
    if j > i:
        buf[i:j] += sig[:j - i] * gain


L = np.zeros(N)
R = np.zeros(N)

# --- wind: two decorrelated filtered noises with slow gusts
for ch, seed in ((L, 1), (R, 2)):
    w = band(np.random.default_rng(seed).normal(0, 1, N), 120, 900)
    w2 = band(np.random.default_rng(seed + 9).normal(0, 1, N), 900, 2600) * 0.3
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t + seed) * np.sin(2 * np.pi * 0.07 * t + 1)
    lvl = np.where(t < 3.0, 1.0, 0.45)
    lvl = np.where((t >= 3.0) & (t < 7.0), 0.75, lvl)   # louder in the bad-weather beat
    lvl = np.where(t >= 14.0, 0.5, lvl)
    ch += (w + w2) * gust * lvl * 0.06

# --- riser into the snap (0 -> 1.2 s)
rn = int(1.2 * SR)
rt = np.arange(rn) / SR
sweep = np.sin(2 * np.pi * np.cumsum(180 + 1400 * (rt / 1.2) ** 2.2) / SR)
noise = band(rng.normal(0, 1, rn), 1500, 9000)
riser = (sweep * 0.25 + noise * 0.5) * (rt / 1.2) ** 2.6
place(L, riser, 0.0, 0.5)
place(R, riser, 0.0, 0.5)

# --- switch click + impact at 1.2 s
click = rng.normal(0, 1, int(0.012 * SR)) * env(int(0.012 * SR), 0.0005, 0.002)
place(L, click, 1.19, 0.9); place(R, click, 1.19, 0.9)
n = int(1.6 * SR); it = np.arange(n) / SR
boom = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-it * 3) + 38) / SR) * env(n, 0.002, 0.55)
crack = band(rng.normal(0, 1, n), 200, 6000) * env(n, 0.001, 0.12)
place(L, boom * 0.9 + crack * 0.5, 1.2); place(R, boom * 0.9 + crack * 0.5, 1.2)


# --- beat at 120 bpm from 1.2 s until 14.0 s, then the outro hit
def kick():
    n = int(0.35 * SR); k = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(150 * np.exp(-k * 25) + 45) / SR) * env(n, 0.001, 0.12)


def hat():
    n = int(0.05 * SR)
    return band(rng.normal(0, 1, n), 7000, 16000) * env(n, 0.0005, 0.012)


def snare():
    n = int(0.25 * SR)
    return band(rng.normal(0, 1, n), 900, 7000) * env(n, 0.001, 0.06) + \
        np.sin(2 * np.pi * 190 * np.arange(n) / SR) * env(n, 0.001, 0.04) * 0.4


K, Hh, S = kick(), hat(), snare()
beat = 0.5
b = 0
tt = 1.2
while tt < 14.0 - 1e-6:
    half = 3.0 <= tt < 7.0      # sparser groove in the problem beat
    place(L, K, tt, 0.85); place(R, K, tt, 0.85)
    if b % 2 == 1 and not half:
        place(L, S, tt, 0.35); place(R, S, tt, 0.35)
    if not half or b % 2 == 0:
        place(L, Hh, tt + beat / 2, 0.22); place(R, Hh, tt + beat / 2, 0.16)
    b += 1
    tt += beat

# --- dark pad (D minor), louder in hero/payoff
pad = np.zeros(N)
for fr in (73.42, 110.0, 146.83, 174.61):
    for det in (-0.4, 0.4):
        pad += np.sign(np.sin(2 * np.pi * (fr + det) * t)) * 0.5 + np.sin(2 * np.pi * (fr + det) * t)
pad = band(pad, 40, 700)
pad_env = np.clip((t - 1.2) / 1.5, 0, 1) * np.where(t > 16.2, np.clip((17.0 - t) / 0.8, 0, 1), 1)
pad_env *= np.where((t >= 3.0) & (t < 7.0), 0.6, 1.0)
L += pad * pad_env * 0.018
R += pad * pad_env * 0.018


# --- whooshes on cuts
def whoosh(d=0.5):
    n = int(d * SR); x = np.arange(n) / n
    return band(rng.normal(0, 1, n), 400, 5000) * np.sin(np.pi * x) ** 2


for at in (2.75, 6.75, 10.95, 13.75):
    w = whoosh()
    place(L, w, at, 0.35); place(R, w[::-1] * 0.8, at, 0.35)

# outro hit at the CTA
n = int(2.4 * SR); it = np.arange(n) / SR
hit = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-it * 4) + 41) / SR) * env(n, 0.002, 0.8)
place(L, hit, 14.0, 0.8); place(R, hit, 14.0, 0.8)
place(L, S, 14.0, 0.4); place(R, S, 14.0, 0.4)

st = np.stack([L, R], 1)
st *= np.clip((DUR - t) / 0.4, 0, 1)[:, None]
st = np.tanh(st * 1.4) / np.tanh(1.4)      # gentle limiter
st *= 0.89 / np.abs(st).max()
pcm = (st * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print("wrote", sys.argv[1])
