"""Draw the racing-style lap HUD ('LAP 3/1'), meme captions and watermark over base.mkv."""
import json, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = "/tmp/claude-0/s/486157436847/scratchpad/ride/"
SANS = "/tmp/claude-0/s/486157436847/scratchpad/apx3/fonts/Inter%5Bopsz,wght%5D.ttf"
W, H, FPS = 1080, 1920, 30
plan = json.load(open(R + "seg/plan.json")); cuts = json.load(open(R + "build/cuts.json"))["cuts"]; T = cuts[-1]
RED = (255, 59, 48); WHITE = (255, 255, 255); BLACK = (0, 0, 0)
_fc = {}
def font(sz, wt):
    k = (sz, wt)
    if k not in _fc:
        f = ImageFont.truetype(SANS, sz); f.set_variation_by_axes([32, wt]); _fc[k] = f
    return _fc[k]
def clamp(x): return max(0.0, min(1.0, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def text_img(runs, stroke=7):
    """runs: [(text, font, color)] on one baseline, black stroke; returns tight RGBA."""
    asc = max(f.getmetrics()[0] for _, f, _ in runs); dsc = max(f.getmetrics()[1] for _, f, _ in runs)
    wd = sum(int(f.getlength(t)) for t, f, _ in runs) + stroke * 2 + 8
    im = Image.new("RGBA", (wd, asc + dsc + stroke * 2 + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = stroke + 4
    for t, f, c in runs:
        d.text((x, stroke + 4 + asc), t, font=f, fill=c, anchor="ls", stroke_width=stroke, stroke_fill=BLACK)
        x += int(f.getlength(t))
    return im
def italic(im, k=0.18):
    w, h = im.size; nw = int(w + k * h)
    return im.transform((nw, h), Image.AFFINE, (1, k, -k * h, 0, 1, 0), Image.BICUBIC)
def shadowed(im, r=10, a=110):
    from PIL import ImageFilter
    sh = Image.new("RGBA", (im.width + 2 * r, im.height + 2 * r), (0, 0, 0, 0))
    m = im.split()[3].point(lambda v: v * a // 255); blk = Image.new("RGBA", im.size, (0, 0, 0, 255)); blk.putalpha(m)
    sh.alpha_composite(blk, (r, r + 6)); sh = sh.filter(ImageFilter.GaussianBlur(r / 2)); sh.alpha_composite(im, (r, r)); return sh

# ---- pre-render HUD parts
LAP = italic(text_img([("LAP", font(64, 900), WHITE)], 7))
NUM = {n: shadowed(italic(text_img([(str(n), font(170, 900), WHITE)], 8))) for n in range(1, 10)}
OF = shadowed(italic(text_img([("/1", font(104, 900), RED)], 7)))
LAPs = shadowed(LAP)
def wrap_lines(txt, f, maxw):
    words, lines, cur = txt.split(" "), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if f.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w_
    return lines + [cur]
def caption_img(txt):
    f = font(108, 900); lines = [l for part in txt.split("|") for l in wrap_lines(part, f, 920)]
    ims = [text_img([(l, f, WHITE)], 10) for l in lines]
    h = sum(i.height for i in ims) - 14 * (len(ims) - 1)
    out = Image.new("RGBA", (max(i.width for i in ims), h), (0, 0, 0, 0)); y = 0
    for i in ims: out.alpha_composite(i, ((out.width - i.width) // 2, y)); y += i.height - 14
    return shadowed(out, 12, 120)
CAPS = [caption_img(p["cap"]) for p in plan]
WM = text_img([("@404.carvon", font(40, 650), WHITE)], 0); WM.putalpha(WM.split()[3].point(lambda v: v * 0.35))

def seg_at(g):
    i = max(k for k in range(len(plan)) if g >= cuts[k] - 1e-9); return min(i, len(plan) - 1)
def paste_scaled(fr, im, cx, cy, s, a=1.0):
    if s <= 0.01 or a <= 0: return
    im2 = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC) if abs(s - 1) > 1e-3 else im
    if a < 1: im2 = im2.copy(); im2.putalpha(im2.split()[3].point(lambda v: int(v * a)))
    fr.alpha_composite(im2, (int(cx - im2.width / 2), int(cy - im2.height / 2)))

HX, HY = 70, 250                      # HUD anchor (top-left, under the Shorts top bar)
def draw_hud(fr, g):
    i = seg_at(g); lap = i + 1; t = g - cuts[i]
    fr.alpha_composite(LAPs, (HX, HY + 72))
    nx = HX + LAPs.width - 18; ny = HY
    # number flips: new one slides up from below inside a mask, old one exits up
    box = Image.new("RGBA", (NUM[8].width + 10, NUM[8].height), (0, 0, 0, 0))
    p = eo(t / 0.22) if i > 0 else 1.0
    hgt = NUM[lap].height
    if p < 1 and i > 0: box.alpha_composite(NUM[lap - 1], (0, int(-p * hgt)))
    box.alpha_composite(NUM[lap], (0, int((1 - p) * hgt)))
    s = 1 + 0.12 * np.sin(np.pi * clamp(t / 0.25)) if i > 0 else 1.0
    paste_scaled(fr, box, nx + box.width / 2, ny + box.height / 2, s)
    ox = nx + NUM[lap].width - 30
    shake = int(6 * np.sin(t * 60) * np.exp(-t * 8)) if i > 0 else 0
    fr.alpha_composite(OF, (ox + shake, ny + 52))

def draw_caption(fr, g):
    i = seg_at(g); t = g - cuts[i] - 0.05
    if t < 0: return
    x = t / 0.16; s = 0.8 + 0.28 * eo(x / 0.6) if x < 0.6 else 1.08 - 0.08 * eo((x - 0.6) / 0.4)
    paste_scaled(fr, CAPS[i], W / 2, 1210, s, clamp(t / 0.06))

PREVIEW = [float(x) for x in sys.argv[1:]]
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", R + "seg/base.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = None if PREVIEW else subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", R + "build/video.mp4"], stdin=subprocess.PIPE)
n = int(round(T * FPS))
for k in range(n):
    raw = dec.stdout.read(W * H * 3)
    if len(raw) < W * H * 3: break
    g = k / FPS
    if PREVIEW and not any(abs(g - p) < 0.5 / FPS for p in PREVIEW): continue
    fr = Image.frombuffer("RGB", (W, H), raw).convert("RGBA")
    draw_hud(fr, g); draw_caption(fr, g)
    fr.alpha_composite(WM, ((W - WM.width) // 2, int(H * 0.8)))
    if PREVIEW: fr.convert("RGB").save(R + f"build/p_{g:05.2f}.jpg", quality=88)
    else: enc.stdin.write(fr.convert("RGB").tobytes())
dec.stdout.close(); dec.wait()
if enc: enc.stdin.close(); enc.wait()
print("frames", k + 1)
