#!/usr/bin/env python3
"""Rating your bikes pt. 4 -- 404.carvon style, v4.

One straight pass of the song (no loop). Every cut / text change sits on the song's
beat grid: 8th-note tick G = 0.3335 s, bar = 8 ticks = 2.668 s, drop accents 3-3-2
(bar start, +3 ticks, +6 ticks). Song starts at 1.125 s (a bar line), so the drop
(6.46 s) lands exactly on bar 2.

Text = TikTok Sans, white with soft dark shadow, sentence case, emoji inline --
the same look as the channel's earlier rating Shorts ("@FlynnMTB-rides 7.8/10 ...").
Output: out/rating_your_bikes_pt4_v4.mp4
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
UP = "/root/.claude/uploads/22b3f56a-48a3-5103-b8e8-5992f7c86b16"
WORK = os.path.join(HERE, "work_v4"); OUT = os.path.join(HERE, "out")
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
FPS = 30

SRC = {
    "c1": f"{UP}/36982aaa-PXL_20261210_223156980.mov",
    "c6": f"{UP}/654aa3b6-PXL_20261210_224144616.mov",
    "r10": f"{UP}/6662ec28-ScreenRecording_12-11-2026_22-52-50_1.mp4",   # CillianMTB8 bike
    "r11": f"{UP}/da48e412-ScreenRecording_12-11-2026_22-56-58_1.mp4",   # MTBshredder123 bike
    "dude": f"{UP}/0eb504ab-image.png",                                   # MTB_dude channel page
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)); print(r.stderr[-3000:]); sys.exit(1)

# ---------- beat grid ----------
SONG_A, SONG_B = 1.125, 14.79
G = 0.3335; BAR = 8 * G
END = SONG_B - SONG_A                     # 13.665
b = lambda bar, tick=0: bar * BAR + tick * G

# ---------- shots ----------
# v: (src, ss, speed, z0, z1)      p: (z0, z1, cx, cy)  -> MTB_dude photo, cx/cy in crop px
SH = [
    (b(0),    "v", "c1", 7.4, 1, 1.00, 1.08),     # hook: my jump
    (b(0, 6), "v", "c6", 1.85, 1, 1.05, 1.10),    # second jump
    (b(1),    "v", "r10", 1.3, 1, 1.00, 1.06),    # #1 full front 3/4
    (b(1, 2), "v", "r10", 2.75, 1, 1.00, 1.06),   # #1 Maxxis / fork
    (b(1, 4), "v", "r10", 3.9, 0.5, 1.00, 1.08),  # #1 hold through the pre-drop gap
    (b(2),    "p", 1.00, 1.05, 146, 260),         # DROP  #2 whole bike
    (b(2, 3), "p", 1.35, 1.42, 150, 200),         # #2 bars / cockpit
    (b(2, 6), "p", 1.20, 1.26, 150, 330),         # #2 fork / wheel
    (b(3),    "v", "r11", 1.0, 1, 1.00, 1.06),    # #3 Norco downtube
    (b(3, 2), "v", "r11", 0.0, 1, 1.00, 1.06),    # #3 Fox 36
    (b(3, 5), "v", "r11", 5.1, 1, 1.00, 1.06),    # #3 Funn bars
    (b(4),    "v", "r11", 4.05, 0.2, 1.00, 1.08), # #3 full bike, 9.5/10 on the big hit
    (b(4, 6) - 0.05, "v", "c6", 1.45, 1, 1.00, 1.06),     # outro jump
]
# MTB_dude bike: crop of his Short thumbnail on the channel page, clear of the "of his" / "26 views" UI
DUDE_CROP = (40, 1110, 292, 519)   # x, y, w, h  (9:16)

frames = lambda a, c: round(c * FPS) - round(a * FPS)
seg_files = []
for i, sh in enumerate(SH):
    t0 = sh[0]; t1 = SH[i + 1][0] if i + 1 < len(SH) else END
    n = frames(t0, t1); out = os.path.join(WORK, f"seg{i:02d}.mp4"); seg_files.append(out)
    grade = "eq=saturation=1.15:contrast=1.06:gamma=0.98,unsharp=5:5:0.5,format=yuv420p"
    if sh[1] == "v":
        _, _, src, ss, speed, z0, z1 = sh
        z = f"({z0}+({z1}-{z0})*on/{n})"
        pre = "crop=1100:1956:40:200," if src.startswith("r") else ""
        vf = (f"{pre}setpts=(PTS-STARTPTS)/{speed},fps={FPS},tpad=stop_mode=clone:stop_duration=2,"
              "scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,"
              f"zoompan=z='{z}':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':s=1080x1920:fps={FPS},{grade}")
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
    cmd += ["-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out]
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
    """lines: [(text, size, weight)] stacked & centered around y=cy, soft shadow like IG/TikTok text."""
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

TXT = [  # (start, end, png)
    (b(0), b(1), card("hook", [("Rating your bikes pt. 4 \U0001F525", 82, "Bold")], cy=640)),
    (b(1), b(1, 2), card("b1a", bike("CillianMTB8", "@COD-Mtb8"))),
    (b(1, 2), b(1, 4), card("b1b", bike("CillianMTB8", "@COD-Mtb8", "8/10"))),
    (b(1, 4), b(2), card("b1c", bike("CillianMTB8", "@COD-Mtb8", "8/10", "Clean colorway fr \U0001F525"))),
    (b(2), b(2, 3), card("b2a", bike("MTB_dude", "@MTBBro-j1f"))),
    (b(2, 3), b(2, 6), card("b2b", bike("MTB_dude", "@MTBBro-j1f", "7/10"))),
    (b(2, 6), b(3), card("b2c", bike("MTB_dude", "@MTBBro-j1f", "7/10", "Orange hardtail goes hard"))),
    (b(3), b(3, 2), card("b3a", bike("MTB shredder123", "@MTBshredder123"))),
    (b(3, 2), b(4), card("b3b", bike("MTB shredder123", "@MTBshredder123", None, "Norco Fluid w/ Fox 36s"))),
    (b(4), b(4, 6) - 0.05, card("b3c", bike("MTB shredder123", "@MTBshredder123", "9.5/10", "Absolute weapon \U0001F979"))),
    (b(4, 6) - 0.05, END + 1, card("outro", [("Drop your bike in the", 70, "Bold"), ("comments \U0001F447", 70, "Bold")], cy=700)),
]

# ---------- song: one straight pass ----------
run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(HERE, "song_src.wav"), "-af",
     f"atrim={SONG_A}:{SONG_B},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={END - 0.08}:d=0.08,"
     "loudnorm=I=-14.5:TP=-3:LRA=11,aresample=48000,alimiter=limit=0.66:level=false",
     "-c:a", "pcm_s16le", os.path.join(WORK, "audio.wav")])

# ---------- final ----------
ins = ["-i", os.path.join(WORK, "video.mp4"), "-i", os.path.join(WORK, "audio.wav")]
fc = []; last = "0:v"
for k, (a, c, png) in enumerate(TXT):
    ins += ["-loop", "1", "-i", png]
    fc.append(f"[{last}][{k + 2}:v]overlay=0:0:enable='between(t,{a:.3f},{c - 0.001:.3f})'[o{k}]"); last = f"o{k}"
final = os.path.join(OUT, "rating_your_bikes_pt4_v4.mp4")
run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "1:a",
     "-t", f"{END:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
print("done", final, round(END, 3))
