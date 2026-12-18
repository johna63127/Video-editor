"""Voice track assembly (step 'voice') and SFX mix (step 'mix')."""
import json
import os
import subprocess
import sys
import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VD = os.path.join(ROOT, 'voice')
SR = 44100
SPEED = 1.1
GAP = 0.12
LEAD = 0.12
TAIL = 0.75


def voice():
    words = json.load(open(os.path.join(VD, 'words.json')))
    clips = []
    t = LEAD
    sents = []
    for i in range(1, 12):
        x, sr = sf.read(os.path.join(VD, 'proc', 'v%02d.wav' % i))
        assert sr == SR
        if x.ndim > 1:
            x = x.mean(1)
        st = t
        clips.append((st, x))
        en = st + len(x) / SR
        ws = [(w, st + a, st + b) for w, a, b in words['v%02d' % i]]
        sents.append({'start': st, 'end': en, 'words': ws})
        t = en + GAP
    total = sents[-1]['end'] + TAIL
    buf = np.zeros(int(total * SR) + SR)
    for st, x in clips:
        i0 = int(st * SR)
        buf[i0:i0 + len(x)] += x
    buf = buf[:int(total * SR)]
    sf.write(os.path.join(VD, 'voice_pre.wav'), buf, SR)
    # speed up 1.1x and normalise to -14 LUFS in its own file
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(VD, 'voice_pre.wav'), '-af',
                    'atempo=%.3f,loudnorm=I=-14:TP=-1.2:LRA=7' % SPEED, '-ar', str(SR), '-ac', '1',
                    os.path.join(VD, 'voice_final.wav')], check=True)
    f = 1 / SPEED
    tl = {'total': total * f,
          'sentences': [{'start': s['start'] * f, 'end': s['end'] * f,
                         'words': [(w, a * f, b * f) for w, a, b in s['words']]} for s in sents]}
    # each sentence's visual block starts a hair before the voice (cut lands on the word)
    json.dump(tl, open(os.path.join(VD, 'timeline.json'), 'w'), indent=1)
    print('total', tl['total'])
    for s in tl['sentences']:
        print(round(s['start'], 2), round(s['end'], 2), ' '.join(w for w, _, _ in s['words']))


# ------------------------------------------------------------------ synthesized sfx

rng = np.random.RandomState(7)


def env(n, a=0.002, r=0.1):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)
    return e


def lp(x, k):
    if k <= 1:
        return x
    return np.convolve(x, np.ones(k) / k, mode='same')


def whoosh(d=0.28):
    n = int(d * SR)
    x = rng.randn(n)
    t = np.linspace(0, 1, n)
    out = np.zeros(n)
    # sweep: band-ish noise via varying lowpass windows
    for k0, k1, g in ((40, 6, 1.0),):
        seg = np.array_split(np.arange(n), 12)
        for j, idx in enumerate(seg):
            k = int(k0 + (k1 - k0) * j / 11)
            out[idx] = lp(x, k)[idx]
    e = np.sin(np.pi * t) ** 1.5
    return out * e * 0.5


def pop():
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 250
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.001, 0.025) * 0.6


def click():
    n = int(0.025 * SR)
    x = rng.randn(n) * env(n, 0.0002, 0.003)
    t = np.arange(n) / SR
    x += np.sin(2 * np.pi * 3200 * t) * env(n, 0.0002, 0.004) * 0.6
    return x * 0.7


def snap():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    crack = rng.randn(n) * env(n, 0.0003, 0.02) * 1.2
    clank = (np.sin(2 * np.pi * 820 * t) + 0.6 * np.sin(2 * np.pi * 1370 * t) + 0.4 * np.sin(2 * np.pi * 2210 * t)) * env(n, 0.0005, 0.12) * 0.5
    hiss = lp(rng.randn(n), 3) * env(n, 0.01, 0.25) * 0.25
    return crack + clank + hiss


def ding():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 2637 * t)) * env(n, 0.002, 0.3) * 0.35 + \
           np.concatenate([np.zeros(int(0.12 * SR)), (np.sin(2 * np.pi * 1760 * t) * env(n, 0.002, 0.35) * 0.35)[:n - int(0.12 * SR)]])


def rumble(d):
    n = int(d * SR)
    x = lp(rng.randn(n), 60) * 3.0
    x += lp(rng.randn(n), 8) * 0.25
    e = np.ones(n)
    k = min(n // 4, int(0.05 * SR))
    e[:k] = np.linspace(0, 1, k); e[-k:] = np.linspace(1, 0, k)
    return x * e * 0.35


def thud():
    n = int(0.3 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (90 * np.exp(-t * 8) + 40) * t) * env(n, 0.002, 0.08) + lp(rng.randn(n), 20) * env(n, 0.001, 0.05) * 2) * 0.8


def footstep():
    n = int(0.12 * SR)
    return lp(rng.randn(n), 25) * env(n, 0.002, 0.03) * 1.6


def mix():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build as B
    v, sr = sf.read(os.path.join(VD, 'voice_final.wav'))
    n = len(v)
    fx = np.zeros(n + SR)

    def put(x, t, g=1.0):
        i = int(t * SR)
        if i < 0 or i >= len(fx):
            return
        m = min(len(x), len(fx) - i)
        fx[i:i + m] += x[:m] * g

    names = [fn.__name__ for _, _, fn in B.SHOTS]
    for k, (t0, t1, fn) in enumerate(B.SHOTS):
        nm = fn.__name__
        if k > 0:
            put(whoosh(), t0 - 0.12, 0.55)
        put(pop(), t0 + 0.02, 0.35)
        if nm == 'shot_desert_chase':
            put(snap(), 0.0, 1.0)
            put(rumble(t1 - t0), t0, 0.6)
        if nm == 'shot_desert_freeze':
            put(whoosh(0.5), t0, 0.4)
        if nm == 'shot_trailhead_walk':
            tt = t0 + 0.1
            while tt < t1:
                put(footstep(), tt, 0.5); tt += 0.36
        if nm == 'shot_phone':
            put(click(), t0 + (t1 - t0) * 0.35, 1.2)
            put(ding(), t0 + (t1 - t0) * 0.62, 0.8)
        if nm in ('shot_ratchet_a', 'shot_ratchet_b', 'shot_garage_ratchet'):
            tt = t0 + 0.05
            per = 0.16 if nm != 'shot_garage_ratchet' else 0.13
            while tt < t1 - 0.03:
                put(click(), tt, 0.9); tt += per
        if nm == 'shot_bits':
            for j in range(10):
                put(click(), t0 + j * 0.06 + 0.22, 0.6)
        if nm == 'shot_pouch':
            put(thud(), t0 + (t1 - t0) * 0.55, 0.5)
        if nm == 'shot_garage_straight':
            put(snap() * 0.5, t0 + 0.05, 0.5)
        if nm == 'shot_park':
            put(rumble(t1 - t0), t0, 0.5)
            put(whoosh(0.6), t0 + 0.25, 0.5)
            put(thud(), t0 + (t1 - t0) * 0.85, 0.8)
        if nm in ('shot_product_hero', 'shot_price'):
            put(pop(), t0 + 0.17, 0.6)
        if nm == 'shot_end':
            put(pop(), t0 + 0.27, 0.5); put(pop(), t0 + 0.52, 0.5)
    fx = fx[:n]
    peak = np.abs(fx).max()
    if peak > 0:
        fx = fx / peak * 0.5
    out = v + fx * 0.55
    out = out / max(1.0, np.abs(out).max() / 0.98)
    sf.write(os.path.join(ROOT, 'out', 'mix.wav'), out, SR)
    print('mix written', len(out) / SR)


if __name__ == '__main__':
    {'voice': voice, 'mix': mix}[sys.argv[1]]()
