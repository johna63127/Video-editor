#!/usr/bin/env python3
"""Rating your bikes pt. 4 -- 404.carvon style, v5.

Fixes from v4:
  * Audio: the screen-recorded song plays one ~1 s vocal chop 7 times in a row
    (chop A x3 at 6.45/7.45/8.46 s, chop B x4 at 9.79/10.79/11.79/12.79 s). v5 keeps the
    intro build, plays chop A once, the bar-line transition, chop B once, then the ending:
    no section is heard twice. Splices sit just before onsets with 10 ms crossfades, and
    B -> ending is seamless because B1 and B4 are sample-identical.
  * Clips: no more jump clips where the landing is cased. Hook and outro are the clean
    deck drop (two camera angles); every cut still lands on the beat.
Output: out/rating_your_bikes_pt4_v5.mp4
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
UP = "/root/.claude/uploads/22b3f56a-48a3-5103-b8e8-5992f7c86b16"
WORK = os.path.join(HERE, "work_v5"); OUT = os.path.join(HERE, "out")
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
FPS = 30

SRC = {
    "d1": f"{UP}/5897c2e5-PXL_20261210_223824030.mov",   # deck drop, close side angle
    "d2": f"{UP}/5424dafa-PXL_20261210_223920471.mov",   # deck drop, second angle
    "r10": f"{UP}/6662ec28-ScreenRecording_12-11-2026_22-52-50_1.mp4",   # CillianMTB8 bike
    "r11": f"{UP}/da48e412-ScreenRecording_12-11-2026_22-56-58_1.mp4",   # MTBshredder123 bike
    "dude": f"{UP}/0eb504ab-image.png",                                   # MTB_dude channel page
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)); print(r.stderr[-3000:]); sys.exit(1)

# ---------- song edit (source seconds) ----------
XF = 0.01
PIECES = [            # (src start, src end) -- each starts XF before its onset
    (1.125, 6.449),   # intro build (bar 0 .. drop)
    (6.439, 7.439),   # chop A, once
    (9.119, 9.782),   # transition (bar line 9.129) up to chop B
    (9.772, 10.782),  # chop B, once
    (13.772, 14.790), # ending (B4 == B1, so this joins seamlessly)
]
starts = [0.0]
for a, c in PIECES[:-1]:
    starts.append(starts[-1] + (c - a) - XF)
END = starts[-1] + (PIECES[-1][1] - PIECES[-1][0])          # 8.975
INTRO = PIECES[0][1] - PIECES[0][0]                          # 5.324 = 16 ticks
T = INTRO / 16                                               # tick in the intro
DROP = starts[1] + XF                                        # chop A onset
GAP = starts[2] + 0.01                                       # bar line after A
BHIT = starts[3] + 0.015                                     # chop B onset
TAIL = starts[4] + 0.016                                     # ending onset
t = lambda k: k * T

# ---------- shots ----------
# v: (src, ss, speed, z0, z1)      p: (z0, z1, cx, cy)  -> MTB_dude photo, cx/cy in crop px
SH = [
    (0.0,        "v", "d1", 1.17, 1, 1.00, 1.10),   # hook: deck drop, lands ~1.33 s (tick 4)
    (t(5),       "v", "r10", 1.3, 1, 1.00, 1.06),   # #1 full front 3/4
    (t(7),       "v", "r10", 2.75, 1, 1.00, 1.06),  # #1 Maxxis / fork, 8/10
    (t(10),      "p", 1.00, 1.05, 146, 260),        # #2 whole bike
    (t(12),      "p", 1.35, 1.42, 150, 200),        # #2 cockpit, 7/10 (onset 4.00)
    (DROP,       "v", "r11", 1.0, 1, 1.00, 1.06),   # DROP  #3 Norco downtube
    (GAP,        "v", "r11", 0.0, 1, 1.00, 1.06),   # #3 Fox 36
    (BHIT,       "v", "r11", 4.05, 0.2, 1.00, 1.08),# #3 full bike, 9.5/10 on chop B
    (TAIL,       "v", "d2", 3.0, 1, 1.00, 1.06),    # outro: same drop, second angle
]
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
    (0.0, t(5), card("hook", [("Rating your bikes pt. 4 \U0001F525", 82, "Bold")], cy=330)),
    (t(5), t(7), card("b1a", bike("CillianMTB8", "@COD-Mtb8"))),
    (t(7), t(8), card("b1b", bike("CillianMTB8", "@COD-Mtb8", "8/10"))),
    (t(8), t(10), card("b1c", bike("CillianMTB8", "@COD-Mtb8", "8/10", "Clean colorway fr \U0001F525"))),
    (t(10), t(12), card("b2a", bike("MTB_dude", "@MTBBro-j1f"))),
    (t(12), 4.296, card("b2b", bike("MTB_dude", "@MTBBro-j1f", "7/10"))),
    (4.296, DROP, card("b2c", bike("MTB_dude", "@MTBBro-j1f", "7/10", "Orange hardtail goes hard"))),
    (DROP, GAP, card("b3a", bike("MTB shredder123", "@MTBshredder123"))),
    (GAP, BHIT, card("b3b", bike("MTB shredder123", "@MTBshredder123", None, "Norco Fluid w/ Fox 36s"))),
    (BHIT, TAIL, card("b3c", bike("MTB shredder123", "@MTBshredder123", "9.5/10", "Absolute weapon \U0001F979"))),
    (TAIL, END + 1, card("outro", [("Drop your bike in the", 70, "Bold"), ("comments \U0001F447", 70, "Bold")], cy=700)),
]

# ---------- song: each part once ----------
fc = []
for i, (a, c) in enumerate(PIECES):
    fc.append(f"[0:a]atrim={a}:{c},asetpts=PTS-STARTPTS[p{i}]")
last = "p0"
for i in range(1, len(PIECES)):
    fc.append(f"[{last}][p{i}]acrossfade=d={XF}:c1=tri:c2=tri[x{i}]"); last = f"x{i}"
fc.append(f"[{last}]afade=t=in:d=0.015,afade=t=out:st={END - 0.08:.3f}:d=0.08,"
          "loudnorm=I=-14.5:TP=-3:LRA=11,aresample=48000,alimiter=limit=0.66:level=false[aout]")
run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(HERE, "song_src.wav"), "-filter_complex", ";".join(fc),
     "-map", "[aout]", "-c:a", "pcm_s16le", os.path.join(WORK, "audio.wav")])

# ---------- final ----------
ins = ["-i", os.path.join(WORK, "video.mp4"), "-i", os.path.join(WORK, "audio.wav")]
fc = []; last = "0:v"
for k, (a, c, png) in enumerate(TXT):
    ins += ["-loop", "1", "-i", png]
    fc.append(f"[{last}][{k + 2}:v]overlay=0:0:enable='between(t,{a:.3f},{c - 0.001:.3f})'[o{k}]"); last = f"o{k}"
final = os.path.join(OUT, "rating_your_bikes_pt4_v5.mp4")
run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "1:a",
     "-t", f"{END:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
print("done", final, round(END, 3), "drop", round(DROP, 3), "gap", round(GAP, 3), "B", round(BHIT, 3), "tail", round(TAIL, 3))
