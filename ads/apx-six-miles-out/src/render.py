"""APX BIKE 'Six Miles Out' ad: renders 1080x1920 30fps frames and pipes them to ffmpeg.
Layout respects Meta Reels ad safe zones (14% top / 35% bottom / 6% sides) for all key content."""
import json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from scipy.ndimage import gaussian_filter

D = "/tmp/claude-0/s/486157436847/scratchpad/apx/"
W, H, FPS = 1080, 1920, 30
ANTON = D + "fonts/Anton-Regular.ttf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
RED = (228, 30, 37)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

lines = json.load(open(D + "build/lines.json"))
words = json.load(open(D + "build/words.json"))
T_END = lines[-1]["end"] + 0.75
NF = int(math.ceil(T_END * FPS))
PREVIEW = [float(x) for x in sys.argv[1:]]  # times to dump as stills instead of rendering video

def font(sz): return ImageFont.truetype(ANTON, sz)
_ef = ImageFont.truetype(EMOJI, 109)
def emoji(ch, size):
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((8, 8), ch, font=_ef, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)

def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def pop(t, d=0.15):
    """75% -> 107% -> 100% over ~0.15s. None before entrance."""
    if t < 0: return None
    if t < 0.08: return 0.75 + 0.32 * ease_out(t / 0.08)
    if t < d: return 1.07 - 0.07 * ease_out((t - 0.08) / (d - 0.08))
    return 1.0

# ---------------------------------------------------------------- paper background
def make_paper(w, h, seed=7):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    hgt = gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), 40) * 60
    hgt += gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), 9) * 6
    for _ in range(55):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(0, math.pi)
        nx, ny = -math.sin(a), math.cos(a)
        dist = (xx - x0) * nx + (yy - y0) * ny
        along = (xx - x0) * math.cos(a) + (yy - y0) * math.sin(a)
        L = rng.uniform(250, 1100)
        fade = np.clip(1 - np.abs(along) / L, 0, 1)
        hgt += rng.uniform(-1, 1) * rng.uniform(4, 14) * np.exp(-np.abs(dist) / rng.uniform(6, 30)) * fade
    gy, gx = np.gradient(hgt)
    shade = (-gx * 0.6 - gy * 0.8) / np.sqrt(1 + gx ** 2 + gy ** 2)
    v = 226 + np.clip(shade * 55, -38, 26) + rng.standard_normal((h, w)) * 2.2
    v = np.clip(v, 0, 255)
    rgb = np.stack([v, v, v * 0.985 + 2], -1).astype(np.uint8)
    im = Image.fromarray(rgb, "RGB")
    # vignette
    vig = np.clip(1 - 0.18 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2), 0.75, 1)
    return Image.fromarray((np.array(im) * vig[..., None]).astype(np.uint8))

print("paper...", flush=True)
PAPER = make_paper(1200, 2134)

def paper_frame(t):
    z = 1.0 + 0.035 * (t / T_END)
    cw, ch = PAPER.width / 1.111 / z, PAPER.height / 1.111 / z
    cx = PAPER.width / 2 + 25 * math.sin(t * 0.35)
    cy = PAPER.height / 2 + 30 * math.cos(t * 0.28)
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return PAPER.resize((W, H), Image.BILINEAR, box=box).convert("RGBA")

# ---------------------------------------------------------------- compositing helpers
_shadow_cache = {}
def shadow_of(img, key, blur=16, op=0.42):
    k = (key, img.size)
    if k not in _shadow_cache:
        a = img.split()[3].point(lambda v: int(v * op))
        pad = blur * 3
        s = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
        sa = Image.new("L", s.size, 0); sa.paste(a, (pad, pad))
        sa = sa.filter(ImageFilter.GaussianBlur(blur))
        s.putalpha(sa)
        _shadow_cache[k] = (s, pad)
    return _shadow_cache[k]

def place(fr, img, cx, cy, scale=1.0, rot=0.0, alpha=1.0, shadow=True, key=None):
    if scale is None or scale <= 0 or alpha <= 0: return
    im = img
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    if shadow:
        s, pad = shadow_of(im, key or id(img))
        fr.alpha_composite(s, (int(cx - im.width / 2 - pad + 10), int(cy - im.height / 2 - pad + 18)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def text_img(txt, size, fill=WHITE, stroke=None, sw=0, pad=20):
    f = font(size)
    l, t, r, b = f.getbbox(txt, stroke_width=sw)
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return im

def headline(rows, size=150, box_pad=18):
    """rows: list of lists of (word, red_box). Big white Anton, black outline, keyword in red box."""
    sw = max(6, size // 16)
    row_imgs = []
    for row in rows:
        parts = []
        for wd, boxed in row:
            ti = text_img(wd, size, WHITE, BLACK, sw, pad=box_pad + sw)
            if boxed:
                bx = Image.new("RGBA", ti.size, (0, 0, 0, 0))
                d = ImageDraw.Draw(bx)
                d.rounded_rectangle((sw, sw + 6, ti.width - sw, ti.height - sw - 6), radius=14, fill=RED, outline=BLACK, width=sw)
                bx.alpha_composite(ti); ti = bx
            parts.append(ti)
        gap = size // 6
        rw = sum(p.width for p in parts) + gap * (len(parts) - 1)
        rh = max(p.height for p in parts)
        ri = Image.new("RGBA", (rw, rh), (0, 0, 0, 0)); x = 0
        for p in parts:
            ri.alpha_composite(p, (x, (rh - p.height) // 2)); x += p.width + gap
        row_imgs.append(ri)
    tw = max(r.width for r in row_imgs); th = sum(r.height for r in row_imgs) - 30 * (len(row_imgs) - 1)
    out = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); y = 0
    for r in row_imgs:
        out.alpha_composite(r, ((tw - r.width) // 2, y)); y += r.height - 30
    return out

def pixel_reveal(img, p):
    p = min(max(p, 0), 1)
    blk = int(max(1, 56 * (1 - p) ** 2))
    if blk <= 1: return img
    sm = img.resize((max(1, img.width // blk), max(1, img.height // blk)), Image.NEAREST)
    return sm.resize(img.size, Image.NEAREST)

def tag(txt, size=62, bg=RED, fg=WHITE, rot=0):
    ti = text_img(txt, size, fg, BLACK, 4 if fg == WHITE else 0, pad=0)
    im = Image.new("RGBA", (ti.width + 70, ti.height + 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 3, im.width - 4, im.height - 4), radius=16, fill=bg, outline=BLACK, width=6)
    im.alpha_composite(ti, (35, 22))
    return im.rotate(rot, Image.BICUBIC, expand=True) if rot else im

def fit(img, w=None, h=None):
    s = min((w or 1e9) / img.width, (h or 1e9) / img.height)
    return img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)

# ---------------------------------------------------------------- drawn assets (2x supersampled)
def trail_sign():
    S = 2
    im = Image.new("RGBA", (800 * S, 700 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((365 * S, 250 * S, 435 * S, 700 * S), fill=(96, 62, 32), outline=(45, 28, 12), width=6 * S)
    d.polygon([(30 * S, 40 * S), (690 * S, 40 * S), (780 * S, 165 * S), (690 * S, 290 * S), (30 * S, 290 * S)],
              fill=(150, 96, 48), outline=(52, 31, 12))
    d.line([(30 * S, 40 * S), (690 * S, 40 * S), (780 * S, 165 * S), (690 * S, 290 * S), (30 * S, 290 * S), (30 * S, 40 * S)],
           fill=(52, 31, 12), width=10 * S, joint="curve")
    rng = np.random.default_rng(3)
    for _ in range(14):
        y = rng.uniform(60, 275) * S
        d.line([(45 * S, y), (rng.uniform(450, 700) * S, y + rng.uniform(-6, 6) * S)], fill=(128, 80, 38), width=3 * S)
    for (x, y) in [(60, 70), (60, 260), (650, 70), (650, 260)]:
        d.ellipse(((x - 9) * S, (y - 9) * S, (x + 9) * S, (y + 9) * S), fill=(60, 60, 60))
    f1, f2 = font(118 * S), font(84 * S)
    d.text((85 * S, 52 * S), "TRAILHEAD", font=f1, fill=(250, 236, 205))
    d.text((85 * S, 190 * S), "6 MILES", font=f2, fill=(250, 236, 205))
    # arrow
    ax, ay = 470 * S, 238 * S
    d.polygon([(ax, ay - 14 * S), (ax + 120 * S, ay - 14 * S), (ax + 120 * S, ay - 36 * S), (ax + 175 * S, ay),
               (ax + 120 * S, ay + 36 * S), (ax + 120 * S, ay + 14 * S), (ax, ay + 14 * S)], fill=(250, 236, 205))
    return im.resize((800, 700), Image.LANCZOS)

def tire(sag=0.0, hole=False, S=1000):
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = cy = S / 2; R = 0.46 * S; Rin = 0.335 * S
    def rr(th, base, k=1.0):
        c = max(0.0, math.cos(th - math.pi / 2))
        return base - sag * 0.115 * S * k * c ** 2.5
    def pt(th, r): return (cx + r * math.cos(th), cy + r * math.sin(th))
    # knobs
    for i in range(40):
        th = i / 40 * 2 * math.pi
        r0 = rr(th, R) - 6; r1 = rr(th, R) + 0.035 * S
        dt = 0.045
        d.polygon([pt(th - dt, r0), pt(th - dt * 0.8, r1), pt(th + dt * 0.8, r1), pt(th + dt, r0)], fill=(28, 28, 28))
    d.polygon([pt(i / 360 * 2 * math.pi, rr(i / 360 * 2 * math.pi, R)) for i in range(360)], fill=(36, 36, 36))
    d.polygon([pt(i / 360 * 2 * math.pi, rr(i / 360 * 2 * math.pi, R * 0.93, 0.9)) for i in range(360)], outline=(70, 70, 70), width=6)
    # rim + spokes
    d.ellipse((cx - Rin, cy - Rin, cx + Rin, cy + Rin), fill=(0, 0, 0, 0), outline=(175, 178, 184), width=int(0.03 * S))
    inner = Rin - 0.03 * S
    d.ellipse((cx - inner, cy - inner, cx + inner, cy + inner), fill=(0, 0, 0, 0))
    for i in range(28):
        th = i / 28 * 2 * math.pi
        d.line([pt(th + (0.15 if i % 2 else -0.15), 0.06 * S), pt(th, inner)], fill=(150, 152, 158), width=4)
    d.ellipse((cx - 0.065 * S, cy - 0.065 * S, cx + 0.065 * S, cy + 0.065 * S), fill=(40, 40, 44), outline=(170, 170, 175), width=6)
    # cut out the hole inside the rim so paper shows
    mask = Image.new("L", (S, S), 255); md = ImageDraw.Draw(mask)
    md.ellipse((cx - inner, cy - inner, cx + inner, cy + inner), fill=0)
    spokes = Image.new("L", (S, S), 0); sd = ImageDraw.Draw(spokes)
    for i in range(28):
        th = i / 28 * 2 * math.pi
        sd.line([pt(th + (0.15 if i % 2 else -0.15), 0.06 * S), pt(th, inner)], fill=255, width=4)
    sd.ellipse((cx - 0.065 * S, cy - 0.065 * S, cx + 0.065 * S, cy + 0.065 * S), fill=255)
    a = ImageChops.multiply(im.split()[3], ImageChops.lighter(mask, spokes))
    im.putalpha(a)
    if hole:
        th = -0.95; hx, hy = pt(th, R + 0.005 * S)
        d = ImageDraw.Draw(im)
        d.ellipse((hx - 16, hy - 16, hx + 16, hy + 16), fill=(245, 245, 240), outline=RED, width=7)
    return im

def burst(txt="PSSSHH!", S=640):
    im = Image.new("RGBA", (S, int(S * 0.72)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = im.width / 2, im.height / 2; pts = []
    rng = np.random.default_rng(5)
    for i in range(28):
        th = i / 28 * 2 * math.pi
        r = (0.48 if i % 2 == 0 else 0.33) * rng.uniform(0.92, 1.05)
        pts.append((cx + r * S * math.cos(th), cy + r * im.height * 1.25 * math.sin(th) * 0.78))
    d.polygon(pts, fill=(255, 214, 10), outline=BLACK, width=10)
    d.line(pts + [pts[0]], fill=BLACK, width=10, joint="curve")
    ti = text_img(txt, 118, RED, BLACK, 8, pad=4).rotate(6, Image.BICUBIC, expand=True)
    im.alpha_composite(ti, (int(cx - ti.width / 2), int(cy - ti.height / 2)))
    return im

def pump_img():
    S = 2
    im = Image.new("RGBA", (300 * S, 640 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((105 * S, 20 * S, 195 * S, 60 * S), radius=10 * S, fill=(30, 30, 30))          # handle
    d.rectangle((140 * S, 55 * S, 160 * S, 120 * S), fill=(120, 120, 125))                             # shaft
    d.rounded_rectangle((95 * S, 115 * S, 205 * S, 540 * S), radius=24 * S, fill=(196, 200, 206), outline=(60, 62, 66), width=6 * S)
    d.rectangle((118 * S, 135 * S, 138 * S, 520 * S), fill=(235, 238, 242))                             # highlight
    d.rounded_rectangle((95 * S, 300 * S, 205 * S, 340 * S), radius=6 * S, fill=RED)                   # band
    d.rounded_rectangle((115 * S, 535 * S, 185 * S, 610 * S), radius=10 * S, fill=(30, 30, 30))        # head
    return im.resize((300, 640), Image.LANCZOS)

def check_badge(sz=210):
    S = 2; im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((6 * S, 6 * S, (sz - 6) * S, (sz - 6) * S), fill=(40, 180, 90), outline=BLACK, width=8 * S)
    d.line([(0.28 * sz * S, 0.52 * sz * S), (0.44 * sz * S, 0.68 * sz * S), (0.74 * sz * S, 0.34 * sz * S)], fill=WHITE, width=int(0.11 * sz * S), joint="curve")
    return im.resize((sz, sz), Image.LANCZOS)

def red_x(sz=420):
    S = 2; im = Image.new("RGBA", (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    m = 0.12 * sz * S
    for (a, b) in [((m, m), (sz * S - m, sz * S - m)), ((sz * S - m, m), (m, sz * S - m))]:
        d.line([a, b], fill=BLACK, width=int(0.2 * sz * S))
    for (a, b) in [((m, m), (sz * S - m, sz * S - m)), ((sz * S - m, m), (m, sz * S - m))]:
        d.line([a, b], fill=RED, width=int(0.13 * sz * S))
    return im.resize((sz, sz), Image.LANCZOS)

def price_tag(txt="$41.99"):
    S = 2
    ti = text_img(txt, 170 * S, WHITE, BLACK, 8 * S, pad=0)
    w, h = ti.width + 190 * S, ti.height + 90 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(0, h / 2), (70 * S, 0), (w, 0), (w, h), (70 * S, h)], fill=RED, outline=BLACK)
    d.line([(0, h / 2), (70 * S, 0), (w - 4, 0), (w - 4, h - 4), (70 * S, h - 4), (0, h / 2)], fill=BLACK, width=9 * S)
    d.ellipse((48 * S, h / 2 - 20 * S, 88 * S, h / 2 + 20 * S), fill=(240, 240, 240), outline=BLACK, width=6 * S)
    im.alpha_composite(ti, (130 * S, 45 * S))
    return im.resize((w // S, h // S), Image.LANCZOS)

def logo():
    return headline([[("APX", True), ("BIKE", False)]], size=210)

def path_points(n=200):
    # winding trail from lower-left to upper-right
    p0, p1, p2, p3 = (170, 960), (60, 700), (1010, 860), (860, 640)
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0]
        y = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1]
        pts.append((x, y))
    return pts

print("assets...", flush=True)
A = {}
A["sign"] = trail_sign()
A["burst"] = burst()
A["pump"] = pump_img()
A["check"] = check_badge()
A["x"] = red_x()
A["price"] = price_tag()
A["logo"] = logo()
A["kom"] = fit(Image.open(D + "img/komred_cut.png"), 560, 560)
A["tpu"] = fit(Image.open(D + "img/tpu_cut.png"), 600, 520)
A["lev"] = fit(Image.open(D + "img/levers_cut.png"), 620, 300)
A["h_flat"] = headline([[("6", False), ("MILES.", False)], [("FLAT.", True)]], size=170)
A["h_shame"] = headline([[("THE", False), ("WALK", False)], [("OF", False), ("SHAME", True)]], size=104)
A["h_kit"] = headline([[("TRAIL", False), ("FLAT", False)], [("FIX", False), ("KIT", True)]], size=160)
A["think"] = emoji("\U0001F914", 330)
A["sweat"] = emoji("\U0001F975", 120)
A["car"] = emoji("\U0001F697", 170)
A["feet"] = (lambda: (lambda im: (ImageDraw.Draw(im).ellipse((4, 2, 26, 44), fill=(70, 50, 35)), ImageDraw.Draw(im).ellipse((36, 18, 58, 60), fill=(70, 50, 35)), im)[2])(Image.new("RGBA", (62, 64), (0, 0, 0, 0))))()
A["down"] = emoji("\U0001F447", 150)
A["q"] = text_img("?", 190, WHITE, BLACK, 10)
A["t_plug"] = tag("TUBELESS PLUG TOOL", 70)
A["t_tpu"] = tag("LIGHT TPU SPARE TUBE", 70)
A["t_lev"] = tag("TIRE LEVERS  x3", 70)
A["t_both"] = tag("WORKS TUBELESS OR TUBES", 58, bg=(255, 255, 255), fg=BLACK)
A["t_save"] = text_img("Save $4.98 vs. buying separately", 52, WHITE, BLACK, 5)
A["url"] = text_img("APXBIKE.COM", 130, WHITE, BLACK, 9)
A["eta"] = tag("ETA: 2 HRS", 56, rot=-6)
A["stamp"] = tag("DON'T WALK IT OUT", 92, rot=-7)
A["kitline"] = text_img("Trail Flat Fix Kit  •  $41.99", 64, WHITE, BLACK, 6)
A["chip"] = tag("APX BIKE", 40)
PATH = path_points()
TIRE_CACHE = {}
def tire_c(sag, hole=False):
    k = (round(sag, 2), hole)
    if k not in TIRE_CACHE: TIRE_CACHE[k] = fit(tire(sag, hole), 560, 560)
    return TIRE_CACHE[k]

def W_(i): return words[i]["t"]

# ---------------------------------------------------------------- scenes
VY = 640  # visual center (inside safe zone, above captions)
def s_sign(fr, t, g):
    place(fr, A["sign"], 540, VY + 10, pop(t), rot=2 * math.sin(g * 2), key="sign")
def s_tire(fr, t, g):
    tf = W_(9) - 0.05  # "flat"
    sag = 0 if g < tf else ease_out((g - tf) / 0.35) * 0.85
    shake = (int(9 * math.sin(g * 90)), int(7 * math.cos(g * 77))) if 0 <= g - tf < 0.25 else (0, 0)
    place(fr, tire_c(sag), 540 + shake[0], VY + 40 + shake[1], pop(t), key="tire%s" % round(sag, 2))
    bt = g - tf
    if bt >= 0:
        place(fr, A["burst"], 700, VY - 230, pop(bt), rot=-8, key="burst")
def s_hflat(fr, t, g):
    place(fr, pixel_reveal(A["h_flat"], t / 0.3), 540, VY, 1.0, shadow=t > 0.3, key="hflat")
def s_think(fr, t, g):
    place(fr, A["think"], 540, VY + 30 + 10 * math.sin(g * 9), pop(t), key="think")
    for i, (x, y, r) in enumerate([(250, VY - 170, -18), (830, VY - 120, 16), (870, VY + 210, 8)]):
        place(fr, A["q"], x, y, pop(t - 0.12 - 0.1 * i), rot=r, key="q")
def s_walk(fr, t, g):
    place(fr, A["h_shame"], 540, 400, pop(t), key="shame")
    # dashed trail
    d = ImageDraw.Draw(fr)
    for i in range(0, len(PATH) - 4, 6):
        d.line([PATH[i], PATH[i + 3]], fill=(120, 95, 70), width=12)
    place(fr, tire_c(0.85), PATH[0][0], PATH[0][1], 0.32 * (pop(t) or 0), key="tire_small", shadow=False)
    place(fr, A["car"], PATH[-1][0] + 40, PATH[-1][1] - 40, pop(t - 0.1), key="car")
    prog = ease_out(t / 1.3) * 0.82
    n = int(prog * len(PATH))
    for i in range(18, n, 22):
        p = PATH[i]; q = PATH[min(i + 3, len(PATH) - 1)]
        ang = -math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) - 90
        place(fr, A["feet"], p[0], p[1], 1.0, rot=ang, shadow=False)
    p = PATH[max(0, n - 1)]
    place(fr, A["sweat"], p[0], p[1] - 70 + 6 * math.sin(g * 20), 1.0, key="sweat")
    place(fr, A["eta"], 300, 640, pop(t - 0.5), key="eta")
def s_pump(fr, t, g):
    place(fr, A["pump"], 540, VY + 20, pop(t), rot=-18, key="pump")
    place(fr, A["check"], 770, VY - 170, pop(g - (W_(28) - 0.05)), key="check")
def s_hole(fr, t, g):
    sag = 0.2 + 0.5 * ease_out(t / 1.2)
    place(fr, tire_c(sag, True), 400, VY + 40, pop(t), key="tireh%s" % round(sag, 2))
    # escaping air lines
    d = ImageDraw.Draw(fr)
    hx, hy = 400 + 0.46 * 560 * math.cos(-0.95), VY + 40 + 0.46 * 560 * math.sin(-0.95)
    for k in range(3):
        ph = (g * 3 + k / 3) % 1
        r0 = 30 + ph * 150
        a = -0.95 + (k - 1) * 0.35
        x0, y0 = hx + r0 * math.cos(a), hy + r0 * math.sin(a)
        x1, y1 = hx + (r0 + 55) * math.cos(a), hy + (r0 + 55) * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=(80, 80, 80, int(255 * (1 - ph))), width=9)
    tx = W_(32) - 0.05  # "can't"
    place(fr, A["pump"], 830, VY + 60, 0.62 * (pop(t) or 0), rot=-18, key="pump_s")
    if g >= tx:
        s = 1.6 - 0.6 * ease_out((g - tx) / 0.12)
        place(fr, A["x"], 830, VY + 60, s * 0.8, key="x")
def kit_layout(fr, t0, g, scale=1.0, cy=VY, stagger=(0, 0.22, 0.38)):
    place(fr, A["kom"], 300, cy - 10, (pop(g - stagger[0]) or 0) * scale * 0.85, rot=6, key="kom")
    place(fr, A["tpu"], 800, cy - 40, (pop(g - stagger[1]) or 0) * scale * 0.78, rot=-4, key="tpu")
    place(fr, A["lev"], 560, cy + 250 * scale, (pop(g - stagger[2]) or 0) * scale * 0.8, rot=-10, key="lev")
def s_reveal(fr, t, g):
    st = (lines[5]["start"] + 0.0 - lines[5]["start"], W_(37) - lines[5]["start"], W_(38) - lines[5]["start"])
    kit_layout(fr, 0, t, 1.0, VY - 20, st)
def s_hkit(fr, t, g):
    place(fr, pixel_reveal(A["h_kit"], t / 0.3), 540, 500, 1.0, shadow=t > 0.3, key="hkit")
    kit_layout(fr, 0, 10, 0.62, 850)
def single(fr, t, g, img, key, tg, rot):
    z = 1.0 + 0.06 * t
    place(fr, img, 540, VY + 60, (pop(t) or 0) * z * 1.12, rot=rot, key=key)
    place(fr, A[tg], 540, 360, pop(t - 0.08), key=tg)
def s_plug(fr, t, g): single(fr, t, g, A["kom"], "kom", "t_plug", 4)
def s_tpu(fr, t, g): single(fr, t, g, A["tpu"], "tpu", "t_tpu", -3)
def s_lev(fr, t, g):
    for i, (dx, dy, r) in enumerate([(-30, -70, 18), (0, 0, 0), (30, 70, -18)]):
        place(fr, A["lev"], 540 + dx, VY + 60 + dy, (pop(t - 0.12 * i) or 0) * 1.05, rot=r, key="lev")
    place(fr, A["t_lev"], 540, 360, pop(t - 0.08), key="t_lev")
def s_price(fr, t, g):
    kit_layout(fr, 0, 10, 0.72, VY - 40)
    place(fr, A["t_both"], 540, 330, pop(t), key="both")
    tp = W_(64) - 0.05
    if g >= tp:
        s = 1.7 - 0.7 * ease_out((g - tp) / 0.13)
        place(fr, A["price"], 690, 830, s * 0.8, rot=-8, key="price")
        place(fr, A["t_save"], 540, 1020, pop(g - tp - 0.25), key="save", shadow=False)
def s_logo(fr, t, g):
    place(fr, pixel_reveal(A["logo"], t / 0.3), 540, 560, 1.0, shadow=t > 0.3, key="logo")
    place(fr, A["url"], 540, 790, pop(t - 0.15), key="url")
    place(fr, A["down"], 540, 960 + 18 * abs(math.sin(g * 6)), pop(t - 0.3), key="down")
def s_end(fr, t, g):
    place(fr, A["sign"], 540, 560, 0.78 * (pop(t) or 0), key="sign_e")
    ts = W_(70) + 0.2 - lines[11]["start"]
    place(fr, A["stamp"], 540, 640, (1.5 - 0.5 * ease_out((t - ts) / 0.12)) if t >= ts else None, key="stamp")
    place(fr, A["kitline"], 540, 960, pop(t - 0.35), key="kitline", shadow=False)

SC = [  # (start time, fn)
    (0.0, s_sign),
    (W_(5) - 0.06, s_tire),
    (lines[1]["start"], s_hflat),
    (W_(12) - 0.06, s_think),
    (lines[2]["start"], s_walk),
    (lines[3]["start"], s_pump),
    (lines[4]["start"], s_hole),
    (lines[5]["start"], s_reveal),
    (W_(41) - 0.06, s_hkit),
    (lines[6]["start"], s_plug),
    (lines[7]["start"], s_tpu),
    (lines[8]["start"], s_lev),
    (lines[9]["start"], s_price),
    (lines[10]["start"], s_logo),
    (lines[11]["start"], s_end),
]
SC_STARTS = [s for s, _ in SC]

# ---------------------------------------------------------------- captions
CH = [("you're six", 0), ("miles out", 2), ("and your", 4), ("tire", 6), ("just went", 7), ("flat.", 9),
      ("no,", 10), ("seriously.", 11), ("what's the", 12), ("plan?", 14), ("most riders", 15), ("just walk", 17),
      ("it out.", 19), ("i used", 21), ("to think", 23), ("a pump", 25), ("was enough.", 27), ("but a", 29),
      ("pump", 31), ("can't", 32), ("fix a", 33), ("hole.", 35), ("so now", 36), ("i carry", 38), ("this.", 40),
      ("the trail", 41), ("flat fix", 43), ("kit.", 45), ("a plug", 46), ("tool", 47), ("for tubeless", 48),
      ("punctures.", 50), ("a light", 51), ("TPU", 52), ("spare tube.", 53), ("and tire", 55), ("levers", 57),
      ("to swap", 58), ("it fast.", 60), ("all three", 62), ("$41.99", 64), ("at", 65), ("apxbike.com", 66),
      ("don't", 67), ("walk it", 68), ("out.", 70)]
CAPS = []
for i, (txt, wi) in enumerate(CH):
    st = W_(wi) - 0.04
    if txt.startswith("a ") and wi in (46, 51): st -= 0.08  # spoken "A" before plug/light
    if i + 1 < len(CH):
        nxt = W_(CH[i + 1][1]) - 0.04
        last_w = CH[i + 1][1] - 1
        en = nxt if nxt - W_(last_w) < 0.55 else W_(last_w) + 0.38
    else:
        en = T_END
    CAPS.append((st, en, txt))
CAP_IMG = {}
def cap_img(txt):
    if txt not in CAP_IMG:
        f = font(104); sw = 9
        l, t_, r, b = f.getbbox(txt, stroke_width=sw)
        im = Image.new("RGBA", (r - l + 40, b - t_ + 40), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((20 - l, 20 - t_), txt, font=f, fill=(0, 0, 0, 170), stroke_width=sw, stroke_fill=(0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        im.alpha_composite(sh, (0, 6))
        ImageDraw.Draw(im).text((20 - l, 20 - t_), txt, font=f, fill=WHITE, stroke_width=sw, stroke_fill=BLACK)
        CAP_IMG[txt] = im
    return CAP_IMG[txt]
CAP_Y = 1135

# ---------------------------------------------------------------- frame
def render(g):
    fr = paper_frame(g)
    k = max(i for i, s in enumerate(SC_STARTS) if s <= g + 1e-6)
    s0, fn = SC[k]
    fn(fr, g - s0, g)
    if k < 7:
        place(fr, A["chip"], 65 + A["chip"].width / 2, 300, 1.0, shadow=False)
    for st, en, txt in CAPS:
        if st <= g < en:
            ci = cap_img(txt)
            s = 0.9 + 0.1 * ease_out((g - st) / 0.07)
            place(fr, ci, 540, CAP_Y, s, shadow=False)
            break
    # white flash on every visual change
    fi = int(round((g - s0) * FPS))
    if 0 <= fi < 4 and k > 0:
        a = 0.6 if fi < 2 else 0.25
        fr = Image.blend(fr, Image.new("RGBA", fr.size, (255, 255, 255, 255)), a)
    return fr.convert("RGB")

if PREVIEW:
    for tt in PREVIEW:
        render(tt).save(D + f"build/prev_{tt:05.2f}.jpg", quality=88)
    sys.exit(0)

json.dump({"scenes": SC_STARTS, "T_END": T_END, "caps": CAPS}, open(D + "build/timeline.json", "w"), indent=1)
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                       "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                       D + "build/video_noaudio.mp4"], stdin=subprocess.PIPE)
for n in range(NF):
    ff.stdin.write(render(n / FPS).tobytes())
    if n % 60 == 0: print(f"frame {n}/{NF}", flush=True)
ff.stdin.close(); ff.wait()
print("done", NF)
