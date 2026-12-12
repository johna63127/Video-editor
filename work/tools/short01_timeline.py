#!/usr/bin/env python3
"""404.CARVON Short 01 "Deck drop, 3 angles": the single source of truth for the CapCut blueprint
and a timing-reference preview render (out/short_01_blueprint_preview.mp4).

Timeline unit = frames at 30 fps (CapCut's default project rate). Export is 60 fps.
Music grid = 150 BPM -> 1 beat = 12 frames exactly. All four touchdowns sit on beats.
"""
import os, subprocess, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "raw_clips")
WORK = os.path.join(ROOT, "work", "render", "short01"); os.makedirs(WORK, exist_ok=True)
OUT = os.path.join(ROOT, "out"); os.makedirs(OUT, exist_ok=True)
FPS, OFPS = 30, 60

CLIP = {"d1": "5897c2e5-PXL_20261210_223824030.mov",   # close side angle, 120 fps
        "d2": "5424dafa-PXL_20261210_223920471.mov",   # second angle, 30 fps
        "d3": "543802b6-PXL_20261210_223645223.mov"}   # rear angle, 30 fps
NATIVE = {"d1": 120, "d2": 30, "d3": 30}

# (id, clip, src_in, src_out, speed, frames@30, note)   speed 0 = freeze on src_in
SHOTS = [  # every source point is on the 30 fps grid (k/30 s) so CapCut can split on it exactly
    ("1a", "d1", 55/30, 59/30, 1.0, 4,  "HOOK: rider at the deck lip, no run-up shown"),
    ("1b", "d1", 59/30, 59/30, 0.0, 6,  "FREEZE: front wheel on the lip + zoom punch 100->118%"),
    ("1c", "d1", 59/30, 72/30, 0.5, 26, "air at 0.5x (120 fps source); rear wheel touches on the last frame"),
    ("1d", "d1", 72/30, 78/30, 1.0, 6,  "touchdown exit"),
    ("2a", "d2", 73/30, 100/30, 1.5, 18, "approach ramp 1.5x; match cut: rider travels right in both shots"),
    ("2b", "d2", 100/30, 112/30, 1.0, 12, "real-time air; touchdown on the last frame"),
    ("2c", "d2", 112/30, 121/30, 1.0, 9,  "touchdown exit"),
    ("3a", "d3", 78/30, 120/30, 2.0, 21, "rear-angle approach ramp 2x"),
    ("3b", "d3", 120/30, 129/30, 0.5, 18, "air 0.5x + Smooth slow-mo; TEXT BEHIND RIDER '404' starts here"),
    ("3c", "d3", 129/30, 139/30, 1.0, 10, "touchdown exit, '404' stays behind rider"),
    ("4a", "d1", 52/30, 72/30, 0.4, 50, "HERO replay 0.4x + zoom 100->135%; 404 glitch stinger on first 6 f"),
    ("4b", "d1", 72/30, 84/30, 1.0, 12, "touchdown exit"),
    ("5",  "d1", 84/30, 132/30, 2.0, 24, "ride-out over the next roller 2x"),
    ("6",  "d1", 31/30, 55/30, 2.0, 12, "LOOP run-up 2x; ends on the frame the video opens on"),
]
LANDINGS = [36, 72, 120, 180]          # timeline frames of each touchdown (all on 150 BPM beats)
DUCKS = [(l - 15, l) for l in LANDINGS]  # music muted 0.5 s before each touchdown, slams back on it
TEXT = [("hook", 0, 36), ("behind404", 102, 130)]
GLITCH = (130, 136)


def check():
    t = 0
    for sid, c, a, b, sp, n, _ in SHOTS:
        if sp:
            assert abs((b - a) / sp * FPS - n) < 1e-6, (sid, (b - a) / sp * FPS, n)
        t += n
    assert SHOTS[-1][3] == SHOTS[0][2], "loop seam must match"
    for l in LANDINGS: assert l % 12 == 0
    return t


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(" ".join(cmd)); print(r.stderr[-2500:]); sys.exit(1)


def text_png(name, text, size, y, alpha=255, color=(255, 255, 255), stroke=0):
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    f = ImageFont.truetype(os.path.expanduser("~/.fonts/Anton-Regular.ttf"), size)
    d = ImageDraw.Draw(img)
    w = d.textlength(text, font=f)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text(((1080 - w) / 2 + 4, y + 6), text, font=f, fill=(0, 0, 0, 150))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(img).text(((1080 - w) / 2, y), text, font=f, fill=color + (alpha,), stroke_width=stroke, stroke_fill=(0, 0, 0, alpha))
    p = os.path.join(WORK, name + ".png"); img.save(p); return p


def render():
    total = check()
    grade = "eq=contrast=1.14:saturation=0.88:gamma=0.97,unsharp=5:5:0.6,noise=alls=5:allf=t"
    segs = []
    for k, (sid, c, a, b, sp, n, _) in enumerate(SHOTS):
        out = os.path.join(WORK, f"s{k:02d}.mp4"); segs.append(out)
        N = n * 2  # frames at 60 fps
        src = os.path.join(RAW, CLIP[c])
        if sp == 0:
            vf = (f"loop=loop={N}:size=1:start=0,setpts=N/{OFPS}/TB,scale=1080:1920,"
                  f"zoompan=z='1+0.18*on/{N}':d=1:x='iw/2-iw/zoom/2':y='ih*0.42-ih/zoom/2':s=1080x1920:fps={OFPS}")
            cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{a}", "-i", src, "-frames:v", "1", "-vf", "scale=1080:1920", os.path.join(WORK, "freeze.png")]
            run(cmd)
            cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(OFPS), "-i", os.path.join(WORK, "freeze.png"),
                   "-vf", f"scale=1080:1920,zoompan=z='1+0.18*on/{N}':d=1:x='iw/2-iw/zoom/2':y='ih*0.42-ih/zoom/2':s=1080x1920:fps={OFPS},{grade}"]
        else:
            smooth = NATIVE[c] * sp < OFPS  # needs optical-flow-style interpolation to reach 60 fps
            interp = f"minterpolate=fps={OFPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if smooth else f"fps={OFPS}"
            zoom = "zoompan=z='1+0.35*on/%d':d=1:x='iw*0.5-iw/zoom/2':y='ih*0.45-ih/zoom/2':s=1080x1920:fps=%d," % (N, OFPS) if sid == "4a" else ""
            vf = (f"trim=start={a}:end={b + 0.05},setpts=(PTS-STARTPTS)/{sp},scale=1080:1920,{interp},"
                  f"tpad=stop_mode=clone:stop_duration=1,{zoom}{grade}")
            cmd = ["ffmpeg", "-y", "-v", "error", "-i", src, "-an", "-vf", vf]
        cmd += ["-frames:v", str(N), "-r", str(OFPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-bf", "0", "-pix_fmt", "yuv420p", out]
        print(f"shot {sid:3s} {c} {a:.3f}-{b:.3f} x{sp} -> {n} f"); run(cmd)
    lst = os.path.join(WORK, "list.txt"); open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    base = os.path.join(WORK, "base.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])

    # --- audio: raw bike audio (real-time parts only, J/L cuts), boosted; synthetic impact at each touchdown ---
    sr = 48000; L = total / FPS; mix = np.zeros(int(L * sr) + sr)
    def raw(c, a, b):
        y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a}", "-t", f"{b - a}", "-i", os.path.join(RAW, CLIP[c]),
                                          "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
        return y.astype(float)
    def put(y, t0, gain):
        i = int(t0 * sr); mix[i:i + len(y)] += y[: len(mix) - i] * gain
    t = 0
    for sid, c, a, b, sp, n, _ in SHOTS:
        if sp == 1.0:
            lead = 9 if sid in ("2a",) else 0          # J-cut handled below for 2a (speed 1.5) - none at 1.0
            put(raw(c, a, b), t / FPS, 6.0)
        t += n
    put(raw("d2", 73/30 - 0.3, 73/30), (42 - 9) / FPS, 6.0)   # J-cut: d2 deck chatter 0.3 s before the cut
    put(raw("d2", 112/30, 112/30 + 0.6), 72 / FPS, 6.0)                       # L-cut: d2 landing rattle runs 0.3 s into shot 3
    ti = np.arange(int(0.45 * sr)) / sr
    thump = np.sin(2 * np.pi * (42 + 40 * np.exp(-ti * 18)) * ti) * np.exp(-ti * 7) * 0.8
    thump[: int(0.03 * sr)] += np.random.default_rng(1).normal(0, 0.35, int(0.03 * sr)) * np.linspace(1, 0, int(0.03 * sr))
    for l in LANDINGS: put(thump, l / FPS, 1.0)
    mix = np.tanh(mix * 1.2) * 0.8
    wav = os.path.join(WORK, "audio.wav")
    import soundfile as sf; sf.write(wav, mix[: int(L * sr)], sr)

    # --- overlays ---
    hook = text_png("hook", "WATCH THE LANDING.", 120, 300)
    b404 = text_png("b404", "404", 520, 230, alpha=235, color=(255, 122, 26))
    g404 = text_png("g404", "404", 300, 760, color=(176, 70, 255))
    ins = ["-i", base, "-i", wav, "-loop", "1", "-framerate", str(OFPS), "-i", hook, "-loop", "1", "-framerate", str(OFPS), "-i", b404,
           "-loop", "1", "-framerate", str(OFPS), "-i", g404]
    en = lambda a, b: f"between(t,{(a - 0.25) / FPS:.4f},{(b - 0.25) / FPS:.4f})"
    fc = (f"[0:v][2:v]overlay=0:0:enable='{en(*TEXT[0][1:])}'[v1];"
          f"[v1][3:v]overlay=0:0:enable='{en(*TEXT[1][1:])}'[v2];"
          f"[v2]split[a][b];[b]rgbashift=rh=-18:bh=18,noise=alls=40:allf=t[g];"
          f"[a][g]overlay=0:0:enable='{en(*GLITCH)}'[v3];[v3][4:v]overlay=0:0:enable='{en(*GLITCH)}'[v]")
    final = os.path.join(OUT, "short_01_blueprint_preview.mp4")
    run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
         "-t", f"{total / FPS:.4f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-bf", "0", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    print("done", final, total, "frames @30 =", total / FPS, "s")


if __name__ == "__main__":
    print("timeline frames:", check())
    if "--render" in sys.argv: render()
