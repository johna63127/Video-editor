#!/usr/bin/env python3
"""Rating your bikes pt. 5 -- same 404.carvon style as pt. 4 (TikTok Sans cards, beat-locked cuts).

Song: A-Wall "Loverboy", taken from the screen recording the user sent (loverboy_src.wav).
The recording seeks back 10 s at 0.80-0.91 s; the song is used from just after the seek
(0.93 s) to the end of the recording (21.24 s), untouched.
  0.93-6.75   ambient sung intro ("thank you / yeah you can call me lover boy") -> slow-mo deck drop, ride to the ramp
  6.75, 7.25  two big hits, then a 0.4 s silence  -> ramp takeoff on the first hit, slow-mo air through the silence
  7.745       BEAT DROP -> viewers' bikes start; hits every 0.5 s from here
  9.745 / 13.745 / 17.745  vocal phrase starts ("They say I throw..." / "And you can be..." / "I'll pick you up...")
              -> one rating lands on each
Output: out/rating_your_bikes_pt5.mp4
"""
import os, subprocess, sys, math
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
UP = "/root/.claude/uploads/73a4579d-7127-52d8-b098-2a9b8fba3c4d"
WORK = os.path.join(HERE, "work"); OUT = os.path.join(HERE, "out")
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
FPS = 30
VER = sys.argv[1] if len(sys.argv) > 1 else ""

SRC = {
    "dk":  f"{UP}/e55a09c2-PXL_20261210_223920471.mov",          # deck drop (landing at 3.70 s)
    "sb":  f"{UP}/2306508b-ScreenRecording_12-14-2026_18-43-47_1.mp4",  # B2_User Silverback (cuts 2.928, 6.957)
    "s73": f"{UP}/9fc3022e-ScreenRecording_12-14-2026_18-40-22_1.mp4",  # 73-Ryder Super73 (cuts 2.447 3.612 4.810 5.742 6.922 7.953; play icon 1.13-1.72)
    "eb":  f"{UP}/e0a5d243-ScreenRecording_12-14-2026_18-45-21_1.mp4",  # Miniva4g e-dirt bike (cuts 0.682 2.213 4.310 6.540 8.720 10.650)
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)); print(r.stderr[-3000:]); sys.exit(1)

# ---------- song + measured hit attacks ----------
SONG = os.path.join(HERE, "loverboy_src.wav")
y, sr = sf.read(SONG)
if y.ndim > 1: y = y.mean(1)
def attack(t, win=0.05):
    """Half-rise point of the hit nearest grid time t (raw 2 ms envelope)."""
    h = int(sr * 0.002); a = int((t - win) * sr); b = int((t + win) * sr)
    seg = y[a:b]; n = len(seg) // h
    e = np.sqrt((seg[:n * h].reshape(n, h) ** 2).mean(1))
    pk = int(np.argmax(e)); lo = e[:max(1, pk)].min(); half = lo + (e[pk] - lo) / 2
    i = int(np.argmax(e[:pk + 1] >= half))
    return (a + i * h) / sr

S0, S1 = 0.93, 21.24
END = S1 - S0
_hits = {}
def H(t):
    """Grid time (source s) -> output time of the measured attack."""
    if t not in _hits: _hits[t] = attack(t)
    return _hits[t] - S0

# ---------- shots ----------
# (t_out, src, ss, speed, z0, z1, fx, fy)
SH = [
    # --- hook: deck drop, then the ramp jump; takeoff on the first big hit, air in slow-mo to the beat drop ---
    # (t_out, src, ss, speed, z0, z1, cx0, cy0, cx1, cy1)  -> zoom window centred on the rider (fractions of frame)
    (0.0,         "dk", 0.080, 0.777, 1.00, 1.08, .5, .5),    # slow-mo approach, deck drop, landing (3.70) at the cut
    (4.686,       "dk", 3.820, 1.0,   1.55, 1.90, .33, .60, .47, .55),  # wide: rider rolls up to the ramp (tracked punch-in)
    (H(6.75),     "dk", 4.900, 0.6,   2.00, 2.15, .47, .55, .46, .47),  # TAKEOFF on the big hit, slow-mo
    (H(7.25),     "dk", 5.196, 0.4,   2.40, 2.50, .46, .47, .45, .44),  # punch in: air, slower, through the silence
    # --- B2_User / Silverback (2 bars): name on the drop, rating on "They say I throw my heart around" ---
    (H(7.745),    "sb", 3.00,  1, 1.00, 1.08, .5, .5),       # BEAT DROP: front 3/4 by the tree
    (H(8.745),    "sb", 7.00,  1, 1.00, 1.05, .5, .5),       # drive side
    (H(9.245),    "sb", 4.20,  1, 1.70, 1.78, .80, .12),     # red grips / bars
    (H(9.745),    "sb", 7.60,  1, 1.00, 1.08, .5, .5),       # RATING 7.5/10 - full bike
    (H(10.745),   "sb", 5.40,  1, 1.55, 1.62, .25, .80),     # fork / front wheel
    (H(11.245),   "sb", 8.70,  1, 1.45, 1.52, .55, .45),     # frame lettering
    # --- 73-Ryder / Super73 ---
    (H(11.745),   "s73", 1.75, 1, 1.00, 1.06, .5, .5),       # full side
    (H(12.245),   "s73", 2.50, 1, 1.00, 1.06, .5, .5),       # front 3/4
    (H(12.745),   "s73", 3.70, 1, 1.00, 1.06, .5, .5),       # bars / headlight
    (H(13.245),   "s73", 7.00, 1, 1.00, 1.06, .5, .5),       # rear wheel, 73 plate
    (H(13.745),   "s73", 7.97, 0.83, 1.00, 1.08, .5, .5),    # RATING 8.5/10 - full side
    (H(14.745),   "s73", 4.86, 1, 1.00, 1.06, .5, .5),       # SUPER73 seat, fat tire
    (H(15.245),   "s73", 5.80, 1, 1.00, 1.06, .5, .5),       # grip close-up
    # --- Miniva4g / electric dirt bike (golden hour) ---
    (H(15.745),   "eb", 6.60,  1, 1.00, 1.06, .5, .5),       # side profile
    (H(16.745),   "eb", 8.80,  1, 1.00, 1.06, .5, .5),       # front 3/4 by the tree
    (H(17.245),   "eb", 2.40,  1, 1.35, 1.42, .5, .95),      # rear 3/4 (cropped under their own caption)
    (H(17.745),   "eb", 4.36,  1, 1.00, 1.12, .5, .5),       # RATING 9/10 - golden hour wide
    (H(18.745),   "eb", 9.30,  1, 1.00, 1.06, .5, .5),       # front 3/4
    (H(19.745),   "eb", 6.95,  1, 1.00, 1.10, .5, .5),       # side profile to the end
]

F = lambda x: math.ceil(x * FPS - 0.05)            # first frame at/after time x (never before the hit)
seg_files = []
for i, (t0, src, ss, speed, z0, z1, *pos) in enumerate(SH):
    t1 = SH[i + 1][0] if i + 1 < len(SH) else END
    n = F(t1) - F(t0); out = os.path.join(WORK, f"seg{i:02d}.mp4"); seg_files.append(out)
    grade = "eq=saturation=1.15:contrast=1.06:gamma=0.98,unsharp=5:5:0.5,format=yuv420p"
    z = f"({z0}+({z1}-{z0})*on/{n})"
    pre = "crop=1100:1956:40:200," if src != "dk" else ""
    if speed < 0.95:   # motion-interpolated slow-mo
        tm = f"setpts=(PTS-STARTPTS)/{speed},minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
    else:
        tm = f"setpts=(PTS-STARTPTS)/{speed},fps={FPS},"
    if len(pos) == 2:          # anchor fractions (as in pt. 4)
        fx, fy = pos; xe, ye = f"(iw-iw/zoom)*{fx}", f"(ih-ih/zoom)*{fy}"
    else:                      # centre on a moving subject: (cx0,cy0) -> (cx1,cy1)
        cx0, cy0, cx1, cy1 = pos
        cx = f"({cx0}+({cx1}-{cx0})*on/{n})"; cy = f"({cy0}+({cy1}-{cy0})*on/{n})"
        xe = f"max(0,min(iw-iw/zoom,{cx}*iw-iw/zoom/2))"; ye = f"max(0,min(ih-ih/zoom,{cy}*ih-ih/zoom/2))"
    vf = (f"{pre}scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{tm}"
          "tpad=stop_mode=clone:stop_duration=2,scale=1620:2880:flags=lanczos,"
          f"zoompan=z='{z}':d=1:x='{xe}':y='{ye}':s=1080x1920:fps={FPS},{grade}")
    need = n / FPS * speed + 0.3
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.3f}", "-t", f"{need:.3f}", "-i", SRC[src], "-an", "-vf", vf,
           "-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-bf", "0", out]
    print(f"seg{i:02d} {t0:6.3f}-{t1:6.3f} {src} ss={ss} x{speed}", flush=True); run(cmd)

lst = os.path.join(WORK, "list.txt")
open(lst, "w").write("".join(f"file '{f}'\n" for f in seg_files))
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(WORK, "video.mp4")])

# ---------- TikTok-style text cards (PIL, emoji inline) -- same look as pt. 4 ----------
TT = os.path.expanduser("~/.fonts/TikTokSans.ttf")
EMO = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
def font(size, weight):
    f = ImageFont.truetype(TT, size); f.set_variation_by_name(weight); return f
def is_emoji(ch): return ord(ch) >= 0x1F000 or 0x2600 <= ord(ch) <= 0x27BF
_emo_cache = {}
def emoji_img(ch, size):
    if (ch, size) not in _emo_cache:
        f = ImageFont.truetype(EMO, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
        im = im.crop(im.getbbox())
        s = int(size * 1.05); _emo_cache[(ch, size)] = im.resize((s, int(s * im.height / im.width)), Image.LANCZOS)
    return _emo_cache[(ch, size)]

def line_img(text, size, weight):
    f = font(size, weight); stroke = max(2, size // 28)
    runs = []; cur = ""
    for ch in text:
        if is_emoji(ch):
            if cur: runs.append(("t", cur)); cur = ""
            runs.append(("e", ch))
        elif ch != "️":
            cur += ch
    if cur: runs.append(("t", cur))
    asc, desc = f.getmetrics(); Hh = asc + desc + 2 * stroke
    parts = []
    for kind, val in runs:
        if kind == "t":
            w = int(f.getlength(val)) + 2 * stroke
            im = Image.new("RGBA", (w, Hh), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((stroke, stroke), val, font=f, fill="white", stroke_width=stroke, stroke_fill=(0, 0, 0, 190))
        else:
            e = emoji_img(val, size); im = Image.new("RGBA", (e.width + 6, Hh), (0, 0, 0, 0))
            im.alpha_composite(e, (3, max(0, (Hh - e.height) // 2 + size // 12)))
        parts.append(im)
    W = sum(p.width for p in parts); out = Image.new("RGBA", (W, Hh), (0, 0, 0, 0)); x = 0
    for p in parts: out.alpha_composite(p, (x, 0)); x += p.width
    return out

def card(name, lines, cy=700):
    ims = [line_img(*l) for l in lines]; gap = 6
    total = sum(i.height for i in ims) + gap * (len(ims) - 1)
    canvas = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); yy = cy - total // 2
    for im in ims:
        canvas.alpha_composite(im, ((1080 - im.width) // 2, yy)); yy += im.height + gap
    a = canvas.split()[3].filter(ImageFilter.GaussianBlur(9))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0)); shadow.putalpha(a.point(lambda v: min(255, int(v * 0.85))))
    final = Image.alpha_composite(shadow, canvas)
    p = os.path.join(WORK, name + ".png"); final.save(p); return p

NAME, HANDLE, SCORE, NOTE = (76, "Bold"), (42, "SemiBold"), (120, "Bold"), (58, "SemiBold")
def bike(name, handle, score=None, note=None):
    L = [(name, *NAME), (handle, *HANDLE)]
    if score: L.append((score, *SCORE))
    if note: L.append((note, *NOTE))
    return L

TXT = [  # (start, end, png) in output seconds
    (0.0, H(7.745), card("hook", [("Rating your bikes pt. 5 \U0001F525", 82, "Bold")], cy=330)),
    (H(7.745), H(9.745), card("b1a", bike("B2_User", "@B2_Quinny"))),
    (H(9.745), H(11.745), card("b1c", bike("B2_User", "@B2_Quinny", "7.5/10", "Red & white combo is clean"))),
    (H(11.745), H(13.745), card("b2a", bike("73-Ryder", "@73-Ryder", None, "Finally did yours \U0001F602"))),
    (H(13.745), H(15.745), card("b2c", bike("73-Ryder", "@73-Ryder", "8.5/10", "All-white Super73 goes hard"))),
    (H(15.745), H(16.745), card("b3a", bike("Miniva4g", "@Miniva4g"))),
    (H(16.745), H(17.745), card("b3b", bike("Miniva4g", "@Miniva4g", None, "Electric dirt bike ⚡"))),
    (H(17.745), END + 1, card("b3c", bike("Miniva4g", "@Miniva4g", "9/10", "Golden hour shots go crazy \U0001F305"))),
]

# ---------- song: untouched ----------
run(["ffmpeg", "-y", "-v", "error", "-i", SONG, "-af",
     f"atrim={S0}:{S1},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st={END - 0.10:.3f}:d=0.10,"
     "loudnorm=I=-14.5:TP=-3:LRA=11,aresample=48000,alimiter=limit=0.66:level=false",
     "-c:a", "pcm_s16le", os.path.join(WORK, "audio.wav")])

# ---------- final ----------
ins = ["-i", os.path.join(WORK, "video.mp4"), "-i", os.path.join(WORK, "audio.wav")]
fc = []; last = "0:v"
for k, (a, c, png) in enumerate(TXT):
    ins += ["-loop", "1", "-framerate", str(FPS), "-i", png]
    fc.append(f"[{last}][{k + 2}:v]overlay=0:0:enable='between(t,{(F(a) - 0.5) / FPS:.4f},{(F(c) - 0.5) / FPS:.4f})'[o{k}]"); last = f"o{k}"
final = os.path.join(OUT, f"rating_your_bikes_pt5{VER}.mp4")
run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "1:a",
     "-t", f"{END:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-bf", "0", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
for t in sorted(_hits): print(f"hit {t:7.3f} -> attack {_hits[t]:.3f} (out {_hits[t] - S0:.3f}, frame {F(_hits[t] - S0)})")
print("done", final, round(END, 3))
