"""Detect high-energy audio spikes in every clip of ./raw_clips and classify them.

impact   : broadband transient with strong low end (<200 Hz) - tire impacts, landings, casing
freehub  : sustained/rapid clicking energy 2-8 kHz with little low end - freehub buzz, chain slap
vocal    : harmonic energy 250-3000 Hz with a clear pitch - shouts / reactions
Writes work/audio_spikes.csv (clip, time_s, type, strength_db, low_db, mid_db, high_db).
"""
import subprocess, glob, os, csv, sys
import numpy as np, librosa
from scipy.signal import butter, sosfiltfilt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SR = 22050
rows = []
for path in sorted(glob.glob(os.path.join(ROOT, "raw_clips", "*"))):
    name = os.path.basename(path)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.float32).copy()
    if len(y) < SR: continue
    band = lambda lo, hi: sosfiltfilt(butter(4, [lo, hi] if lo else hi, "band" if lo else "low", fs=SR, output="sos"), y)
    lo, mid, hi = band(0, 200), band(250, 3000), band(2000, 8000)
    hop = 220
    db = lambda x: 20 * np.log10(librosa.feature.rms(y=x, frame_length=882, hop_length=hop)[0] + 1e-9)
    Lb, Mb, Hb, Ab = db(lo), db(mid), db(hi), db(y)
    on = librosa.onset.onset_strength(y=y, sr=SR, hop_length=hop)
    pk = librosa.util.peak_pick(on, pre_max=10, post_max=10, pre_avg=40, post_avg=40, delta=np.median(on) * 1.5 + 0.3, wait=20)
    f0, vflag, _ = librosa.pyin(mid, fmin=150, fmax=900, sr=SR, frame_length=2048, hop_length=hop)
    base = np.median(Ab)
    for i in pk:
        t = i * hop / SR
        strength = Ab[i:i + 10].max() - base
        if strength < 6: continue
        l, m, h = Lb[i:i + 6].max() - np.median(Lb), Mb[i:i + 6].max() - np.median(Mb), Hb[i:i + 6].max() - np.median(Hb)
        voiced = np.nanmean(vflag[i:i + 20].astype(float)) if i + 20 < len(vflag) else 0
        if voiced > 0.5 and m >= h: typ = "vocal"
        elif l >= 8 and l >= h - 3: typ = "impact"
        elif h >= 6: typ = "freehub/chatter"
        else: typ = "other"
        rows.append([name, round(t, 3), typ, round(strength, 1), round(l, 1), round(m, 1), round(h, 1)])
    # sustained freehub buzz: high band well above median for >= 0.4 s with low band quiet
    hb = (Hb - np.median(Hb) > 8) & (Lb - np.median(Lb) < 6)
    run = 0
    for i, v in enumerate(np.append(hb, False)):
        if v: run += 1
        else:
            if run * hop / SR >= 0.4:
                t0 = (i - run) * hop / SR
                rows.append([name, round(t0, 3), f"freehub_buzz({run * hop / SR:.1f}s)", round(float(Hb[i - run:i].max() - np.median(Hb)), 1), "", "", ""])
            run = 0
out = os.path.join(ROOT, "work", "audio_spikes.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["clip", "time_s", "type", "strength_db", "low_db", "mid_db", "high_db"]); w.writerows(sorted(rows, key=lambda r: (r[0], r[1])))
print("wrote", out, len(rows), "spikes")
