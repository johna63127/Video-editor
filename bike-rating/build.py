#!/usr/bin/env python3
"""Bike-rating Short: word-anchored cuts, zooms, captions, rating cards, music mix.

Inputs: uploaded clips/screens (UP), vo.mp3 + words_vo.json (ElevenLabs timings),
music.mp3 / whoosh.mp3 / ding.mp3 (Mixkit). Output: out/bike_rating_short.mp4
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
UP = "/root/.claude/uploads/22b3f56a-48a3-5103-b8e8-5992f7c86b16"
WORK = os.path.join(HERE, "work"); OUT = os.path.join(HERE, "out")
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
FPS = 30
SP = 1.08  # voiceover speed-up

SRC = {
    "c1": f"{UP}/36982aaa-PXL_20261210_223156980.mov",
    "c3": f"{UP}/5424dafa-PXL_20261210_223920471.mov",
    "c4": f"{UP}/543802b6-PXL_20261210_223645223.mov",
    "c5": f"{UP}/5897c2e5-PXL_20261210_223824030.mov",  # 120fps -> slow-mo
    "c6": f"{UP}/654aa3b6-PXL_20261210_224144616.mov",
    "r10": f"{UP}/6662ec28-ScreenRecording_12-11-2026_22-52-50_1.mp4",  # CillianMTB8 bike
    "r11": f"{UP}/da48e412-ScreenRecording_12-11-2026_22-56-58_1.mp4",  # MTBshredder123 bike
    "S1": f"{UP}/debd444f-image.png",  # CillianMTB8 channel
    "S2": f"{UP}/0eb504ab-image.png",  # MTB_dude channel
    "S3": f"{UP}/0aa075d6-image.png",  # MTB shredder123 channel
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)); print(r.stderr[-3000:]); sys.exit(1)

# ---------- words ----------
words = json.load(open(os.path.join(HERE, "words_vo.json")))
words = [[w, s / SP, e / SP] for w, s, e in words]
json.dump(words, open(os.path.join(WORK, "words.json"), "w"))
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())

def W(word, n=1, end=False):
    """time of the n-th occurrence of word (after speed-up)."""
    k = 0
    for w, s, e in words:
        if norm(w) == norm(word):
            k += 1
            if k == n:
                return e if end else s
    raise KeyError(word)

END = words[-1][2] + 0.45

# ---------- segments (anchored on words) ----------
# kind v = video: (src, ss, speed, z0, z1, punch_word or None)
# kind s = still: (img, z0, z1, cx, cy) coords in 923-wide screenshot space
SEG = [
    (0.0,               ("v", "c1", 7.3, 1, 1.00, 1.10, ("tiny", 1))),
    (W("channels"),     ("v", "c6", 1.2, 1, 1.05, 1.15, None)),
    (W("straightup"),   ("v", "c5", 1.25, 0.5, 1.00, 1.08, ("weapon", 1))),
    (W("number", 1),    ("s", "S1", 1.30, 1.50, 461, 470)),
    (W("five"),         ("s", "S1", 1.90, 2.00, 520, 585)),
    (W("green"),        ("v", "r10", 1.3, 1, 1.05, 1.12, None)),
    (W("maxxis"),       ("v", "r10", 2.75, 1, 1.05, 1.15, ("crazy", 1))),
    (W("eight", 2),     ("v", "r10", 5.6, 1, 1.15, 1.25, None)),
    (W("number", 2),    ("s", "S2", 1.30, 1.50, 461, 470)),
    (W("one", 3),       ("s", "S2", 1.90, 2.00, 545, 585)),
    (W("bright"),       ("s", "S2", 2.40, 2.80, 153, 1076)),
    (W("perfect"),      ("v", "c4", 2.3, 1, 1.05, 1.12, ("jump", 1))),
    (W("seven"),        ("s", "S2", 2.80, 2.95, 153, 1076)),
    (W("number", 3),    ("s", "S3", 1.30, 1.45, 461, 470)),
    (W("one", 4),       ("s", "S3", 1.80, 1.90, 480, 600)),
    (W("norco"),        ("v", "r11", 1.0, 1, 1.05, 1.12, None)),
    (W("fox"),          ("v", "r11", 0.0, 1, 1.05, 1.15, ("thirtysix", 1))),
    (W("green", 2),     ("v", "r11", 5.0, 1, 1.05, 1.12, None)),
    (W("that", 2),       ("v", "r11", 2.9, 1, 1.00, 1.10, ("real", 1))),
    (W("nine"),         ("v", "r11", 4.05, 0.15, 1.00, 1.10, None)),
    (W("go"),           ("v", "c3", 0.0, 1, 1.00, 1.10, None)),
    (W("drop"),         ("v", "c6", 0.0, 1, 1.00, 1.12, None)),
]

# screenshot geometry: 1179x2556 actual, reference coords are 923 wide
REF = 1179 / 923; CROP_Y = 166; CROP_H = round(1179 * 16 / 9)  # 2096
BIG = 2160 / 1179

def frames(a, b):
    return round(b * FPS) - round(a * FPS)

seg_files = []
for i, (t0, spec) in enumerate(SEG):
    t1 = SEG[i + 1][0] if i + 1 < len(SEG) else END
    n = frames(t0, t1); dur = n / FPS
    out = os.path.join(WORK, f"seg{i:02d}.mp4"); seg_files.append(out)
    kind = spec[0]
    if kind == "v":
        _, src, ss, speed, z0, z1, punch = spec
        zexpr = f"({z0}+({z1}-{z0})*on/{n})"
        if punch:
            pt = W(*punch) - t0
            if 0 < pt < dur:
                zexpr = f"if(gte(on,{round(pt*FPS)}),{zexpr}*1.12,{zexpr})"
        pre = ""
        if src.startswith("r"):
            pre = "crop=1100:1956:40:200,"  # strip phone UI from screen recordings
        vf = (f"{pre}setpts=(PTS-STARTPTS)/{speed},fps={FPS},tpad=stop_mode=clone:stop_duration=2,"
              f"scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,"
              f"zoompan=z='{zexpr}':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':s=1080x1920:fps={FPS},"
              "eq=saturation=1.22:contrast=1.06,unsharp=5:5:0.5,format=yuv420p")
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(ss), "-i", SRC[src], "-an", "-vf", vf]
    else:
        _, img, z0, z1, cx, cy = spec
        X = cx * REF * BIG; Y = (cy * REF - CROP_Y) * BIG
        zexpr = f"({z0}+({z1}-{z0})*on/{n})"
        vf = (f"crop=1179:{CROP_H}:0:{CROP_Y},scale=2160:3840:flags=lanczos,"
              f"zoompan=z='{zexpr}':d=1:x='max(0,min(iw-iw/zoom,{X:.1f}-iw/zoom/2))':"
              f"y='max(0,min(ih-ih/zoom,{Y:.1f}-ih/zoom/2))':s=1080x1920:fps={FPS},format=yuv420p")
        cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", SRC[img], "-vf", vf]
    cmd += ["-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out]
    print(f"seg{i:02d} {t0:6.2f}-{t1:6.2f} {spec[1]}"); run(cmd)

lst = os.path.join(WORK, "list.txt")
open(lst, "w").write("".join(f"file '{f}'\n" for f in seg_files))
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(WORK, "video.mp4")])

# ---------- ASS: captions, banners, rating cards ----------
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

C_Y = r"\c&H00E1FF&"; C_G = r"\c&H3CFF5A&"; C_O = r"\c&H1E8CFF&"
YEL = "{"+C_Y+"}"; WHT = r"{\c&HFFFFFF&}"; GRN = "{"+C_G+"}"; ORG = "{"+C_O+"}"
HL = {"tiny": YEL, "weapon": YEL, "five": YEL, "crazy": YEL, "maxxis": YEL, "green": GRN,
      "orange": ORG, "hardtail": ORG, "jump": YEL, "norco": YEL, "fluid": YEL, "fox": ORG,
      "36": ORG, "funn": GRN, "real": YEL, "comments": YEL, "subscribe": YEL, "next": YEL, "one": YEL}

# merge display tokens: [display, start, end]
toks = []; i = 0
merges = [(["cillian", "mtb", "eight"], "CILLIANMTB8"), (["mtb", "dude"], "MTB_DUDE"),
          (["mtb", "shredder", "one", "two", "three"], "MTBSHREDDER123")]
while i < len(words):
    hit = False
    for seq, disp in merges:
        if [norm(w[0]) for w in words[i:i + len(seq)]] == seq:
            toks.append([disp, words[i][1], words[i + len(seq) - 1][2], True, "name"]); i += len(seq); hit = True; break
    if hit: continue
    w, s, e = words[i]
    d = w.upper().replace("THIRTY-SIX", "36")
    toks.append([d, s, e, bool(re.search(r"[.,!?]$", w)), None]); i += 1

# rating phrases are shown as big cards, not captions
ratings = [(W("eight", 2), W("ten", 1, True), "8/10", C_G, 2),
           (W("seven"), W("ten", 2, True), "7/10", C_O, 3),
           (W("nine"), W("ten", 3, True), "9.5/10", C_Y, 4)]
def in_rating(t):
    return any(a - 0.01 <= t <= b + 0.01 for a, b, *_ in ratings)

chunks = []; cur = []
for tk in toks:
    if in_rating(tk[1]):
        if cur: chunks.append(cur); cur = []
        continue
    if tk[4] == "name":
        if cur: chunks.append(cur); cur = []
        chunks.append([tk]); continue
    cur.append(tk)
    if len(cur) == 3 or tk[3] or (len(cur) == 2 and len(cur[0][0]) + len(tk[0]) > 13):
        chunks.append(cur); cur = []
if cur: chunks.append(cur)

ev = []
for k, ch in enumerate(chunks):
    s = ch[0][1]; e = ch[-1][2]
    if k + 1 < len(chunks):
        nxt = chunks[k + 1][0][1]
        e = nxt - 0.02 if nxt - e < 0.35 else e + 0.15
    else:
        e += 0.15
    parts = []
    for tk in ch:
        d = re.sub(r"[.,!?]+$", "", tk[0]).replace("...", "")
        key = norm(d)
        col = YEL if tk[4] == "name" else HL.get(key, WHT)
        if key == "one" and not any(norm(t[0]) == "subscriber" for t in ch): col = WHT
        parts.append(col + d)
    txt = " ".join(parts)
    ev.append(f"Dialogue: 1,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\an5\\pos(540,1290)\\fscx82\\fscy82\\t(0,90,\\fscx104\\fscy104)\\t(90,150,\\fscx100\\fscy100)}}{txt}")

def banner(a, b, text, col="&H1E1EE6&"):
    ev.append(f"Dialogue: 2,{ts(a)},{ts(b)},Ban,,0,0,0,,{{\\an5\\pos(540,300)\\3c{col}\\fscx70\\fscy70\\t(0,120,\\fscx100\\fscy100)}}{text}")

banner(0, W("number", 1) - 0.02, "RATING TINY CHANNELS' BIKES")
banner(W("number", 1), W("number", 2) - 0.02, "#1  @COD-Mtb8")
banner(W("number", 2), W("number", 3) - 0.02, "#2  @MTBBro-j1f")
banner(W("number", 3), W("go") - 0.02, "#3  @MTBshredder123")
banner(W("go"), END, "COMMENT YOUR BIKE", "&H00B4FF&")
ev.append(f"Dialogue: 2,{ts(W('drop'))},{ts(END)},Arrow,,0,0,0,,{{\\an5\\pos(540,1560)\\t(0,300,\\frx0)}}▼ ▼ ▼")

for a, b, txt, col, sec_next in ratings:
    e = b + 0.06  # leave before the next section cuts in
    ev.append(f"Dialogue: 3,{ts(a)},{ts(e)},Rate,,0,0,0,,{{\\an5\\pos(540,880){col}\\fscx0\\fscy0\\frz-8"
              f"\\t(0,140,\\fscx125\\fscy125\\frz4)\\t(140,260,\\fscx100\\fscy100\\frz-3)}}{txt}")
    ev.append(f"Dialogue: 3,{ts(a)},{ts(e)},Small,,0,0,0,,{{\\an5\\pos(540,660)\\alpha&HFF&\\t(60,200,\\alpha&H00&)}}MY RATING")

ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Anton,118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,9,5,5,40,40,0,1
Style: Ban,Anton,88,&H00FFFFFF,&H00FFFFFF,&H001E1EE6,&H00000000,0,0,0,0,100,100,1,0,3,16,0,5,40,40,0,1
Style: Rate,Anton,300,&H0000E1FF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,2,0,1,16,8,5,40,40,0,1
Style: Small,Anton,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,3,0,1,7,4,5,40,40,0,1
Style: Arrow,DejaVu Sans,110,&H0000E1FF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,7,4,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
assf = os.path.join(WORK, "captions.ass"); open(assf, "w").write(ass)

# ---------- audio ----------
whoosh_t = [W("number", k) - 0.18 for k in (1, 2, 3)] + [W("go") - 0.18, W("channels") - 0.12, W("straightup") - 0.12]
ding_t = [r[0] for r in ratings]
ins = ["-i", os.path.join(HERE, "vo.mp3"), "-i", os.path.join(HERE, "music.mp3")]
fc = [f"[0:a]atempo={SP},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,asplit=2[vo][sc]",
      f"[1:a]atrim=0:{END + 0.1},asetpts=PTS-STARTPTS,volume=0.30,afade=t=out:st={END - 1.0}:d=1.0,aresample=48000[mu]",
      "[mu][sc]sidechaincompress=threshold=0.04:ratio=6:attack=15:release=250[mud]"]
mix = ["[vo]", "[mud]"]; idx = 2
for k, t in enumerate(whoosh_t):
    ins += ["-i", os.path.join(HERE, "whoosh.mp3")]
    fc.append(f"[{idx}:a]volume=0.55,adelay={int(max(0, t) * 1000)}:all=1,aresample=48000[w{k}]"); mix.append(f"[w{k}]"); idx += 1
for k, t in enumerate(ding_t):
    ins += ["-i", os.path.join(HERE, "ding.mp3")]
    fc.append(f"[{idx}:a]atrim=0:1.5,volume=0.35,adelay={int(t * 1000)}:all=1,aresample=48000[d{k}]"); mix.append(f"[d{k}]"); idx += 1
fc.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=longest,alimiter=limit=0.93,atrim=0:{END}[aout]")
run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", "[aout]", "-c:a", "pcm_s16le", os.path.join(WORK, "audio.wav")])

final = os.path.join(OUT, "bike_rating_short.mp4")
run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(WORK, "video.mp4"), "-i", os.path.join(WORK, "audio.wav"),
     "-vf", f"ass={assf}:fontsdir={os.path.expanduser('~/.fonts')}", "-map", "0:v", "-map", "1:a",
     "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
     "-shortest", "-movflags", "+faststart", final])
print("done", final, END)
