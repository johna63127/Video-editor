#!/usr/bin/env python3
"""Rating your bikes PART 4 (404.carvon): text-only, cut on the song's hits.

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
WORK = os.path.join(HERE, "work_v2"); OUT = os.path.join(HERE, "out")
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

# ---------- song timing ----------
INTRO_A, DROP, LOOP_END = 1.30, 6.46, 14.43
INTRO = DROP - INTRO_A            # 5.16
L = LOOP_END - DROP               # 7.97
NLOOP = 3
END = INTRO + NLOOP * L
H = [0.0, 0.99, 2.00, 3.33, 4.33, 5.34, 6.33, 6.67]   # hits inside a loop (s after drop)
T = [INTRO + k * L for k in range(NLOOP)]           # loop starts in video time
# intro hits (video time): 0.49 0.82 1.83 2.50 3.16 3.82, silence 4.40-5.16

# ---------- shot list: (start, kind, ...) ----------
# v: (src, ss, speed, z0, z1)   s: (img, z0, z1, cx, cy) in 923-wide screenshot coords
SH = [
    (0.0,  "v", "c1", 7.3, 1, 1.00, 1.10),
    (1.83, "v", "c6", 1.0, 1, 1.05, 1.15),
    (3.16, "v", "c5", 1.25, 0.5, 1.00, 1.10),
]
b = T[0]  # #1 CillianMTB8
SH += [(b + H[0], "s", "S1", 1.30, 1.45, 461, 470),
       (b + H[1], "v", "r10", 1.3, 1, 1.05, 1.12),
       (b + H[2], "v", "r10", 2.75, 1, 1.05, 1.15),
       (b + H[3], "v", "r10", 3.8, 1, 1.05, 1.12),
       (b + H[5], "v", "r10", 1.3, 0.5, 1.25, 1.35)]
b = T[1]  # #2 MTB_dude
SH += [(b + H[0], "s", "S2", 1.30, 1.45, 461, 470),
       (b + H[1], "s", "S2", 2.40, 2.60, 153, 1076),
       (b + H[2], "s", "S2", 3.50, 3.70, 115, 1050),
       (b + H[3], "v", "c4", 2.3, 1, 1.05, 1.12),
       (b + H[5], "s", "S2", 2.60, 2.85, 153, 1076)]
b = T[2]  # #3 MTBshredder123
SH += [(b + H[0], "s", "S3", 1.30, 1.45, 461, 470),
       (b + H[1], "v", "r11", 1.0, 1, 1.05, 1.12),
       (b + H[2], "v", "r11", 0.0, 1, 1.05, 1.15),
       (b + H[3], "v", "r11", 5.0, 1, 1.05, 1.12),
       (b + H[4], "v", "r11", 3.2, 1, 1.00, 1.08),
       (b + H[5], "v", "r11", 4.05, 0.15, 1.00, 1.10),
       (b + H[7], "v", "c6", 1.1, 1, 1.00, 1.12)]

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
add(2, 0.0, 2.50, "Hook", r"{\an5\pos(540,640)" + POP + "}RATING YOUR BIKES")
add(2, 0.49, 2.50, "HookY", r"{\an5\pos(540,800)\frz-4" + POP + "}PART 4")
add(2, 2.50, INTRO - 0.02, "Hook", r"{\an5\pos(540,700)" + POP + "}WAIT FOR #3...")

# white flash on each drop
FLASH = r"{\an7\pos(0,0)\c&HFFFFFF&\1a&H40&\t(0,160,\1a&HFF&)\p1}m 0 0 l 1080 0 l 1080 1920 l 0 1920{\p0}"
for t in T: add(0, t, t + 0.2, "Box", FLASH)

def banner(a, c, text):
    add(3, a, c, "Ban", r"{\an5\pos(540,300)\fscx70\fscy70\t(0,120,\fscx100\fscy100)}" + text)
def note(a, c, text):
    add(2, a, c, "Note", r"{\an5\pos(540,1290)" + POP + "}" + text)
def rating(a, c, score, col):
    add(4, a, c, "Small", r"{\an5\pos(540,660)\alpha&HFF&\t(60,200,\alpha&H00&)}MY RATING")
    add(4, a, c, "Rate", r"{\an5\pos(540,880)" + col + r"\fscx0\fscy0\frz-8\t(0,140,\fscx125\fscy125\frz4)"
        r"\t(140,260,\fscx100\fscy100\frz-3)\t(990,1080,\fscx112\fscy112)\t(1080,1200,\fscx100\fscy100)}" + score)

GRN, ORG, YEL = r"\c&H3CFF5A&", r"\c&H1E8CFF&", r"\c&H00E1FF&"
b = T[0]
banner(b, b + L - 0.02, "#1  @COD-Mtb8")
note(b + H[1], b + H[2], "CLEAN FULL SUS")
note(b + H[2], b + H[3], "MAXXIS TIRES")
note(b + H[3], b + H[5], "GREEN + BLACK\\NGOES CRAZY")
rating(b + H[5], b + L - 0.02, "8/10", GRN)
b = T[1]
banner(b, b + L - 0.02, "#2  @MTBBro-j1f")
note(b + H[1], b + H[2], "BRIGHT ORANGE\\NHARDTAIL")
note(b + H[2], b + H[3], "SIMPLE + TOUGH")
note(b + H[3], b + H[5], "PERFECT FOR\\NLEARNING TO JUMP")
rating(b + H[5], b + L - 0.02, "7/10", ORG)
b = T[2]
banner(b, b + H[7] - 0.02, "#3  @MTBshredder123")
note(b + H[1], b + H[2], "NORCO FLUID")
note(b + H[2], b + H[3], "FOX 36 UP FRONT")
note(b + H[3], b + H[4], "GREEN FUNN BARS")
note(b + H[4], b + H[5], "A REAL TRAIL BIKE")
rating(b + H[5], b + H[7] - 0.02, "9.5/10", YEL)
add(3, b + H[7], END, "Ban", r"{\an5\pos(540,300)\3c&H00B4FF&\fscx70\fscy70\t(0,120,\fscx100\fscy100)}PART 5 NEXT")
add(2, b + H[7], END, "Hook", r"{\an5\pos(540,1180)" + POP + "}DROP YOUR BIKE")
# watermark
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

# ---------- song: intro + 3 x drop loop ----------
song = os.path.join(HERE, "song_src.wav")
fc = [f"[0:a]atrim={INTRO_A}:{DROP},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={INTRO - 0.01}:d=0.01[i]"]
for k in range(NLOOP):
    fc.append(f"[0:a]atrim={DROP}:{LOOP_END},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={L - 0.012}:d=0.012[l{k}]")
fc.append("[i]" + "".join(f"[l{k}]" for k in range(NLOOP)) + f"concat=n={NLOOP + 1}:v=0:a=1,"
          "loudnorm=I=-14.5:TP=-2:LRA=11,aresample=48000,alimiter=limit=0.75:level=false[aout]")
run(["ffmpeg", "-y", "-v", "error", "-i", song, "-filter_complex", ";".join(fc), "-map", "[aout]",
     "-c:a", "pcm_s16le", os.path.join(WORK, "audio.wav")])

# ---------- final: subtitles + emoji stickers ----------
final = os.path.join(OUT, "rating_your_bikes_pt4.mp4")
fcv = (f"[0:v]ass={assf}:fontsdir={os.path.expanduser('~/.fonts')}[v0];"
       f"[v0][2:v]overlay=x=(W-w)/2:y=830:enable='between(t,2.6,{INTRO - 0.02})'[v1];"
       f"[v1][3:v]overlay=x=(W-w)/2:y=1300:enable='between(t,{T[2] + H[7] + 0.1},{END})'[v]")
run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(WORK, "video.mp4"), "-i", os.path.join(WORK, "audio.wav"),
     "-loop", "1", "-i", e_shock, "-loop", "1", "-i", e_down,
     "-filter_complex", fcv, "-map", "[v]", "-map", "1:a", "-t", f"{END:.3f}",
     "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
     "-movflags", "+faststart", final])
print("done", final, round(END, 2))
