#!/usr/bin/env python3
"""APX BIKE winter headlight ad (Fenix BC15R) - procedural renderer.

Builds every frame in code (numpy + PIL): a night MTB trail seen from the bars,
lit by a cut-off headlight beam, with snow, slush, frost and breath fog.
Frames are piped as raw RGB into ffmpeg.

Usage:
  python3 render.py --assets DIR --out OUT.mp4 --audio AUDIO.wav
  python3 render.py --assets DIR --stills 0.5,1.6 --stilldir DIR   (preview frames)
"""
import argparse, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 30
DUR = 17.0
HW, HH = W // 2, H // 2          # half-res scene buffer
HOR = 380                        # horizon row (half-res)
F_HALF = 450.0                   # focal length (half-res px)
F_FULL = F_HALF * 2
CAM_H = 1.6                      # camera height (m)

ACCENT = (255, 184, 0)           # amber: the colour of the beam, not red/green
FONT_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_XB = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
FONT_SB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

rng = np.random.default_rng(7)

# --------------------------------------------------------------------------- timeline
# Scenes
#  0.0-1.2  pitch-black trail                    (hook: before)
#  1.2-3.0  light snaps on, trail lit            (hook: after)
#  3.0-7.0  weak light, slush, roots             (problem)
#  7.0-11.2 product hero + spec callouts          (fix)
# 11.2-14.0 full beam, riding faster              (payoff)
# 14.0-17.0 CTA
SNAP = 1.2

CAPTIONS = [
    # start, end, tokens, accent-token indices
    (0.10, 1.20, ["DARK", "BY", "5PM?"], {2}),
    (1.25, 3.00, ["NOT", "ANYMORE."], {1}),
    (3.05, 4.30, ["WET", "ROOTS."], {1}),
    (4.30, 5.60, ["HIDDEN", "SLUSH."], {1}),
    (5.60, 7.00, ["ZERO", "WARNING."], {0}),
    (7.05, 8.40, ["400", "LUMENS."], {0}),
    (8.40, 9.80, ["RAIN?", "IP66."], {1}),
    (9.80, 11.20, ["USB-C", "RECHARGE."], {0}),
    (11.25, 12.60, ["UP TO", "31.5 HRS."], {1}),
    (12.60, 14.00, ["RIDE", "AFTER", "DARK."], {2}),
]


def speed(t):
    if t < 3.0:
        return 2.6
    if t < 7.0:
        return 2.0
    return 5.5


_cz = np.cumsum([speed(i / 240.0) / 240.0 for i in range(int(DUR * 240) + 2)])


def cam_z(t):
    return float(_cz[min(int(t * 240), len(_cz) - 1)])


def trail_center(z):
    return 0.9 * np.sin(z * 0.07) + 0.45 * np.sin(z * 0.19 + 1.3)


# --------------------------------------------------------------------------- textures
def tile_noise(n, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells, cells)).astype(np.float32)
    big = np.tile(g, (3, 3))
    im = Image.fromarray(np.ascontiguousarray(big, dtype=np.float32), mode="F").resize((3 * n, 3 * n), Image.BICUBIC)
    a = np.asarray(im)[n:2 * n, n:2 * n]
    return a


def fbm(n, seed):
    acc = np.zeros((n, n), np.float32)
    amp, tot = 1.0, 0.0
    for i, c in enumerate([8, 16, 32, 64, 128]):
        acc += amp * tile_noise(n, c, seed + i)
        tot += amp
        amp *= 0.55
    acc /= tot
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    return acc.astype(np.float32)


TN = 1024
NOISE_A = fbm(TN, 11)
NOISE_B = fbm(TN, 101)
NOISE_C = fbm(TN, 202)


def tex(arr, u, v):
    iu = (u * 64).astype(np.int32) & (TN - 1)
    iv = (v * 64).astype(np.int32) & (TN - 1)
    return arr[iu, iv]


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# per-row geometry for the ground (half-res)
ys = np.arange(HH, dtype=np.float32)[:, None]
xs = np.arange(HW, dtype=np.float32)[None, :]

# trees: (world z, world x offset from trail, trunk width, bark tint)
TREES = []
for i in range(420):
    zt = i * 0.95 + rng.random() * 0.9
    side = -1 if rng.random() < 0.5 else 1
    off = side * (1.9 + rng.random() ** 1.6 * 7.0)
    TREES.append((zt, off, 0.12 + rng.random() * 0.28, 0.8 + rng.random() * 0.5))
TREES = np.array(TREES, np.float32)
TREE_PERIOD = 420 * 0.95


# --------------------------------------------------------------------------- beam model
def beam_light(xw_rel, z, height, mode, on, t):
    """Light reaching a point. xw_rel: lateral m from camera, z depth m, height m."""
    a = xw_rel / np.maximum(z, 0.3)
    if mode == "weak":
        prof = np.exp(-(a / 0.13) ** 2)
        P = 1.5 * (0.82 + 0.18 * math.sin(t * 37) * math.sin(t * 11.3))
        if (t * 7.3) % 1.0 < 0.07:     # occasional flicker dip
            P *= 0.35
        reach = 3.6
    else:
        prof = np.exp(-(a / 0.50) ** 2) * 0.75 + np.exp(-(a / 0.18) ** 2) * 0.5
        P = 3.4
        reach = 12.0
    near = (z / (z + 2.2)) ** 1.6                    # cut-off beam: hotspot ahead, not at the wheel
    fall = near / (1.0 + (z / reach) ** 2)
    # cut-off beam: light comes from ~1.1 m and is aimed down, little above ~1.3 m
    cut = np.exp(-(np.maximum(0, height - 1.25 - 0.02 * z) / (0.55 + 0.05 * z)) ** 2)
    return on * P * prof * fall * cut


AMB = np.array([0.0016, 0.0026, 0.0055], np.float32)     # cold moonless ambient


def render_trail(t, mode, on, shake=0.0):
    """Linear-light half-res scene (HH, HW, 3) float32 plus camera info."""
    cz = cam_z(t)
    camx = float(trail_center(cz + 2.5))
    hor = HOR + shake
    dy = np.maximum(ys - hor, 0.5)
    z = np.minimum(F_HALF * CAM_H / dy, 80.0)          # (HH,1)
    xr = (xs - HW / 2) * z / F_HALF                     # lateral rel. camera
    xw = xr + camx
    zw = z + cz
    zwb = np.broadcast_to(zw, xr.shape)

    nA = tex(NOISE_A, zwb * 0.35, xw * 0.35)
    nB = tex(NOISE_B, zwb * 1.6, xw * 1.6)
    nC = tex(NOISE_C, zwb * 6.0, xw * 6.0)
    nP = tex(NOISE_B, zwb * 0.22 + 7.0, xw * 0.5 + 3.0)

    d = np.abs(xw - trail_center(zwb))
    trail = smooth(1.05, 0.75, d + 0.35 * (nA - 0.5))
    snow = smooth(1.3, 2.2, d + 0.9 * (nA - 0.5)) * smooth(0.45, 0.62, nB)

    mud = np.stack([0.26, 0.19, 0.14]) * (0.55 + 0.7 * nB[..., None]) * (0.8 + 0.4 * nC[..., None])
    litter = np.stack([0.20, 0.15, 0.11]) * (0.6 + 0.8 * nC[..., None])
    snowc = np.stack([0.80, 0.84, 0.90]) * (0.85 + 0.25 * nC[..., None])
    slushc = np.stack([0.50, 0.53, 0.56]) * (0.8 + 0.3 * nC[..., None])

    alb = litter * (1 - snow[..., None]) + snowc * snow[..., None]
    slush = trail * smooth(0.55, 0.70, nB * 0.6 + nA * 0.4) * (1.0 if mode == "weak" else 0.7)
    trailc = mud * (1 - slush[..., None]) + slushc * slush[..., None]
    # roots crossing the trail
    r = np.sin(zwb * 1.9 + 4.0 * nA) * smooth(0.45, 0.65, nB)
    root = trail * smooth(0.93, 0.985, r)
    trailc = trailc * (1 - root[..., None]) + np.stack([0.11, 0.075, 0.05]) * root[..., None]
    alb = alb * (1 - trail[..., None]) + trailc * trail[..., None]
    puddle = trail * smooth(0.66, 0.72, nP)
    alb = alb * (1 - 0.75 * puddle[..., None])

    L = beam_light(xr, z, 0.0, mode, on, t)                       # (HH,HW)
    tint = np.array([1.0, 0.86, 0.62] if mode == "weak" else [1.0, 0.98, 0.95], np.float32)
    col = alb * (AMB + L[..., None] * tint)
    # wet sheen / puddle reflections of the beam
    spec = (0.25 + 1.6 * puddle + 0.35 * slush) * L * np.exp(-(xr / (0.25 + 0.08 * z)) ** 2) * (0.5 + nC)
    col += spec[..., None] * tint * 0.35
    # distance fog
    fogk = np.exp(-z / 26.0)[..., None]
    fogc = AMB * 0.9 + np.array([0.05, 0.055, 0.065], np.float32) * on * (0.4 if mode == "weak" else 1.0)
    col = col * fogk + fogc * (1 - fogk)

    # sky
    sky_rows = int(max(0, min(HH, math.ceil(hor))))
    if sky_rows > 0:
        g = np.linspace(0, 1, sky_rows, dtype=np.float32)[:, None, None]
        sky = np.array([0.002, 0.003, 0.007]) * (1 - g) + np.array([0.008, 0.011, 0.020]) * g
        col[:sky_rows] = sky + fogc * 0.3 * g

    # trees, far to near
    zr = ((TREES[:, 0] - cz) % TREE_PERIOD)
    order = np.argsort(-zr)
    rows = np.arange(HH, dtype=np.float32)
    for k in order:
        zt = zr[k]
        if zt < 0.9 or zt > 70:
            continue
        zwt = zt + cz
        tx = float(trail_center(zwt)) + TREES[k, 1] - camx
        sx = HW / 2 + tx * F_HALF / zt
        wpx = TREES[k, 2] * F_HALF / zt
        if sx + wpx < 0 or sx - wpx > HW:
            continue
        base = hor + F_HALF * CAM_H / zt
        x0, x1 = int(max(0, sx - wpx)), int(min(HW, sx + wpx + 1))
        y1 = int(min(HH, base))
        if x1 <= x0 or y1 <= 0:
            continue
        hy = (base - rows[:y1]) * zt / F_HALF                     # height above ground
        Lt = beam_light(np.float32(tx), np.float32(zt), hy, mode, on, t)
        bark = np.array([0.17, 0.14, 0.12], np.float32) * TREES[k, 3]
        colv = bark * (AMB + Lt[:, None] * tint * 0.9)
        # snow cling at the base, frost on the windward side
        sn = np.clip(1 - hy / 0.35, 0, 1)[:, None]
        colv = colv * (1 - sn) + np.array([0.7, 0.75, 0.82]) * (AMB + Lt[:, None] * tint) * sn
        fk = math.exp(-zt / 26.0)
        colv = colv * fk + fogc * (1 - fk)
        u = (np.arange(x0, x1, dtype=np.float32) - sx) / max(wpx, 0.5)
        shade = (0.55 + 0.45 * np.sqrt(np.clip(1 - u * u, 0, 1)))[None, :, None]
        col[:y1, x0:x1] = colv[:, None, :] * shade
    return col, cz, camx


# --------------------------------------------------------------------------- particles
NP = 1400
P0 = np.stack([rng.uniform(-7, 7, NP), rng.uniform(0, 4.5, NP),
               rng.uniform(0, 24, NP), rng.uniform(0.6, 1.4, NP)], 1).astype(np.float32)

SPRITES = {}


def sprite(r):
    r = int(max(1, min(r, 14)))
    if r not in SPRITES:
        s = 2 * r + 1
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        SPRITES[r] = np.exp(-(xx * xx + yy * yy) / (0.5 * r * r + 0.6))
    return SPRITES[r]


def add_snow(lin, t, mode, on, cz, heavy=False, uniform=None):
    fall = 1.6 if heavy else 0.75
    drift = 1.1 if heavy else 0.45
    x = (P0[:, 0] + drift * t * P0[:, 3] + 7) % 14 - 7
    y = (P0[:, 1] - fall * t * P0[:, 3]) % 4.5
    z = (P0[:, 2] - cz) % 24 + 0.4
    sx = W / 2 + x * F_FULL / z
    sy = HOR * 2 - (y - CAM_H) * F_FULL / z
    if uniform is None:
        b = beam_light(x, z, y, mode, on, t) * 1.8 + 0.03
    else:
        b = uniform * np.exp(-z / 14.0) + 0.02
    rad = np.clip(0.022 * F_FULL / z, 1, 14)
    n = NP if heavy else NP * 2 // 3
    for i in range(n):
        r = int(rad[i])
        cx, cy = int(sx[i]), int(sy[i])
        if cx < -r or cx >= W + r or cy < -r or cy >= H + r or b[i] < 0.02:
            continue
        sp = sprite(r)
        if heavy:   # sleet streaks: stretch vertically
            sp = np.repeat(sp, 3, axis=0)
        h_, w_ = sp.shape
        x0, y0 = cx - w_ // 2, cy - h_ // 2
        xa, ya = max(0, x0), max(0, y0)
        xb, yb = min(W, x0 + w_), min(H, y0 + h_)
        if xb <= xa or yb <= ya:
            continue
        lin[ya:yb, xa:xb] += (sp[ya - y0:yb - y0, xa - x0:xb - x0] * (b[i] * 0.9))[..., None]


# breath fog sprite
def make_fog():
    n = tile_noise(512, 10, 5) * 0.6 + tile_noise(512, 24, 6) * 0.4
    yy, xx = np.mgrid[-1:1:512j, -1:1:512j]
    m = np.exp(-(xx ** 2 + (yy * 1.3) ** 2) * 2.5)
    f = np.clip(n * 1.6 - 0.45, 0, 1) * m
    im = Image.fromarray((f * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))
    return np.asarray(im).astype(np.float32) / 255.0


FOG = make_fog()


def add_breath(lin, t, t0, strength):
    age = t - t0
    if age < 0 or age > 1.4:
        return
    a = math.sin(min(1, age / 1.4) * math.pi) ** 1.5 * strength
    sc = 1.3 + age * 0.9
    size = int(560 * sc)
    im = Image.fromarray((FOG * 255).astype(np.uint8)).resize((size, int(size * 0.8)), Image.BILINEAR)
    f = np.asarray(im).astype(np.float32) / 255.0
    cx, cy = W // 2 + int(age * 40), int(1500 - age * 260)
    h_, w_ = f.shape
    x0, y0 = cx - w_ // 2, cy - h_ // 2
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w_), min(H, y0 + h_)
    lin[ya:yb, xa:xb] += f[ya - y0:yb - y0, xa - x0:xb - x0][..., None] * a * np.array([0.55, 0.58, 0.62])


# --------------------------------------------------------------------------- post
def blur_small(a, r, passes=3):
    for _ in range(passes):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge"), axis=ax)
            if ax == 0:
                a = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
            else:
                a = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return a


def upscale(col):
    out = np.empty((H, W, 3), np.float32)
    for c in range(3):
        out[..., c] = np.asarray(Image.fromarray(np.ascontiguousarray(col[..., c], dtype=np.float32), mode="F").resize((W, H), Image.BILINEAR))
    return out


def bloom(lin, k=0.6, thr=0.7):
    s = lin[::8, ::8]
    s = np.maximum(s - thr, 0)
    s = blur_small(s, 6)
    s = upscale_small(s)
    return lin + s * k


def upscale_small(s):
    out = np.empty((H, W, 3), np.float32)
    for c in range(3):
        out[..., c] = np.asarray(Image.fromarray(np.ascontiguousarray(s[..., c], dtype=np.float32), mode="F").resize((W, H), Image.BILINEAR))
    return out


VIGN = None


def tonemap(lin, exposure=1.0):
    global VIGN
    if VIGN is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2
        VIGN = np.clip(1 - 0.55 * r, 0.25, 1)[..., None].astype(np.float32)
    x = lin * exposure * VIGN
    x = 1 - np.exp(-x * 1.15)
    # cool split-tone: lift shadows toward blue
    x = x + np.array([0.0, 0.002, 0.008], np.float32) * (1 - x)
    x = np.power(np.clip(x, 0, 1), 1 / 2.2)
    return (x * 255 + 0.5).astype(np.uint8)


GRAIN = [rng.normal(0, 2.0, (H, W, 1)).astype(np.float32) for _ in range(6)]


def grain(img, i):
    return np.clip(img.astype(np.float32) + GRAIN[i % 6], 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------- assets
class Assets:
    def __init__(self, d):
        def load(n):
            im = Image.open(os.path.join(d, n)).convert("RGBA")
            return im.crop(im.getchannel("A").getbbox())
        self.front = load("fx-bc15r-9136908.png")     # lens toward camera
        self.angle = load("fx-bc15r-6367204.png")     # 3/4 view on mount
        self.usb = load("fx-bc15r-5324981.png")       # USB-C port + cable
        self.cache = {}

    def scaled(self, name, w):
        key = (name, int(w))
        if key not in self.cache:
            im = getattr(self, name)
            h = int(im.height * w / im.width)
            self.cache[key] = im.resize((int(w), h), Image.LANCZOS)
        return self.cache[key]


def font(path, size, _c={}):
    k = (path, size)
    if k not in _c:
        _c[k] = ImageFont.truetype(path, size)
    return _c[k]


_word_cache = {}


def word_img(text, size, color):
    k = (text, size, color)
    if k in _word_cache:
        return _word_cache[k]
    f = font(FONT_BLACK, size)
    bb = f.getbbox(text, stroke_width=10)
    pad = 30
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((pad - bb[0] + 4, pad - bb[1] + 10), text, font=f, fill=(0, 0, 0, 200),
                                stroke_width=12, stroke_fill=(0, 0, 0, 200))
    shadow = shadow.filter(ImageFilter.GaussianBlur(9))
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.alpha_composite(shadow)
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=f, fill=color + (255,),
                            stroke_width=10, stroke_fill=(8, 10, 14, 255))
    _word_cache[k] = (im, pad, bb[3] - bb[1])
    return _word_cache[k]


CAP_CX, CAP_CY, CAP_MAXW = 530, 1230, 800


def draw_captions(canvas, t):
    for (t0, t1, toks, acc) in CAPTIONS:
        if not (t0 <= t < t1):
            continue
        size = 128
        space = 30
        while True:
            imgs = [word_img(w, size, ACCENT if i in acc else (255, 255, 255)) for i, w in enumerate(toks)]
            widths = [im.width - 2 * p for im, p, _ in imgs]
            total = sum(widths) + space * (len(toks) - 1)
            if total <= CAP_MAXW or size <= 70:
                break
            size -= 6
        step = min(0.16, (t1 - t0) / (len(toks) + 1))
        x = CAP_CX - total / 2
        for i, (im, pad, th) in enumerate(imgs):
            age = t - (t0 + i * step)
            if age >= 0:
                s = 1 + 0.32 * (1 - min(1, age / 0.10)) ** 2
                fade_out = min(1, (t1 - t) / 0.06)
                wi = im if s == 1 else im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
                if fade_out < 1:
                    wi = wi.copy()
                    wi.putalpha(wi.getchannel("A").point(lambda v: int(v * fade_out)))
                cx = x + widths[i] / 2
                canvas.alpha_composite(wi, (int(cx - wi.width / 2), int(CAP_CY - wi.height / 2)))
            x += widths[i] + space


def glow_behind(im, radius, color, strength):
    a = im.getchannel("A")
    big = Image.new("L", (im.width + 4 * radius, im.height + 4 * radius), 0)
    big.paste(a, (2 * radius, 2 * radius))
    big = big.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * strength)))
    g = Image.new("RGBA", big.size, color + (0,))
    g.putalpha(big)
    return g


def rounded_chip(text_big, text_small, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=26, fill=(10, 16, 28, 215), outline=ACCENT + (255,), width=4)
    fb = font(FONT_BLACK, 60)
    fs = font(FONT_SB, 30)
    bb = d.textbbox((0, 0), text_big, font=fb)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], 22 - bb[1]), text_big, font=fb, fill=ACCENT + (255,))
    bb = d.textbbox((0, 0), text_small, font=fs)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], 100 - bb[1]), text_small, font=fs, fill=(225, 232, 240, 255))
    return im


# --------------------------------------------------------------------------- scenes
LAMP_W = 300


def lamp_geom(A):
    lamp = A.scaled("front", LAMP_W)
    x0, y0 = W // 2 - lamp.width // 2, 1850 - lamp.height
    return lamp, x0, y0, x0 + int(lamp.width * 0.205), y0 + int(lamp.height * 0.265)


def handlebar_overlay(canvas, A, on, mode):
    """POV cockpit: bar silhouette + the BC15R mounted, lens glowing."""
    lamp, x0, y0, lx, ly = lamp_geom(A)
    by = y0 + int(lamp.height * 0.80)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((-60, by - 34, W + 60, by + 34), radius=34, fill=(12, 13, 15, 255))
    d.rounded_rectangle((-60, by - 30, W + 60, by - 18), radius=6, fill=(40, 43, 48, 255))
    if on <= 0:   # switched off: the lens is not glowing, body barely visible
        lamp = Image.merge("RGBA", [c.point(lambda v: int(v * 0.3)) for c in lamp.split()[:3]] + [lamp.getchannel("A")])
    canvas.alpha_composite(lamp, (x0, y0))


def lens_glow(lin, cx, cy, amount, rad=70):
    if amount <= 0:
        return
    r = int(rad * 3)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    g = np.exp(-(xx * xx + yy * yy) / (2 * rad * rad)) + 0.6 * np.exp(-(xx * xx + yy * yy) / (2 * (rad * 0.25) ** 2))
    g += 0.25 * np.exp(-(yy * yy) / 30.0) * np.exp(-np.abs(xx) / (rad * 2.5))   # horizontal streak
    x0, y0 = cx - r, cy - r
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + 2 * r + 1), min(H, y0 + 2 * r + 1)
    lin[ya:yb, xa:xb] += g[ya - y0:yb - y0, xa - x0:xb - x0][..., None] * amount * np.array([1.0, 0.97, 0.92])


def trail_frame(t, A, fi, mode, on, exposure=1.0, shake=0.0, breath=None, heavy=False):
    col, cz, camx = render_trail(t, mode, on, shake)
    lin = upscale(col)
    add_snow(lin, t, mode, on, cz, heavy=heavy)
    if breath:
        for (t0, s) in breath:
            add_breath(lin, t, t0, s * (on if on > 0 else 0.08))
    # lamp position in screen (lens of the mounted lamp)
    _, _, _, lx, ly = lamp_geom(A)
    lens_glow(lin, lx, ly, on * (0.25 if mode == "weak" else 1.4), rad=40)
    lin = bloom(lin, k=0.9 if mode != "weak" else 0.5)
    img = tonemap(lin, exposure)
    canvas = Image.fromarray(grain(img, fi)).convert("RGBA")
    handlebar_overlay(canvas, A, on, mode)
    # re-add lens hotspot over the lamp body
    if on > 0:
        hot = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(hot).ellipse((40, 40, 120, 120), fill=(255, 250, 235, int(min(255, 255 * on * (0.35 if mode == "weak" else 1)))))
        hot = hot.filter(ImageFilter.GaussianBlur(14))
        canvas.alpha_composite(hot, (lx - 80, ly - 80))
    return canvas


_BG = {}


def blurred_bg(A, key, dim):
    if key not in _BG:
        col, cz, camx = render_trail(2.4, "full", 1.0)
        lin = upscale(col)
        img = tonemap(lin, 1.0)
        im = Image.fromarray(img).filter(ImageFilter.GaussianBlur(28))
        arr = np.asarray(im).astype(np.float32) / 255.0
        _BG[key] = np.power(arr, 2.2) * dim
    return _BG[key].copy()


def hero_frame(t, A, fi):
    lt = t - 7.0
    lin = blurred_bg(A, "hero", 0.35)
    add_snow(lin, t, "full", 1.0, cam_z(t) * 0.3, uniform=0.55)
    # product: front view until 9.8, then USB-C view
    use_usb = t >= 9.8
    name = "usb" if use_usb else "front"
    pw = 700 if not use_usb else 760
    s = 1.0 + 0.04 * math.sin(lt * 1.3)
    ent = min(1, lt / 0.35) if not use_usb else min(1, (t - 9.8) / 0.25)
    ease = 1 - (1 - ent) ** 3
    pw_t = pw * (0.82 + 0.18 * ease) * s
    prod = A.scaled(name, int(pw_t))
    px = W // 2 - prod.width // 2 - 10
    py = int(620 - prod.height / 2 + (1 - ease) * 60)
    # lens glow (front view: lens sits left-centre of cutout)
    if not use_usb:
        lx = px + int(prod.width * 0.205)
        ly = py + int(prod.height * 0.265)
        pulse = 1.8 * ease + 0.25 * math.sin(lt * 6)
        flash = 4.0 * math.exp(-lt * 7)
        lens_glow(lin, lx, ly, pulse + flash, rad=110)
    lin = bloom(lin, k=0.8)
    img = tonemap(lin, 1.0)
    canvas = Image.fromarray(grain(img, fi)).convert("RGBA")
    halo = glow_behind(prod, 40, (150, 190, 235), 1.2)
    canvas.alpha_composite(halo, (px - 80, py - 80))
    if ent < 1:
        prod = prod.copy()
        prod.putalpha(prod.getchannel("A").point(lambda v: int(v * ent)))
    canvas.alpha_composite(prod, (px, py))
    if not use_usb:
        # lens hotspot on top of the product so it reads as switched on
        lx = px + int(prod.width * 0.205)
        ly = py + int(prod.height * 0.265)
        hot = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
        ImageDraw.Draw(hot).ellipse((80, 80, 220, 220), fill=(255, 252, 240, int(235 * ease)))
        hot = hot.filter(ImageFilter.GaussianBlur(22))
        canvas.alpha_composite(hot, (lx - 150, ly - 150))
        # spec callouts with leader lines
        chips = [
            (7.25, "400 LM", "cut-off beam", (95, 1000), (lx, ly + 40)),
            (7.55, "IP66", "water-resistant", (370, 1000), (px + int(prod.width * 0.62), py + int(prod.height * 0.45))),
            (7.85, "109 g", "tool-free mount", (645, 1000), (px + int(prod.width * 0.45), py + int(prod.height * 0.88))),
        ]
        d = ImageDraw.Draw(canvas)
        for (ct, big, small, (cx, cy), anchor) in chips:
            a = (t - ct) / 0.18
            if a <= 0:
                continue
            a = min(1, a)
            chip = rounded_chip(big, small, 260, 150)
            top = (cx + 130, cy)
            end = (int(anchor[0] + (top[0] - anchor[0]) * (1 - a)), int(anchor[1] + (top[1] - anchor[1]) * (1 - a)))
            d.line([anchor, (int(top[0] + (anchor[0] - top[0]) * (1 - a)), int(top[1] + (anchor[1] - top[1]) * (1 - a)))],
                   fill=ACCENT + (255,), width=4)
            d.ellipse((anchor[0] - 9, anchor[1] - 9, anchor[0] + 9, anchor[1] + 9), fill=ACCENT + (255,))
            if a < 1:
                chip.putalpha(chip.getchannel("A").point(lambda v: int(v * a)))
            canvas.alpha_composite(chip, (cx, int(cy + (1 - a) * 40)))
    else:
        chip = rounded_chip("USB-C", "2600 mAh built-in", 340, 150)
        a = min(1, (t - 9.95) / 0.18)
        if a > 0:
            chip.putalpha(chip.getchannel("A").point(lambda v: int(v * a)))
            canvas.alpha_composite(chip, (W // 2 - 170 - 10, 1000))
    # white flash on the cut in
    if lt < 0.12:
        canvas.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * (1 - lt / 0.12)))))
    return canvas


def cta_frame(t, A, fi):
    lt = t - 14.0
    lin = blurred_bg(A, "cta", 0.22)
    add_snow(lin, t, "full", 1.0, cam_z(t) * 0.3, uniform=0.4)
    ease = 1 - (1 - min(1, lt / 0.4)) ** 3
    prod = A.scaled("angle", 700)
    px = W // 2 - prod.width // 2 - 10
    py = int(330 + (1 - ease) * 80)
    lx, ly = px + int(prod.width * 0.10), py + int(prod.height * 0.42)
    lens_glow(lin, lx, ly, 1.6 * ease, rad=90)
    lin = bloom(lin, k=0.8)
    canvas = Image.fromarray(grain(tonemap(lin, 1.0), fi)).convert("RGBA")
    canvas.alpha_composite(glow_behind(prod, 36, (150, 190, 235), 1.1), (px - 72, py - 72))
    p2 = prod.copy()
    p2.putalpha(p2.getchannel("A").point(lambda v: int(v * ease)))
    canvas.alpha_composite(p2, (px, py))
    d = ImageDraw.Draw(canvas)

    def centered(text, f, y, fill, a, stroke=0):
        bb = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
        x = 530 - (bb[2] - bb[0]) / 2 - bb[0]
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((x, y - bb[1]), text, font=f, fill=fill + (int(255 * a),),
                                   stroke_width=stroke, stroke_fill=(8, 10, 14, int(255 * a)))
        canvas.alpha_composite(layer)

    a1 = min(1, max(0, (lt - 0.25) / 0.2))
    a2 = min(1, max(0, (lt - 0.55) / 0.2))
    a3 = min(1, max(0, (lt - 0.85) / 0.2))
    centered("apxbike.com", font(FONT_BLACK, 124), 960, ACCENT, a1, stroke=6)
    centered("Fenix BC15R  ·  $36.49", font(FONT_XB, 66), 1130, (255, 255, 255), a2, stroke=4)
    centered("400 lm  ·  USB-C  ·  IP66", font(FONT_SB, 44), 1235, (200, 210, 225), a3, stroke=3)
    return canvas


def frame_at(t, A, fi):
    if t < 3.0:
        if t < SNAP:
            on, expo, shake = 0.0, 0.55, 0.0
        else:
            k = (t - SNAP)
            on = min(1.0, k / 0.05)
            expo = 1.0 + 1.6 * math.exp(-k * 6)
            shake = 6 * math.exp(-k * 10) * math.sin(k * 90)
        return trail_frame(t, A, fi, "full", on, expo, shake, breath=[(0.35, 0.6), (1.7, 1.0)])
    if t < 7.0:
        im = trail_frame(t, A, fi, "weak", 1.0, 1.0, breath=[(4.6, 0.7)], heavy=True)
        if t < 3.08:   # hard flicker cut
            im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 230)))
        return im
    if t < 11.2:
        return hero_frame(t, A, fi)
    if t < 14.0:
        k = t - 11.2
        expo = 1.0 + 0.8 * math.exp(-k * 8)
        return trail_frame(t, A, fi, "full", 1.0, expo, 3 * math.sin(t * 9) * 0.5, breath=[(12.0, 0.8)])
    return cta_frame(t, A, fi)


def render_full(t, A, fi):
    canvas = frame_at(t, A, fi)
    draw_captions(canvas, t)
    if t > DUR - 0.25:   # fade out the last few frames
        a = (t - (DUR - 0.25)) / 0.25
        canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(200 * a))))
    return canvas.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--out")
    ap.add_argument("--audio")
    ap.add_argument("--stills")
    ap.add_argument("--stilldir", default=".")
    a = ap.parse_args()
    A = Assets(a.assets)
    if a.stills:
        os.makedirs(a.stilldir, exist_ok=True)
        for s in a.stills.split(","):
            t = float(s)
            render_full(t, A, int(t * FPS)).save(os.path.join(a.stilldir, f"still_{t:05.2f}.jpg"), quality=90)
        return
    n = int(round(DUR * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    if a.audio:
        cmd += ["-i", a.audio, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        p.stdin.write(render_full(t, A, i).tobytes())
        if i % 30 == 0:
            print(f"frame {i}/{n}", file=sys.stderr, flush=True)
    p.stdin.close()
    sys.exit(p.wait())


if __name__ == "__main__":
    main()
