#!/usr/bin/env python3
"""Rating your bikes PART 4 (404.carvon), v3: whole edit fits ONE pass of the song (no loop).

Song: song_src.wav (from the user's screen recording). Layout:
  intro  = song [1.30, 6.46)  (build-up + pre-drop silence)
  3 x loop = song [6.46, 14.43)  (drop section, 24 beats) -> one bike per loop
Every cut sits on a hit measured with librosa onsets (see HITS).
Output: out/rating_your_bikes_pt4.mp4
"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
UP = "/root/.claude/uploads/22b3f56a-48a3-5103-b8e8-5992f7c86b16"
WORK = os.path.join(HERE, "work_v3"); OUT = os.path.join(HERE, "out")
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
FPS = 30

SRC = {
    "c1": f"{UP}/36982aaa-PXL_20261210_223156980.mov",
    "c4": f"{UP}/543802b6-PXL_20261210_223645223.mov",
    "c5": f"{UP}/5897c2e5-PXL_20261210_223824030.mov",  # 120fps -> slow-mo
    "c6": f"{UP}/654aa3b6-PXL_20261210_224144616.mov",
    "r10": f"{UP}/6662ec28-ScreenRecording_12-11-2026_22-52-50_1.mp4",
    "r11": f"{UP}/da48e412-ScreenRecording_12-11-2026_22-56-58_1.mp4",
    "S1": f"{UP}/debd444f-image.png", "S2": f"{UP}/0eb504ab-image.png", "S3": f"{UP}/0aa075d6-image.png",
}

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(cmd)); print(r.stderr[-3000:]); sys.exit(1)

# ---------- song timing (one pass, no loop) ----------
SONG_A, SONG_B = 1.30, 14.78       # skip the dead air at the head of the clip
END = SONG_B - SONG_A              # 13.48 s
# hits in video time (song onset - 1.30): build 0.49 0.82 1.83 2.50 3.16 3.82, silence 4.40-5.16,
# DROP 5.16, 6.15 7.16 8.49 8.81 9.15 9.49 10.16 10.50(big) 11.49(big) 11.83 12.45(big) 12.90 13.24
DROP = 5.16
S1, S2, S3, OUTRO = 1.83, DROP, 8.49, 12.45

# ---------- shot list: (start, kind, ...) ----------
# v: (src, ss, speed, z0, z1)   s: (img, z0, z1, cx, cy) in 923-wide screenshot coords
SH = [
    (0.0,  "v", "c1", 7.6, 1, 1.00, 1.12),                # hook jump
    (S1,   "s", "S1", 1.35, 1.50, 461, 470),              # #1 channel
    (2.50, "v", "r10", 2.75, 1, 1.08, 1.18),              # fork / Maxxis
    (3.16, "v", "r10", 3.9, 1, 1.05, 1.12),               # green + black frame
    (3.82, "v", "r10", 1.3, 0.5, 1.25, 1.38),             # 8/10 hold through the silence
    (S2,   "s", "S2", 1.35, 1.50, 461, 470),              # #2 channel (drop)
    (6.15, "s", "S2", 2.40, 2.65, 153, 1076),             # orange hardtail
    (7.16, "s", "S2", 2.70, 2.90, 153, 1076),             # 7/10
    (S3,   "s", "S3", 1.35, 1.50, 461, 470),              # #3 channel
    (9.15, "v", "r11", 1.0, 1, 1.05, 1.12),               # Norco Fluid
    (9.49, "v", "r11", 0.0, 1, 1.08, 1.15),               # Fox 36
    (10.16, "v", "r11", 5.0, 1, 1.05, 1.10),              # Funn bars
    (10.50, "v", "r11", 4.05, 0.15, 1.00, 1.12),          # 9.5/10 full bike slow-mo
    (OUTRO, "v", "c6", 1.4, 1, 1.00, 1.10),               # jump + CTA
]

REF = 1179 / 923; CROP_Y = 166; CROP_H = round(1179 * 16 / 9); BIG = 2160 / 1179
frames = lambda a, c: round(c * FPS) - round(a * FPS)

seg_files = []
for i, sh in enumerate(SH):
    t0 = sh[0]; t1 = SH[i + 1][0] if i + 1 < len(SH) else END
    n = frames(t0, t1); out = os.path.join(WORK, f"seg{i:02d}.mp4"); seg_files.append(out)
    if sh[1] == "v":
        _, _, src, ss, speed, z0, z1 = sh
        z = f"({z0}+({z1}-{z0})*on/{n})"
        pre = "crop=1100:1956:40:200," if src.startswith("r") else ""
        vf = (f"{pre}setpts=(PTS-STARTPTS)/{speed},fps={FPS},tpad=stop_mode=clone:stop_duration=2,"
              "scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,"
              f"zoompan=z='{z}':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':s=1080x1920:fps={FPS},"
              "eq=saturation=1.2:contrast=1.08:gamma=0.97,unsharp=5:5:0.6,format=yuv420p")
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(ss), "-i", SRC[src], "-an", "-vf", vf]
    else:
        _, _, img, z0, z1, cx, cy = sh
        X = cx * REF * BIG; Y = (cy * REF - CROP_Y) * BIG
        z = f"({z0}+({z1}-{z0})*on/{n})"
        vf = (f"crop=1179:{CROP_H}:0:{CROP_Y},scale=2160:3840:flags=lanczos,"
              f"zoompan=z='{z}':d=1:x='max(0,min(iw-iw/zoom,{X:.1f}-iw/zoom/2))':"
              f"y='max(0,min(ih-ih/zoom,{Y:.1f}-ih/zoom/2))':s=1080x1920:fps={FPS},format=yuv420p")
        cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", SRC[img], "-vf", vf]
    cmd += ["-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out]
    print(f"seg{i:02d} {t0:6.2f}-{t1:6.2f} {sh[2]}"); run(cmd)

lst = os.path.join(WORK, "list.txt")
open(lst, "w").write("".join(f"file '{f}'\n" for f in seg_files))
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(WORK, "video.mp4")])

# ---------- emoji stickers ----------
EMO = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
def emoji_png(ch, name, size=150):
    f = ImageFont.truetype(EMO, 109)  # Noto Color Emoji only renders at 109
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)
    p = os.path.join(WORK, name); im.save(p); return p
e_shock = emoji_png("\U0001F633", "shock.png", 150)
e_down = emoji_png("\U0001F447", "down.png", 170)

# ---------- ASS ----------
def ts(t):
    t = max(0, t); return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
ev = []
def add(layer, a, c, style, txt): ev.append(f"Dialogue: {layer},{ts(a)},{ts(c)},{style},,0,0,0,,{txt}")
POP = r"\fscx70\fscy70\t(0,110,\fscx108\fscy108)\t(110,180,\fscx100\fscy100)"

# hook
add(2, 0.0, S1 - 0.02, "Hook", r"{\an5\pos(540,640)" + POP + "}RATING YOUR BIKES")
add(2, 0.49, S1 - 0.02, "HookY", r"{\an5\pos(540,800)\frz-4" + POP + "}PART 4")

FLASH = r"{\an7\pos(0,0)\c&HFFFFFF&\1a&H40&\t(0,160,\1a&HFF&)\p1}m 0 0 l 1080 0 l 1080 1920 l 0 1920{\p0}"
for t in (S1, S2, S3): add(0, t, t + 0.2, "Box", FLASH)

def banner(a, c, text, col=""):
    add(3, a, c, "Ban", r"{\an5\pos(540,300)" + col + r"\fscx70\fscy70\t(0,120,\fscx100\fscy100)}" + text)
def note(a, c, text):
    add(2, a, c, "Note", r"{\an5\pos(540,1290)" + POP + "}" + text)
def rating(a, c, score, col, bounce=None):
    add(4, a, c, "Small", r"{\an5\pos(540,660)\alpha&HFF&\t(60,200,\alpha&H00&)}MY RATING")
    bt = ""
    if bounce:
        ms = int((bounce - a) * 1000); bt = rf"\t({ms - 60},{ms},\fscx114\fscy114)\t({ms},{ms + 120},\fscx100\fscy100)"
    add(4, a, c, "Rate", r"{\an5\pos(540,880)" + col + r"\fscx0\fscy0\frz-8\t(0,140,\fscx125\fscy125\frz4)"
        r"\t(140,260,\fscx100\fscy100\frz-3)" + bt + "}" + score)

GRN, ORG, YEL = r"\c&H3CFF5A&", r"\c&H1E8CFF&", r"\c&H00E1FF&"
banner(S1, S2 - 0.02, "#1  @COD-Mtb8")
note(2.50, 3.16, "MAXXIS TIRES")
note(3.16, 3.82, "GREEN + BLACK\\NGOES CRAZY")
rating(3.82, S2 - 0.02, "8/10", GRN)
banner(S2, S3 - 0.02, "#2  @MTBBro-j1f")
note(6.15, 7.16, "BRIGHT ORANGE\\NHARDTAIL")
rating(7.16, S3 - 0.02, "7/10", ORG)
banner(S3, OUTRO - 0.02, "#3  @MTBshredder123")
note(9.15, 9.49, "NORCO FLUID")
note(9.49, 10.16, "FOX 36 UP FRONT")
note(10.16, 10.50, "FUNN BARS")
rating(10.50, OUTRO - 0.02, "9.5/10", YEL, bounce=11.49)
banner(OUTRO, END, "PART 5 NEXT", r"\3c&H00B4FF&")
add(2, OUTRO, END, "Hook", r"{\an5\pos(540,1180)" + POP + "}DROP YOUR BIKE")
add(1, 0, END, "Mark", r"{\an5\pos(540,1536)}@404.carvon")

ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Anton,124,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,10,5,5,40,40,0,1
Style: HookY,Anton,190,&H0000E1FF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,2,0,1,13,6,5,40,40,0,1
Style: Note,Inter ExtraBold,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,7,4,5,40,40,0,1
Style: Ban,Anton,88,&H00FFFFFF,&H00FFFFFF,&H001E1EE6,&H00000000,0,0,0,0,100,100,1,0,3,16,0,5,40,40,0,1
Style: Rate,Anton,300,&H0000E1FF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,2,0,1,16,8,5,40,40,0,1
Style: Small,Anton,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,3,0,1,7,4,5,40,40,0,1
Style: Mark,Inter Display Bold,40,&H59FFFFFF,&H00FFFFFF,&HC0000000,&HFF000000,0,0,0,0,100,100,1,0,1,1,0,5,40,40,0,1
Style: Box,Arial,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
assf = os.path.join(WORK, "captions.ass"); open(assf, "w").write(ass)

# ---------- song: one straight pass ----------
song = os.path.join(HERE, "song_src.wav")
run(["ffmpeg", "-y", "-v", "error", "-i", song, "-af",
     f"atrim={SONG_A}:{SONG_B},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={END - 0.12}:d=0.12,"
     "loudnorm=I=-14.5:TP=-2:LRA=11,aresample=48000,alimiter=limit=0.75:level=false",
     "-c:a", "pcm_s16le", os.path.join(WORK, "audio.wav")])

# ---------- final: subtitles + emoji stickers ----------
final = os.path.join(OUT, "rating_your_bikes_pt4_v3.mp4")
fcv = (f"[0:v]ass={assf}:fontsdir={os.path.expanduser('~/.fonts')}[v0];"
       f"[v0][2:v]overlay=x=(W-w)/2:y=830:enable='lt(t,0)'[v1];"
       f"[v1][3:v]overlay=x=(W-w)/2:y=1300:enable='between(t,{OUTRO + 0.08},{END})'[v]")
run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(WORK, "video.mp4"), "-i", os.path.join(WORK, "audio.wav"),
     "-loop", "1", "-i", e_shock, "-loop", "1", "-i", e_down,
     "-filter_complex", fcv, "-map", "[v]", "-map", "1:a", "-t", f"{END:.3f}",
     "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", final])
print("done", final, round(END, 2))
