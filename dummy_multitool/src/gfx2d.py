"""2D compositing helpers: paper background, Anton text, fake-3D sprites, captions, labels."""
import math
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, 'assets', 'Anton-Regular.ttf')
W, H = 1080, 1920
RED = (36, 36, 222)
_fonts = {}


def font(sz):
    if sz not in _fonts:
        _fonts[sz] = ImageFont.truetype(FONT, sz)
    return _fonts[sz]


def text_rgba(txt, sz, fill=(255, 255, 255), stroke=(0, 0, 0), sw=8, box=None, pad=(26, 14), shadow=0):
    """Returns RGBA (BGRA order) numpy. box = BGR color of a rectangle behind the text."""
    f = font(sz)
    l, t, r, b = f.getbbox(txt, stroke_width=sw)
    tw, th = r - l, b - t
    px, py = (pad if box is not None else (sw + 4, sw + 4))
    Wd, Hd = tw + 2 * px + shadow, th + 2 * py + shadow
    im = Image.new('RGBA', (Wd, Hd), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if box is not None:
        bb = (box[2], box[1], box[0], 255)
        d.rectangle([shadow, shadow, Wd - 1, Hd - 1], fill=(0, 0, 0, 255))
        d.rectangle([0, 0, Wd - 1 - shadow, Hd - 1 - shadow], fill=bb)
    elif shadow:
        d.text((px - l + shadow, py - t + shadow), txt, font=f, fill=(0, 0, 0, 200), stroke_width=sw, stroke_fill=(0, 0, 0, 200))
    rgb = (fill[2], fill[1], fill[0], 255)
    d.text((px - l, py - t), txt, font=f, fill=rgb, stroke_width=sw, stroke_fill=(stroke[2], stroke[1], stroke[0], 255))
    a = np.array(im)
    return a[:, :, [2, 1, 0, 3]].copy()


def blit(img, rgba, cx, cy, scale=1.0, alpha=1.0, anchor='c'):
    if rgba is None:
        return img
    if scale != 1.0:
        nw, nh = max(1, int(rgba.shape[1] * scale)), max(1, int(rgba.shape[0] * scale))
        rgba = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]
    if anchor == 'c':
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    else:
        x0, y0 = int(round(cx)), int(round(cy))
    X0, Y0 = max(x0, 0), max(y0, 0)
    X1, Y1 = min(x0 + w, img.shape[1]), min(y0 + h, img.shape[0])
    if X1 <= X0 or Y1 <= Y0:
        return img
    src = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32)
    a = src[:, :, 3:4] / 255.0 * alpha
    dst = img[Y0:Y1, X0:X1, :3].astype(np.float32)
    img[Y0:Y1, X0:X1, :3] = (src[:, :, :3] * a + dst * (1 - a)).astype(np.uint8)
    if img.shape[2] == 4:
        img[Y0:Y1, X0:X1, 3] = np.maximum(img[Y0:Y1, X0:X1, 3], (a[:, :, 0] * 255).astype(np.uint8))
    return img


def warp_plane(rgba, yaw=0.0, pitch=0.0, roll=0.0, f=1400.0, scale=1.0):
    """Perspective-rotate a sprite as a flat card. Returns new RGBA (centered) and its size."""
    h, w = rgba.shape[:2]
    pts = np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]], float) * scale
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    P = pts @ (Rz @ Rx @ Ry).T
    z = P[:, 2] + f
    proj = P[:, :2] * (f / z[:, None])
    mn = proj.min(0)
    mx = proj.max(0)
    ow, oh = int(math.ceil(mx[0] - mn[0])) + 4, int(math.ceil(mx[1] - mn[1])) + 4
    dst = (proj - mn + 2).astype(np.float32)
    src = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
    M = cv2.getPerspectiveTransform(src, dst)
    out = cv2.warpPerspective(rgba, M, (ow, oh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    # offset of original center
    c = np.array([0, 0, 0.0]) @ (Rz @ Rx @ Ry).T
    return out, (-mn + 2)


def extrude(rgba, yaw=0.0, pitch=0.0, roll=0.0, depth=14, scale=1.0, dark=0.45, f=1400.0, dir3=(1, 1)):
    """Fake extruded 3D sprite: stack of darkened copies behind a perspective-warped face."""
    face, _ = warp_plane(rgba, yaw, pitch, roll, f, scale)
    h, w = face.shape[:2]
    pad = depth + 4
    out = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    side = face.copy()
    side[:, :, :3] = (side[:, :, :3].astype(np.float32) * dark).astype(np.uint8)
    dx = -math.sin(yaw) * 1.0 * dir3[0]
    dy = math.sin(pitch) * 1.0 + 0.35
    for k in range(depth, 0, -1):
        ox = int(round(pad + dx * k))
        oy = int(round(pad + dy * k))
        _over(out, side, ox, oy)
    _over(out, face, pad, pad)
    return out


def _over(dst, src, x0, y0):
    h, w = src.shape[:2]
    if x0 < 0 or y0 < 0 or x0 + w > dst.shape[1] or y0 + h > dst.shape[0]:
        return
    s = src.astype(np.float32)
    d = dst[y0:y0 + h, x0:x0 + w].astype(np.float32)
    a = s[:, :, 3:4] / 255.0
    out_a = a + d[:, :, 3:4] / 255.0 * (1 - a)
    rgb = (s[:, :, :3] * a + d[:, :, :3] * (d[:, :, 3:4] / 255.0) * (1 - a)) / np.maximum(out_a, 1e-6)
    dst[y0:y0 + h, x0:x0 + w, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    dst[y0:y0 + h, x0:x0 + w, 3] = np.clip(out_a[:, :, 0] * 255, 0, 255).astype(np.uint8)


def pixel_reveal(rgba, p):
    """p 0..1 ; low p = big pixels, p>=1 = sharp."""
    if p >= 1:
        return rgba
    h, w = rgba.shape[:2]
    blk = max(1, int(60 * (1 - p) ** 2))
    small = cv2.resize(rgba, (max(1, w // blk), max(1, h // blk)), interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)


_paper = {}


def paper(seed=0):
    if seed in _paper:
        return _paper[seed].copy()
    rng = np.random.RandomState(seed + 99)
    base = np.full((H, W, 3), (231, 234, 237), np.float32)
    n = np.zeros((H, W), np.float32)
    for sc, amp in ((6, 2), (40, 3), (200, 4)):
        g = rng.randn(H // sc + 2, W // sc + 2).astype(np.float32)
        g = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
        n += g * amp
    # creases: random facets with light/dark sides
    cre = np.zeros((H, W), np.float32)
    for k in range(40):
        p0 = (rng.randint(-200, W + 200), rng.randint(-200, H + 200))
        ang = rng.uniform(0, math.pi)
        L = rng.randint(300, 1100)
        p1 = (int(p0[0] + L * math.cos(ang)), int(p0[1] + L * math.sin(ang)))
        cv2.line(cre, p0, p1, float(rng.choice([-1, 1]) * rng.uniform(5, 10)), 2, cv2.LINE_AA)
    cre = cv2.GaussianBlur(cre, (0, 0), 1.0) * 0.8 + cv2.GaussianBlur(cre, (0, 0), 14) * 2.5
    img = base + (n + cre)[:, :, None]
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.12 * (((xx - W / 2) / (W / 1.2)) ** 2 + ((yy - H / 2) / (H / 1.1)) ** 2)
    img = img * vig[:, :, None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    _paper[seed] = img
    return img.copy()


def shadow_ellipse(img, cx, cy, rx, ry, strength=0.35):
    m = np.zeros(img.shape[:2], np.float32)
    cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), max(4, ry * 0.5))
    img[:] = (img.astype(np.float32) * (1 - strength * m[:, :, None])).astype(np.uint8)


def outlined_label(img, txt, cx, cy, sz=64):
    """Red outlined label (white box, red border, red text)."""
    t = text_rgba(txt, sz, fill=RED, stroke=(255, 255, 255), sw=0)
    h, w = t.shape[:2]
    x0, y0 = int(cx - w / 2 - 22), int(cy - h / 2 - 10)
    cv2.rectangle(img, (x0 + 6, y0 + 6), (x0 + w + 44 + 6, y0 + h + 20 + 6), (0, 0, 0), -1)
    cv2.rectangle(img, (x0, y0), (x0 + w + 44, y0 + h + 20), (255, 255, 255), -1)
    cv2.rectangle(img, (x0, y0), (x0 + w + 44, y0 + h + 20), RED, 7)
    blit(img, t, cx, cy)


def leader_label(img, txt, anchor, box_c, sz=56):
    ax, ay = map(int, anchor)
    bx, by = map(int, box_c)
    cv2.line(img, (ax, ay), (bx, by), (0, 0, 0), 9, cv2.LINE_AA)
    cv2.line(img, (ax, ay), (bx, by), RED, 5, cv2.LINE_AA)
    cv2.circle(img, (ax, ay), 13, (0, 0, 0), -1, cv2.LINE_AA)
    cv2.circle(img, (ax, ay), 10, RED, -1, cv2.LINE_AA)
    t = text_rgba(txt, sz, fill=(255, 255, 255), box=RED, sw=0, shadow=6)
    blit(img, t, bx, by)


def caption(img, words, y=864, sz=118):
    t = text_rgba(words.lower(), sz, fill=(255, 255, 255), stroke=(0, 0, 0), sw=10, shadow=8)
    if t.shape[1] > 900:
        t = cv2.resize(t, (900, int(t.shape[0] * 900 / t.shape[1])), interpolation=cv2.INTER_AREA)
    blit(img, t, W * 0.47, y)


def banner(img, txt, y=230):
    t = text_rgba(txt.upper(), 96, fill=(255, 255, 255), box=RED, sw=0, pad=(36, 16), shadow=10)
    blit(img, t, W * 0.47, y)


def flash(img, a):
    if a <= 0:
        return img
    return cv2.addWeighted(img, 1 - a, np.full_like(img, 255), a, 0)


def speed_lines(img, t, seed=0, n=28, strength=0.55):
    rng = np.random.RandomState(seed + int(t * 30))
    ov = img.copy()
    cx, cy = W / 2, H * 0.45
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(380, 650)
        r1 = r0 + rng.uniform(250, 600)
        p0 = (int(cx + r0 * math.cos(a)), int(cy + r0 * math.sin(a)))
        p1 = (int(cx + r1 * math.cos(a)), int(cy + r1 * math.sin(a)))
        cv2.line(ov, p0, p1, (255, 255, 255), rng.randint(2, 6), cv2.LINE_AA)
    return cv2.addWeighted(ov, strength, img, 1 - strength, 0)


def click_rings(img, cx, cy, t, period=0.18, col=(255, 255, 255)):
    ph = (t % period) / period
    r = int(30 + ph * 140)
    a = 1 - ph
    ov = img.copy()
    cv2.circle(ov, (int(cx), int(cy)), r, (0, 0, 0), 12, cv2.LINE_AA)
    cv2.circle(ov, (int(cx), int(cy)), r, col, 7, cv2.LINE_AA)
    return cv2.addWeighted(ov, a, img, 1 - a, 0)


def cutout(path, crop=None, tol=14, shrink=1):
    im = cv2.imread(path)
    if crop is not None:
        x0, y0, x1, y1 = crop
        im = im[y0:y1, x0:x1]
    im = cv2.copyMakeBorder(im, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    h, w = im.shape[:2]
    mask = np.zeros((h + 2, w + 2), np.uint8)
    flags = 4 | cv2.FLOODFILL_MASK_ONLY | (255 << 8) | cv2.FLOODFILL_FIXED_RANGE
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        cv2.floodFill(im, mask, seed, 0, (tol,) * 3, (tol,) * 3, flags)
    bg = mask[1:-1, 1:-1] > 0
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha = cv2.erode(alpha, np.ones((3, 3), np.uint8), iterations=shrink)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    rgba = np.dstack([im, alpha])
    ys, xs = np.nonzero(alpha > 10)
    rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return rgba


def drop_shadow(rgba, off=14, blur=10, a=0.45):
    h, w = rgba.shape[:2]
    pad = off + blur * 2
    out = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    sh = np.zeros_like(out)
    sh[pad + off:pad + off + h, pad + off:pad + off + w, 3] = (rgba[:, :, 3] * a).astype(np.uint8)
    sh[:, :, 3] = cv2.GaussianBlur(sh[:, :, 3], (0, 0), blur)
    _over(out, sh, 0, 0)
    _over(out, rgba, pad, pad)
    return out
