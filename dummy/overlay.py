"""2D layer: Anton captions, fake-extruded 3D titles with pixel reveal, banners, labels,
crumpled paper, snow/rain/speed lines, glow, white cut flashes. All at 1080x1920 RGB."""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
ANTON = "/tmp/claude-0/s/833245349973/scratchpad/fonts/Anton-Regular.ttf"
RED = (220, 24, 24)
_fc = {}


def font(size):
    if size not in _fc:
        _fc[size] = ImageFont.truetype(ANTON, size)
    return _fc[size]


def paste_rgba(img, rgba, x, y, alpha=1.0):
    """Alpha-composite an RGBA uint8 array onto img (RGB uint8) with top-left at (x, y)."""
    h, w = rgba.shape[:2]
    x, y = int(round(x)), int(round(y))
    xa, ya, xb, yb = max(0, x), max(0, y), min(img.shape[1], x + w), min(img.shape[0], y + h)
    if xb <= xa or yb <= ya:
        return
    src = rgba[ya - y:yb - y, xa - x:xb - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    dst = img[ya:yb, xa:xb].astype(np.float32)
    img[ya:yb, xa:xb] = (dst * (1 - a) + src[..., :3] * a).astype(np.uint8)


def text_rgba(text, size, fill=(255, 255, 255), stroke=10, stroke_fill=(0, 0, 0), shadow=True, box=None, pad=22):
    f = font(size)
    bb = f.getbbox(text, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    m = 40
    im = Image.new("RGBA", (tw + 2 * m + 2 * pad, th + 2 * m + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if box is not None:
        d.rectangle((m, m, m + tw + 2 * pad, m + th + 2 * pad), fill=box + (255,))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((m + pad - bb[0] + 6, m + pad - bb[1] + 10), text, font=f, fill=(0, 0, 0, 170),
                                stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(8))
        im = Image.alpha_composite(sh, im) if box is None else im
        d = ImageDraw.Draw(im)
        if box is not None:
            pass
    d.text((m + pad - bb[0], m + pad - bb[1]), text, font=f, fill=fill + (255,), stroke_width=stroke,
           stroke_fill=stroke_fill + (255,))
    return np.array(im)


# ------------------------------------------------------------------ captions
_cap_cache = {}


def caption(img, text, age, y=864):
    key = text
    if key not in _cap_cache:
        size = 118
        while True:
            r = text_rgba(text, size, stroke=11)
            if r.shape[1] - 80 <= 860 or size < 60:
                break
            size -= 6
        _cap_cache[key] = r
    r = _cap_cache[key]
    s = 1 + 0.28 * max(0, 1 - age / 0.09) ** 2
    if s != 1:
        r = cv2.resize(r, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
    cx = 515
    paste_rgba(img, r, cx - r.shape[1] / 2, y - r.shape[0] / 2)


# ------------------------------------------------------------------ 3D titles
_title_cache = {}


def title_layer(words, key_idx, size=120):
    """White Anton words, black outline, red box behind the keyword."""
    k = (tuple(words), key_idx, size)
    if k in _title_cache:
        return _title_cache[k]
    parts = [text_rgba(w, size, stroke=9, shadow=False, box=(RED if i == key_idx else None), pad=14)
             for i, w in enumerate(words)]
    gap = -50
    tw = sum(p.shape[1] for p in parts) + gap * (len(parts) - 1)
    th = max(p.shape[0] for p in parts)
    canvas = np.zeros((th, tw, 4), np.uint8)
    x = 0
    for p in parts:
        y = (th - p.shape[0]) // 2
        sub = canvas[y:y + p.shape[0], x:x + p.shape[1]]
        a = p[..., 3:4].astype(np.float32) / 255
        sub[..., :3] = (sub[..., :3] * (1 - a) + p[..., :3] * a).astype(np.uint8)
        sub[..., 3] = np.maximum(sub[..., 3], p[..., 3])
        x += p.shape[1] + gap
    _title_cache[k] = canvas
    return canvas


def title3d(img, words, key_idx, cx, cy, age, size=120, maxw=900, depth=10, reveal=0.35, sway=True):
    base = title_layer(words, key_idx, size)
    sc = min(1.0, maxw / base.shape[1])
    if sc < 1:
        base = cv2.resize(base, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    # pixel reveal
    if age < reveal:
        k = max(1, int(48 * (1 - age / reveal) ** 1.5))
        small = cv2.resize(base, (max(1, base.shape[1] // k), max(1, base.shape[0] // k)), interpolation=cv2.INTER_AREA)
        base = cv2.resize(small, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_NEAREST)
    ang = 4.0 * math.sin(age * 2.6) if sway else 0
    sh = 0.08 * math.sin(age * 1.9) if sway else 0
    h, w = base.shape[:2]
    # perspective sway: shrink one side
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    d = h * sh
    dst = np.float32([[0, -d], [w, d], [w, h - d], [0, h + d]])
    M = cv2.getPerspectiveTransform(src, dst)
    pad = int(abs(d)) + 4
    warped = cv2.warpPerspective(base, np.array([[1, 0, 0], [0, 1, pad], [0, 0, 1]]) @ M, (w, h + 2 * pad))
    rot = cv2.getRotationMatrix2D((w / 2, (h + 2 * pad) / 2), ang, 1.0)
    warped = cv2.warpAffine(warped, rot, (w, h + 2 * pad))
    # extrusion: stacked darker copies going down-right
    ext = warped.copy()
    ext[..., :3] = (ext[..., :3] * 0.25).astype(np.uint8)
    x0, y0 = cx - w / 2, cy - (h + 2 * pad) / 2
    for i in range(depth, 0, -1):
        paste_rgba(img, ext, x0 + i * 0.9, y0 + i * 1.3)
    paste_rgba(img, warped, x0, y0)


def pop_text(img, words, key_idx, cx, cy, age, size=130):
    s = 1 + 0.6 * max(0, 1 - age / 0.12) ** 2
    if age < 0:
        return
    base = title_layer(words, key_idx, size)
    r = cv2.resize(base, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
    rot = cv2.getRotationMatrix2D((r.shape[1] / 2, r.shape[0] / 2), -5 + 2 * math.sin(age * 9), 1.0)
    r = cv2.warpAffine(r, rot, (r.shape[1], r.shape[0]))
    ext = r.copy(); ext[..., :3] = (ext[..., :3] * 0.25).astype(np.uint8)
    for i in range(8, 0, -1):
        paste_rgba(img, ext, cx - r.shape[1] / 2 + i, cy - r.shape[0] / 2 + i * 1.3)
    paste_rgba(img, r, cx - r.shape[1] / 2, cy - r.shape[0] / 2)


def banner(img, text, age):
    """Red banner at the top for face shots."""
    r = text_rgba(text, 104, stroke=0, shadow=False, box=RED, pad=26)
    s = 1 + 0.4 * max(0, 1 - age / 0.1) ** 2
    if s != 1:
        r = cv2.resize(r, None, fx=s, fy=s)
    paste_rgba(img, r, 515 - r.shape[1] / 2, 300 - r.shape[0] / 2)


def label(img, text, cx, cy, age, filled=False):
    """Red outlined label (paper beats) or red filled box (slice-open)."""
    if age < 0:
        return
    if filled:
        r = text_rgba(text, 76, stroke=0, shadow=False, box=RED, pad=18)
    else:
        r = text_rgba(text, 76, fill=(20, 20, 20), stroke=0, shadow=False, box=(255, 255, 255), pad=18)
        h, w = r.shape[:2]
        cv2.rectangle(r, (40, 40), (w - 41, h - 41), (RED[0], RED[1], RED[2], 255), 9)
    s = min(1, age / 0.12)
    s = 0.6 + 0.4 * (1 - (1 - s) ** 3)
    r = cv2.resize(r, None, fx=s, fy=s)
    paste_rgba(img, r, cx - r.shape[1] / 2, cy - r.shape[0] / 2)


def leader(img, p0, p1, age):
    if age < 0:
        return
    a = min(1, age / 0.15)
    p1 = (p0[0] + (p1[0] - p0[0]) * a, p0[1] + (p1[1] - p0[1]) * a)
    cv2.line(img, tuple(map(int, p0)), tuple(map(int, p1)), (0, 0, 0), 12, cv2.LINE_AA)
    cv2.line(img, tuple(map(int, p0)), tuple(map(int, p1)), RED, 7, cv2.LINE_AA)
    cv2.circle(img, tuple(map(int, p0)), 13, RED, -1, cv2.LINE_AA)


# ------------------------------------------------------------------ backgrounds
_paper = None


def paper():
    global _paper
    if _paper is None:
        rng = np.random.default_rng(4)
        base = np.full((H, W), 232, np.float32)
        n = np.zeros((H // 8, W // 8), np.float32)
        for k in range(40):   # crease lines
            x0, y0 = rng.uniform(0, W // 8), rng.uniform(0, H // 8)
            ang = rng.uniform(0, np.pi)
            L = rng.uniform(40, 200)
            x1, y1 = x0 + math.cos(ang) * L, y0 + math.sin(ang) * L
            cv2.line(n, (int(x0), int(y0)), (int(x1), int(y1)), float(rng.uniform(-1, 1)), 1, cv2.LINE_AA)
        n = cv2.GaussianBlur(n, (0, 0), 1.2)
        big = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC) * 22
        # facets: large soft shading cells
        cells = rng.uniform(-1, 1, (12, 7)).astype(np.float32)
        cells = cv2.resize(cells, (W, H), interpolation=cv2.INTER_CUBIC) * 9
        fine = rng.normal(0, 3, (H, W)).astype(np.float32)
        p = base + big + cells + fine
        # vignette
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.18 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 4
        p *= v
        img = np.stack([p * 1.0, p * 0.975, p * 0.93], -1)
        _paper = np.clip(img, 0, 255).astype(np.uint8)
    return _paper.copy()


def shadow_ellipse(img, cx, cy, rx, ry, strength=0.35):
    m = np.zeros(img.shape[:2], np.float32)
    cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), ry * 0.6 + 4)
    img[:] = (img.astype(np.float32) * (1 - strength * m[..., None])).astype(np.uint8)


def vgrad(top, bot, h=H, w=W, mid=None, mid_at=0.5):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    top, bot = np.array(top, np.float32), np.array(bot, np.float32)
    if mid is None:
        col = top * (1 - t) + bot * t
    else:
        mid = np.array(mid, np.float32)
        col = np.where(t < mid_at, top * (1 - t / mid_at) + mid * (t / mid_at),
                       mid * (1 - (t - mid_at) / (1 - mid_at)) + bot * ((t - mid_at) / (1 - mid_at)))
    return np.broadcast_to(col[:, None, :] if col.ndim == 2 else col, (h, w, 3)).astype(np.uint8).copy()


# ------------------------------------------------------------------ particles / fx
_P = np.random.default_rng(9).random((500, 4)).astype(np.float32)


def snow(img, t, density=1.0, speed=1.0, bright=230, drift=40):
    n = int(500 * density)
    p = _P[:n]
    x = (p[:, 0] * W + drift * t * (0.5 + p[:, 2]) + 30 * np.sin(t * 1.3 + p[:, 3] * 6)) % W
    y = (p[:, 1] * H + 260 * speed * t * (0.5 + p[:, 2])) % H
    r = (1.5 + p[:, 2] * 4).astype(int)
    for xi, yi, ri, b in zip(x, y, r, p[:, 3]):
        cv2.circle(img, (int(xi), int(yi)), int(ri), (int(bright * (0.7 + 0.3 * b)),) * 3, -1, cv2.LINE_AA)


def rain(img, t, density=1.0):
    n = int(400 * density)
    p = _P[:n]
    x = (p[:, 0] * W + 300 * t) % W
    y = (p[:, 1] * H + 2600 * t * (0.7 + 0.3 * p[:, 2])) % H
    for xi, yi, b in zip(x, y, p[:, 3]):
        L = 40 + 40 * b
        cv2.line(img, (int(xi), int(yi)), (int(xi - L * 0.18), int(yi - L)), (150, 175, 210), 2, cv2.LINE_AA)


def speed_lines(img, t, strength=1.0):
    rng = np.random.default_rng(int(t * 30))
    over = np.zeros_like(img)
    for _ in range(int(26 * strength)):
        y = rng.uniform(0, H); x = rng.uniform(-200, W)
        L = rng.uniform(150, 500)
        cv2.line(over, (int(x), int(y)), (int(x + L), int(y)), (255, 255, 255), int(rng.uniform(2, 5)), cv2.LINE_AA)
    img[:] = np.clip(img.astype(np.int16) + (over * 0.35).astype(np.int16), 0, 255).astype(np.uint8)


def glow(img, cx, cy, r, strength=1.0, color=(255, 248, 225)):
    pad = int(r * 3)
    x0, y0 = int(cx) - pad, int(cy) - pad
    yy, xx = np.mgrid[0:2 * pad, 0:2 * pad].astype(np.float32)
    d2 = ((xx - pad) ** 2 + (yy - pad) ** 2) / (r * r)
    g = (np.exp(-d2) + 0.35 * np.exp(-d2 / 6)) * strength
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W, x0 + 2 * pad), min(H, y0 + 2 * pad)
    if xb <= xa or yb <= ya:
        return
    g = g[ya - y0:yb - y0, xa - x0:xb - x0, None] * np.array(color, np.float32)
    img[ya:yb, xa:xb] = np.clip(img[ya:yb, xa:xb].astype(np.float32) + g, 0, 255).astype(np.uint8)


def beam_cone(img, apex, direction_deg, length, spread_deg, strength=0.5):
    over = np.zeros(img.shape[:2], np.float32)
    a = math.radians(direction_deg)
    s = math.radians(spread_deg)
    p0 = apex
    p1 = (apex[0] + length * math.cos(a - s), apex[1] + length * math.sin(a - s))
    p2 = (apex[0] + length * math.cos(a + s), apex[1] + length * math.sin(a + s))
    cv2.fillConvexPoly(over, np.array([p0, p1, p2], np.int32), 1.0)
    over = cv2.GaussianBlur(over, (0, 0), 25)
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]].astype(np.float32)
    d = np.sqrt((xx - apex[0]) ** 2 + (yy - apex[1]) ** 2)
    over *= np.exp(-d / (length * 0.6))
    img[:] = np.clip(img.astype(np.float32) + over[..., None] * strength * np.array([255, 245, 220]), 0, 255).astype(np.uint8)


def flash(img, amount):
    if amount > 0:
        img[:] = (img.astype(np.float32) * (1 - amount) + 255 * amount).astype(np.uint8)
