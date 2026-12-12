#!/usr/bin/env python3
"""Rating your bikes pt. 4 -- 404.carvon style, v12.

Song: the full "All That She Wants (Hoodtrap)" Short the user sent (song_full_src.wav),
played once, untouched, from its first sound (0.35 s) to its natural end (17.95 s).
Every cut and every text change sits on a measured hit of the song:
  intro bar lines 0.97 / 3.64, then the chops 6.31 (drop), 7.31, 8.31, 9.64, 10.64,
  11.64, 13.64, 14.98, 15.98, 16.98 (source seconds).
Riding shots are only the clean deck drop (three camera angles) -- no jump clips.
Output: out/rating_your_bikes_pt4_v12.mp4
"""
import os, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
UP = "/root/.claude/uploads/22b3f56a-48a3-5103-b8e8-5992f7c86b16"
WORK = os.path.join(HERE, "work_v12"); OUT = os.path.join(HERE, "out")
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
FPS = 30

SRC = {
    "d1": f"{UP}/5897c2e5-PXL_20261210_223824030.mov",   # deck drop, close side angle
    "d2": f"{UP}/5424dafa-PXL_20261210_223920471.mov",   # deck drop, second angle
    "d3": f"{UP}/543802b6-PXL_20261210_223645223.mov",   # deck drop, rear angle
    "r10": f"{UP}/6662ec28-ScreenRecording_12-11-2026_22-52-50_1.mp4",   # CillianMTB8 bike
    "r11": f"{UP}/da48e412-ScreenRecording_12-11-2026_22-56-58_1.mp4",   # MTBshredder123 bike
    "dude": f"{UP}/0eb504ab-image.png",                                   # MTB_dude channel page
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)); print(r.stderr[-3000:]); sys.exit(1)

# ---------- song + hit grid (source seconds) ----------
# True attack time of each hit (raw waveform envelope, half-rise point), keyed by beat-grid time.
HIT = {0.395: 0.369, 7.307: 7.295, 1.637: 1.613, 2.304: 2.290, 3.638: 3.622, 4.639: 4.621, 6.306: 6.295, 8.307: 8.296,
       9.641: 9.628, 10.641: 10.628, 11.642: 11.629, 12.643: 12.629, 13.643: 13.629, 14.977: 14.962,
       15.977: 15.962, 16.978: 16.962}
S0, S1 = 0.362, 17.95            # whole song: from the first sung note (attack 0.369) to its natural end
END = S1 - S0
H = lambda x: HIT.get(x, x) - S0   # grid time -> output time of that hit

# ---------- shots ----------
# v: (src, ss, speed, z0, z1)      p: (z0, z1, cx, cy)  -> MTB_dude photo, cx/cy in crop px
SH = [  # riding hook over the sung intro; viewers' bikes from the BEAT DROP; fast cuts (0.3-0.7 s) on drum hits
    (0.0,       "v", "d1", 1.249, 1, 1.00, 1.12),  # hook: deck drop, landing (d1 2.50) on the 1.613 note
    (H(2.304),  "v", "d3", 2.95, 1, 1.00, 1.08),   # hook: same drop, rear angle
    (H(3.638),  "v", "d2", 3.00, 1, 1.00, 1.08),   # hook: same drop, second angle
    (H(4.639),  "v", "d1", 2.00, 0.5, 1.06, 1.16), # hook: slow-mo landing, rides out through the pause before the drop
    # --- CillianMTB8 (r10 photos: full 1.6-2.83 & 3.66-5.675, fork 2.83-3.66 & 5.675-6.72) ---
    # cut times = attacks measured in the hi-hat band (>2.5 kHz) where the hit sits under the vocal chop
    (H(6.306),  "v", "r10", 3.70, 1, 1.00, 1.08),             # BEAT DROP / "All that she wants" #1 -> 8/10, full bike (1 s)
    (H(7.307),  "v", "r10", 2.85, 1, 1.00, 1.04),             # fork
    (H(7.628),  "v", "r10", 4.75, 1, 1.55, 1.62, 0.35, 0.28), # headtube logo
    (H(8.307),  "v", "r10", 5.70, 1, 1.50, 1.58, 0.55, 0.72), # Fox logo
    (H(8.988),  "v", "r10", 5.00, 1, 1.55, 1.62, 0.78, 0.45), # rear shock
    (H(9.641),  "v", "r10", 2.00, 1, 1.00, 1.08),             # full bike again
    (H(10.295), "v", "r10", 3.00, 1, 1.50, 1.58, 0.30, 0.75), # Maxxis tire
    # --- MTB_dude (photo) ---
    (H(10.641), "p", 1.35, 1.42, 150, 200),        # cockpit
    (H(11.295), "p", 1.30, 1.36, 110, 400),        # fork / front wheel
    (H(11.642), "p", 1.00, 1.12, 146, 260),        # "All that she wants" #2 -> 7/10, whole bike punch-in
    (H(12.643), "p", 1.60, 1.66, 205, 390),        # downtube lettering
    (H(12.962), "p", 1.50, 1.56, 100, 240),        # grip / bars
    (H(13.643), "p", 1.05, 1.12, 146, 260),        # whole bike
    (H(14.309), "p", 1.40, 1.46, 130, 330),        # fork crown / tire
    # --- MTB shredder123 (r11 video: hard cuts at 0.898 and 2.23, play icon until ~0.15) ---
    (H(14.977), "v", "r11", 1.00, 1, 1.00, 1.06),  # Norco downtube (1.00-1.67)
    (H(15.629), "v", "r11", 1.75, 1, 1.00, 1.06),  # (1.75-2.08)
    (H(15.977), "v", "r11", 0.20, 0.68, 1.00, 1.06),# Fox 36 (0.20-0.88) through the break before the last chop (no hit to cut on)
    (H(16.978), "v", "r11", 4.05, 0.2, 1.00, 1.10),# "All that she wants" #3 -> 9.5/10, full bike, to the end of the song
]
DUDE_CROP = (40, 1110, 292, 519)   # x, y, w, h  (9:16)

F = lambda x: math.ceil(x * FPS - 0.05)            # first frame at/after time x (never before the hit)
frames = lambda a, c: F(c) - F(a)
seg_files = []
for i, sh in enumerate(SH):
    t0 = sh[0]; t1 = SH[i + 1][0] if i + 1 < len(SH) else END
    n = frames(t0, t1); out = os.path.join(WORK, f"seg{i:02d}.mp4"); seg_files.append(out)
    grade = "eq=saturation=1.15:contrast=1.06:gamma=0.98,unsharp=5:5:0.5,format=yuv420p"
    if sh[1] == "v":
        _, _, src, ss, speed, z0, z1, *fxy = sh
        fx, fy = fxy if fxy else (0.5, 0.5)
        z = f"({z0}+({z1}-{z0})*on/{n})"
        pre = "crop=1100:1956:40:200," if src.startswith("r") else ""
        vf = (f"{pre}setpts=(PTS-STARTPTS)/{speed},fps={FPS},tpad=stop_mode=clone:stop_duration=2,"
              "scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,"
              f"zoompan=z='{z}':d=1:x='(iw-iw/zoom)*{fx}':y='(ih-ih/zoom)*{fy}':s=1080x1920:fps={FPS},{grade}")
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(ss), "-i", SRC[src], "-an", "-vf", vf]
    else:
        _, _, z0, z1, cx, cy = sh
        x, y, w, h = DUDE_CROP; k = 2160 / w
        X, Y = cx * k, cy * k
        z = f"({z0}+({z1}-{z0})*on/{n})"
        vf = (f"crop={w}:{h}:{x}:{y},scale=2160:3840:flags=lanczos,unsharp=7:7:0.8,"
              f"zoompan=z='{z}':d=1:x='max(0,min(iw-iw/zoom,{X:.1f}-iw/zoom/2))':"
              f"y='max(0,min(ih-ih/zoom,{Y:.1f}-ih/zoom/2))':s=1080x1920:fps={FPS},{grade}")
        cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", SRC["dude"], "-vf", vf]
    cmd += ["-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-bf", "0", out]
    print(f"seg{i:02d} {t0:6.3f}-{t1:6.3f} {sh[2]}"); run(cmd)

lst = os.path.join(WORK, "list.txt")
open(lst, "w").write("".join(f"file '{f}'\n" for f in seg_files))
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(WORK, "video.mp4")])

# ---------- TikTok-style text cards (PIL, emoji inline) ----------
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
    asc, desc = f.getmetrics(); H = asc + desc + 2 * stroke
    parts = []
    for kind, val in runs:
        if kind == "t":
            w = int(f.getlength(val)) + 2 * stroke
            im = Image.new("RGBA", (w, H), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((stroke, stroke), val, font=f, fill="white", stroke_width=stroke, stroke_fill=(0, 0, 0, 190))
        else:
            e = emoji_img(val, size); im = Image.new("RGBA", (e.width + 6, H), (0, 0, 0, 0))
            im.alpha_composite(e, (3, max(0, (H - e.height) // 2 + size // 12)))
        parts.append(im)
    W = sum(p.width for p in parts); out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); x = 0
    for p in parts: out.alpha_composite(p, (x, 0)); x += p.width
    return out

def card(name, lines, cy=700):
    ims = [line_img(*l) for l in lines]; gap = 6
    total = sum(i.height for i in ims) + gap * (len(ims) - 1)
    canvas = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); y = cy - total // 2
    for im in ims:
        canvas.alpha_composite(im, ((1080 - im.width) // 2, y)); y += im.height + gap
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
    (0.0, H(6.306), card("hook", [("Rating your bikes pt. 4 \U0001F525", 82, "Bold")], cy=330)),
    (H(6.306), H(10.641), card("b1c", bike("CillianMTB8", "@COD-Mtb8", "8/10", "Clean colorway fr \U0001F525"))),
    (H(10.641), H(11.642), card("b2a", bike("MTB_dude", "@MTBBro-j1f"))),
    (H(11.642), H(14.977), card("b2c", bike("MTB_dude", "@MTBBro-j1f", "7/10", "Orange hardtail goes hard"))),
    (H(14.977), H(15.977), card("b3a", bike("MTB shredder123", "@MTBshredder123"))),
    (H(15.977), H(16.978), card("b3b", bike("MTB shredder123", "@MTBshredder123", None, "Norco Fluid w/ Fox 36s"))),
    (H(16.978), END + 1, card("b3c", bike("MTB shredder123", "@MTBshredder123", "9.5/10", "Absolute weapon \U0001F979"))),
]

# ---------- song: full, untouched ----------
run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(HERE, "song_full_src.wav"), "-af",
     f"atrim={S0}:{S1},asetpts=PTS-STARTPTS,afade=t=in:d=0.003,afade=t=out:st={END - 0.12:.3f}:d=0.12,"
     "loudnorm=I=-14.5:TP=-3:LRA=11,aresample=48000,alimiter=limit=0.66:level=false",
     "-c:a", "pcm_s16le", os.path.join(WORK, "audio.wav")])

# ---------- final ----------
ins = ["-i", os.path.join(WORK, "video.mp4"), "-i", os.path.join(WORK, "audio.wav")]
fc = []; last = "0:v"
for k, (a, c, png) in enumerate(TXT):
    ins += ["-loop", "1", "-framerate", str(FPS), "-i", png]   # same 30 fps clock as the video
    fc.append(f"[{last}][{k + 2}:v]overlay=0:0:enable='between(t,{(F(a) - 0.5) / FPS:.4f},{(F(c) - 0.5) / FPS:.4f})'[o{k}]"); last = f"o{k}"
final = os.path.join(OUT, "rating_your_bikes_pt4_v12.mp4")
run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "1:a",
     "-t", f"{END:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-bf", "0", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
print("done", final, round(END, 3))
