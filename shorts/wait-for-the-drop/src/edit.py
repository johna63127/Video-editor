"""'wait for the drop' — trend edit built around one sync point: the sound's beat drop lands as he rolls off the deck.
Shots are real speed (no fake slow-mo); the only effect is a freeze with a slow push-in on the take-off frame."""
import json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
U = "/root/.claude/uploads/c8cda458-d4d6-5b6c-8297-4d0bbd5cdfa5/"
R = "/tmp/claude-0/s/486157436847/scratchpad/ride2/"
FPS, W, H = 30, 1080, 1920
C02, C10 = "3d147abe-PXL_20261210_223920471.mov", "efb523ec-PXL_20261210_223824030.mov"
C04, C08, C09 = "4a378dc8-PXL_20261210_224144616.mov", "76dfe54d-PXL_20261210_223119312.mov", "e71e9627-PXL_20261210_223156980.mov"
TAKEOFF = 1.925       # front wheel hanging off the deck edge
FREEZE = 0.5
SHOTS = [  # (file, in, out)  — None marks the freeze
    (C02, 0.00, 1.60),          # rolls past the camera toward the deck
    (C10, 1.15, TAKEOFF),       # on the deck, to the edge
    None,                       # freeze + push-in   (sync point = end of freeze)
    (C10, TAKEOFF, 2.80),       # drops, lands, rides off
    (C08, 2.85, 3.75),          # air over the roller
    (C04, 1.45, 2.75),          # air over the hump
    (C09, 7.45, 8.95),          # closest air, rides out
]
GRADE = "eq=saturation=1.12:contrast=1.05:gamma=0.98"
VF = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,{GRADE}"
def cut(i, f, a, b):
    n = int(round((b - a) * FPS)); d = n / FPS          # exact frame count; audio trimmed/padded to match
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d + 0.2:.3f}", "-i", U + f, "-vf", VF,
                    "-frames:v", str(n), "-af", f"aresample=48000,apad,atrim=0:{d:.4f}", "-ac", "2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15",
                    "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", R + f"seg/s{i}.mkv"], check=True)
def freeze(i):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", U + C10, "-ss", f"{TAKEOFF:.3f}", "-frames:v", "1", "-vf", VF,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    im = Image.frombuffer("RGB", (W, H), raw); n = int(round(FREEZE * FPS))
    # push in toward the rider/edge (slightly right of centre, upper-middle)
    cx, cy = 0.55 * W, 0.47 * H
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{n / FPS:.3f}",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", R + f"seg/s{i}.mkv"],
                           stdin=subprocess.PIPE)
    for k in range(n):
        p = k / max(1, n - 1); z = 1 + 0.07 * (1 - (1 - p) ** 2)
        w, h = W / z, H / z; x0, y0 = cx - w * cx / W, cy - h * cy / H
        enc.stdin.write(im.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS).tobytes())
    enc.stdin.close(); enc.wait()
t, marks = 0.0, []
for i, s in enumerate(SHOTS):
    if s is None: freeze(i); d = round(FREEZE * FPS) / FPS
    else: cut(i, *s); d = int(round((s[2] - s[1]) * FPS)) / FPS
    marks.append(round(t, 3)); t += d
SYNC = marks[3]
with open(R + "seg/list.txt", "w") as f:
    for i in range(len(SHOTS)): f.write(f"file 's{i}.mkv'\n")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", R + "seg/list.txt", "-c", "copy", R + "seg/base.mkv"], check=True)

# ---- the one text line: native-looking white box, black text, on screen until the drop
SANS = "/tmp/claude-0/s/486157436847/scratchpad/apx3/fonts/Inter%5Bopsz,wght%5D.ttf"
f = ImageFont.truetype(SANS, 66); f.set_variation_by_axes([32, 650])
txt = "wait for the drop"; tw = f.getlength(txt); asc, dsc = f.getmetrics(); px, py = 30, 18
box = Image.new("RGBA", (int(tw + 2 * px), asc + dsc + 2 * py), (0, 0, 0, 0)); d = ImageDraw.Draw(box)
d.rounded_rectangle((0, 0, box.width - 1, box.height - 1), radius=18, fill=(255, 255, 255, 255))
d.text((px, py + asc), txt, font=f, fill=(0, 0, 0), anchor="ls"); box.save(R + "build/text.png")
json.dump({"marks": marks, "sync": SYNC, "dur": t, "text_y": 300}, open(R + "build/edit.json", "w"), indent=1)
print("sync", SYNC, "dur", round(t, 3), marks)
