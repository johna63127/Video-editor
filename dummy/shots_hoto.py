"""Every location/shot of the HOTO Air Pump Pocket dummy short. Each shot(t_local) -> 1080x1920 RGB uint8.
Locations: red-rock desert trail (flat + hand pumping), the bike shop (storefront + counter), paper explainers,
the website, a golden-hour dirt jump park (top-up + payoff jump)."""
import math, functools
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from engine import (Mesh, Quad, Camera, Light, Spot, render, box, cylinder, cone, sphere, loft, grid, torus,
                    rot_y, rot_x, rot_z, norm, draw_quad, orient_outward)
from characters import build_human, build_bike, rider_on_bike, pose, quad_pts, frng, SKIN
from shots import down, up2, project, W, H, RW, RH, INTER, World, qmark_tex
import overlay as O

DL2 = "/tmp/claude-0/s/833245349973/scratchpad/dl2"
GUN = (0.36, 0.37, 0.41)
BLK = (0.07, 0.07, 0.08)
YEL = (1.0, 0.82, 0.05)
BRASS = (0.82, 0.62, 0.28)


# ------------------------------------------------------------------ the real product photo
@functools.lru_cache(None)
def photo():
    im = Image.open(f"{DL2}/HOTO-Air-Pump-Pocket.png").convert("RGBA")
    a = np.array(im)
    a[:330, :, 3] = 0                      # drop the award badges above the pump
    im = Image.fromarray(a)
    im = im.crop(im.getchannel("A").getbbox())
    im.thumbnail((720, 720), Image.LANCZOS)
    return np.array(im)


@functools.lru_cache(None)
def photo_sil():
    p = photo().copy()
    p[..., :3] = (22, 22, 26)
    return p


def sprite3d(center, width, yaw, layers=9, step=0.006, tilt=0.0):
    tex = photo()
    h = width * tex.shape[0] / tex.shape[1]
    R = rot_y(yaw) @ rot_x(tilt)
    r = R @ np.array([1.0, 0, 0]); u = R @ np.array([0, 1.0, 0]); n = R @ np.array([0, 0, 1.0])
    c = np.asarray(center, float)
    qs = [Quad(quad_pts(c - n * step * i, r, u, width, h), photo_sil(), bias=0.0) for i in range(layers, 0, -1)]
    qs.append(Quad(quad_pts(c, r, u, width, h), tex, bias=-0.01))
    return qs, (r, u, n, width, h)


# ------------------------------------------------------------------ 3D model of the pump (58 x 93 x 38 mm)
@functools.lru_cache(None)
def panel_tex(main="", sub="psi", tag="", lit=True):
    w, h = 290, 470
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 44, fill=(14, 14, 17, 255))
    d.rounded_rectangle((10, 10, w - 11, 120), 30, fill=(24, 24, 28, 255))     # gloss band
    if main:
        col = (245, 245, 240, 255) if lit else (70, 70, 74, 255)
        f = ImageFont.truetype(O.ANTON, 150 if len(main) <= 3 else 112)
        tw = d.textlength(main, font=f)
        d.text(((w - tw) / 2 + (14 if tag else 0), 6), main, font=f, fill=col)
        fs = ImageFont.truetype(INTER + "Inter-Bold.otf", 40)
        d.text(((w - d.textlength(sub, font=fs)) / 2, 196), sub, font=fs, fill=col)
        if tag:
            d.text((18, 30), tag, font=ImageFont.truetype(INTER + "Inter-Bold.otf", 34), fill=(250, 210, 0, 255))
    fb = ImageFont.truetype(INTER + "Inter-Bold.otf", 46)
    for y, s in ((300, "+"), (372, "-")):
        d.ellipse((w / 2 - 30, y - 30, w / 2 + 30, y + 30), fill=(42, 42, 47, 255))
        d.text((w / 2 - d.textlength(s, font=fb) / 2, y - 30), s, font=fb, fill=(150, 150, 155, 255))
    d.ellipse((w / 2 - 30, 414, w / 2 + 30, 474 - 14), fill=(42, 42, 47, 255))
    d.ellipse((w / 2 - 9, 428, w / 2 + 9, 446), fill=(250, 210, 0, 255))
    return np.array(im)


def place(m, c, R, s):
    m.v = (np.asarray(R) @ (m.v * s).T).T + c
    return m


def build_pump(c, R, k=1.0, arm_deg=-90.0, screen=("", "psi", "", True), inside=False, sliceable=False,
               panel=True):
    """HOTO Air Pump Pocket. Local x right, y up, z out of the screen. k = scale (1 = real size).
    Returns meshes, quads, info (nozzle tip, screen centre, axes)."""
    s = 0.001 * k
    c = np.asarray(c, float); R = np.asarray(R, float)
    P = lambda x, y, z: c + R @ (np.array([x, y, z], float) * s)
    ex, ey, ez = R @ [1.0, 0, 0], R @ [0, 1.0, 0], R @ [0, 0, 1.0]
    M, Q = [], []
    kw = dict(sliceable=sliceable, cap=(0.1, 0.1, 0.11))
    M.append(loft(P(0, 0, -19), P(0, 0, 0), [(0, 27.0 * s, 44.5 * s), (0.18, 29 * s, 46.5 * s), (1, 29 * s, 46.5 * s)],
                  BLK, seg=28, p=5.5, front=ey, **kw))
    M.append(loft(P(0, 0, 0), P(0, 0, 19), [(0, 29.2 * s, 46.7 * s), (0.82, 29.2 * s, 46.7 * s), (1, 27.4 * s, 44.8 * s)],
                  GUN, seg=28, p=5.5, front=ey, **kw))
    # pivot knob at the top-right corner, axis out of the screen, yellow ring on its face
    pv = np.array([36.0, 37.0, 0.0])
    M.append(cylinder(P(36, 37, -17), P(36, 37, 19.5), 8.2 * s, BLK, seg=14, **kw))
    ring = torus((0, 0, 0), 6.6, 1.25, YEL, seg=20, tseg=5, axis="z", emissive=0.25)
    M.append(place(ring, P(36, 37, 19.6), R, s))
    # hose arm + ribbed end + brass nozzle
    a = math.radians(arm_deg)
    d = np.array([math.cos(a), math.sin(a), 0.0])
    a0, a1 = pv + d * 6, pv + d * 60
    M.append(cylinder(P(*a0), P(*a1), 5.4 * s, (0.1, 0.1, 0.11), seg=10, **kw))
    for kk in range(3):
        q = pv + d * (62 + kk * 4.5)
        M.append(cylinder(P(*q), P(*(q + d * 3.2)), 6.2 * s, (0.13, 0.13, 0.14), seg=10, **kw))
    n0 = pv + d * 74
    M.append(cylinder(P(*n0), P(*(n0 + d * 9)), 4.3 * s, BRASS, seg=10, **kw))
    if inside:   # battery cell, motor, board (seen only when sliced open)
        M.append(cylinder(P(-9, -34, -9), P(-9, 32, -9), 10.5 * s, (0.15, 0.78, 0.92), seg=14, emissive=0.25))
        M.append(cylinder(P(-9, -34, -9), P(-9, -30, -9), 10.6 * s, (0.75, 0.75, 0.78), seg=14))
        M.append(cylinder(P(15, -40, -8), P(15, -8, -8), 8.5 * s, (0.62, 0.62, 0.66), seg=12))
        M.append(box((19 * s, 34 * s, 2.5 * s), (0.1, 0.45, 0.2), center=P(15, 16, -15), R=R))
        for kk in range(3):
            M.append(box((5 * s, 4 * s, 2 * s), (0.15, 0.15, 0.15), center=P(12 + kk * 4, 8 + kk * 8, -13.2), R=R))
    info = {"nozzle": P(*(n0 + d * 9)), "screen": P(0, 14, 19.4), "ex": ex, "ey": ey, "ez": ez,
            "body_right": P(29, 0, 0), "pivot": P(*pv)}
    if panel:
        Q.append(Quad(quad_pts(P(0, 1, 19.45), ex, ey, 50 * s, 81 * s), panel_tex(*screen), bias=-0.006 * k))
    return M, Q, info


def pump_at_nozzle(tip, R, k, arm_deg, **kw):
    """Place the pump so its nozzle tip sits on `tip` (e.g. a tyre valve)."""
    M, Q, info = build_pump((0, 0, 0), R, k, arm_deg, **kw)
    off = np.asarray(tip) - info["nozzle"]
    for m in M:
        m.v = m.v + off
    for q in Q:
        q.p = q.p + off
    for key in ("nozzle", "screen", "body_right", "pivot"):
        info[key] = info[key] + off
    return M, Q, info


# ------------------------------------------------------------------ a mini hand pump (the problem)
def build_minipump(base, u, side, ext):
    """Silver mini pump: barrel from `base` along `u`, shaft out by `ext`, T-handle across `side`."""
    base = np.asarray(base, float); u = norm(u); side = norm(side)
    M = [cylinder(base, base + u * 0.2, 0.019, (0.72, 0.73, 0.76), seg=10),
         cylinder(base - u * 0.012, base + u * 0.025, 0.023, (0.08, 0.08, 0.09), seg=10),
         cylinder(base + u * 0.19, base + u * 0.205, 0.022, (0.08, 0.08, 0.09), seg=10),
         cylinder(base + u * 0.2, base + u * (0.2 + ext), 0.007, (0.82, 0.83, 0.86), seg=6)]
    hc = base + u * (0.2 + ext)
    M.append(cylinder(hc - side * 0.055, hc + side * 0.055, 0.015, (0.08, 0.08, 0.09), seg=8))
    return M, hc


# ------------------------------------------------------------------ worlds
def _wedge(x0, x1, h0, h1, zc, w, hfn, col):
    """Dirt ramp from x0 (height h0 above ground) to x1 (h1), width w."""
    v = []
    for x, hh in ((x0, h0), (x1, h1)):
        g = float(hfn(np.array(x), np.array(zc)))
        for z in (zc - w / 2, zc + w / 2):
            v.append([x, g - 0.15, z]); v.append([x, g + hh, z])
    v = np.array(v)
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (1, 5, 7), (1, 7, 3), (0, 2, 6), (0, 6, 4), (0, 4, 5), (0, 5, 1),
         (2, 3, 7), (2, 7, 6)]
    f = orient_outward(v, f, v.mean(0))
    cols = np.tile(np.asarray(col, float), (len(f), 1))
    m = Mesh(v, f, cols)
    return m


JUMPS = [(10.0, 3.4), (20.0, 3.8)]   # (lip x, gap) in the golden park
LIP_H, AIR_H = 0.7, 0.85


def jump_offset(x):
    """Rider height above the ground line along the golden-park trail (takeoff, flight, landing)."""
    for lip, gap in JUMPS:
        if lip - 1.4 <= x < lip:
            return LIP_H * (x - (lip - 1.4)) / 1.4
        if lip <= x < lip + gap:
            u = (x - lip) / gap
            return LIP_H + 4 * AIR_H * u * (1 - u)
        if lip + gap <= x < lip + gap + 1.9:
            return LIP_H * (1 - (x - lip - gap) / 1.9)
    return 0.0


@functools.lru_cache(None)
def world_h(kind):
    Wd = World()
    Wd.skinny = None
    rng = np.random.default_rng(11 if kind == "desert" else 12)
    if kind == "desert":
        Wd.slope, Wd.trail = 0.12, (lambda x: 1.0 * np.sin(0.15 * x))
    else:
        Wd.slope, Wd.trail = 0.04, (lambda x: 0.3 * np.sin(0.05 * x))
    sl, tr = Wd.slope, Wd.trail

    def hfn(X, Z):
        d = Z - tr(X)
        return -sl * X + 0.1 * np.sin(0.5 * X + 0.35 * Z) + 0.035 * np.clip(d * d, 0, 30)

    Wd.h = hfn
    nz = np.random.default_rng(6).random((400, 400))

    def cfn(i, j, x, z):
        d = abs(z - tr(x)); r = nz[i % 400, j % 400]
        if kind == "desert":
            if d < 0.8:
                return (0.88, 0.67, 0.45) if r > 0.3 else (0.8, 0.58, 0.38)
            return tuple(np.array([0.74, 0.37, 0.2]) * (0.9 + 0.16 * r))
        if d < 0.75:
            return (0.56, 0.38, 0.23) if r > 0.3 else (0.5, 0.33, 0.2)
        return tuple(np.array([0.46, 0.56, 0.22]) * (0.88 + 0.18 * r))

    M = [grid(-12, 72, -16, 16, 56, 30, hfn, cfn, double=True)]
    if kind == "desert":
        for _ in range(26):   # saguaro cacti
            x = rng.uniform(-8, 70); z = tr(x) + rng.choice([-1, 1]) * rng.uniform(2.6, 14)
            y = float(hfn(np.array(x), np.array(z))); hh = rng.uniform(1.8, 3.4); g = (0.24, 0.46, 0.25)
            M.append(loft((x, y - 0.2, z), (x, y + hh, z), [(0, 0.17, 0.17), (0.9, 0.16, 0.16), (1, 0.09, 0.09)], g,
                          seg=8, p=2.0))
            for s in (-1, 1):
                if rng.random() < 0.8:
                    ay = y + hh * rng.uniform(0.35, 0.6); ox = s * 0.45
                    M.append(cylinder((x, ay, z), (x + ox, ay, z), 0.11, g, seg=6))
                    M.append(loft((x + ox, ay - 0.05, z), (x + ox, ay + hh * 0.35, z), [(0, 0.11, 0.11), (1, 0.07, 0.07)],
                                  g, seg=6, p=2.0))
        for _ in range(30):   # sandstone boulders
            x = rng.uniform(-8, 70); z = tr(x) + rng.choice([-1, 1]) * rng.uniform(1.2, 9)
            y = float(hfn(np.array(x), np.array(z))); r = rng.uniform(0.25, 0.9)
            M.append(sphere((x, y + r * 0.25, z), r, (0.78, 0.4, 0.22), seg=7, rings=5, jitter=0.25, rng=rng,
                            squash=(1.3, 0.7, 1.1)))
        for _ in range(8):    # hoodoo towers
            x = rng.uniform(0, 70); z = tr(x) + rng.choice([-1, 1]) * rng.uniform(6, 14)
            y = float(hfn(np.array(x), np.array(z))); hh = rng.uniform(3, 5.5)
            M.append(loft((x, y - 0.2, z), (x, y + hh, z), [(0, 1.0, 1.0), (0.4, 0.7, 0.7), (0.75, 0.55, 0.55),
                                                          (0.85, 0.75, 0.75), (1, 0.6, 0.6)],
                          (0.8, 0.43, 0.24), seg=8, p=2.2, jitter=0.12, rng=rng))
        for _ in range(40):   # dry scrub
            x = rng.uniform(-8, 70); z = tr(x) + rng.choice([-1, 1]) * rng.uniform(1.1, 8)
            y = float(hfn(np.array(x), np.array(z)))
            M.append(sphere((x, y + 0.1, z), rng.uniform(0.15, 0.3), (0.55, 0.55, 0.3), seg=6, rings=4, jitter=0.3,
                            rng=rng, squash=(1.2, 0.7, 1.2)))
    else:
        for _ in range(55):   # round golden trees
            x = rng.uniform(-8, 70); side = rng.choice([-1, 1]); z = tr(x) + side * rng.uniform(3.0, 15)
            if side > 0 and z - tr(x) < 7.5:
                continue   # keep the camera side open
            y = float(hfn(np.array(x), np.array(z))); hh = rng.uniform(2.5, 4.2)
            M.append(cylinder((x, y - 0.2, z), (x, y + hh * 0.6, z), 0.12, (0.32, 0.22, 0.14), seg=6))
            for kk in range(3):
                col = [(0.78, 0.58, 0.16), (0.62, 0.6, 0.2), (0.85, 0.45, 0.15)][int(rng.integers(0, 3))]
                M.append(sphere((x + rng.uniform(-0.5, 0.5), y + hh * rng.uniform(0.75, 0.95), z + rng.uniform(-0.5, 0.5)),
                                hh * rng.uniform(0.26, 0.36), col, seg=8, rings=5, jitter=0.15, rng=rng))
        for lip, gap in JUMPS:
            zc = float(tr(np.array(lip)))
            M.append(_wedge(lip - 1.4, lip, 0.0, LIP_H, zc, 1.5, hfn, (0.6, 0.4, 0.24)))
            M.append(_wedge(lip + gap, lip + gap + 1.9, LIP_H, 0.0, zc, 1.7, hfn, (0.58, 0.39, 0.23)))
        for _ in range(16):   # hay bales / logs along the line
            x = rng.uniform(0, 30); z = tr(x) + rng.choice([-1, 1]) * rng.uniform(1.6, 3.0)
            y = float(hfn(np.array(x), np.array(z)))
            M.append(box((0.9, 0.5, 0.5), (0.86, 0.72, 0.38), center=(x, y + 0.2, z), R=rot_y(rng.uniform(-0.4, 0.4))))
    Wd.meshes = M
    return Wd


@functools.lru_cache(None)
def _sky(kind):
    if kind == "desert":
        img = O.vgrad((55, 120, 215), (250, 214, 168), h=RH, w=RW, mid=(140, 190, 235), mid_at=0.4)
        cv2.circle(img, (int(RW * 0.8), int(RH * 0.12)), 110, (255, 250, 230), -1, cv2.LINE_AA)
        # mesas: flat tops with steep sides
        col = (196, 104, 66)
        for (x0, x1, top) in [(-100, 700, 0.33), (520, 1300, 0.36), (1500, 2300, 0.32)]:
            pts = [(x0, int(RH * 0.45)), (x0 + 90, int(RH * top)), (x1 - 90, int(RH * top)), (x1, int(RH * 0.45))]
            cv2.fillPoly(img, [np.array(pts)], col, cv2.LINE_AA)
        far = [(0, int(RH * 0.42))] + [(x, int(RH * (0.4 + 0.01 * math.sin(x / 210.0)))) for x in range(0, RW + 60, 60)]
        cv2.fillPoly(img, [np.array(far + [(RW, RH), (0, RH)])], (214, 140, 96), cv2.LINE_AA)
        return img
    img = O.vgrad((255, 176, 96), (255, 214, 150), h=RH, w=RW, mid=(255, 150, 90), mid_at=0.42)
    cv2.circle(img, (int(RW * 0.3), int(RH * 0.36)), 190, (255, 236, 180), -1, cv2.LINE_AA)
    pts = [(0, int(RH * 0.42))] + [(x, int(RH * (0.39 + 0.025 * math.sin(x / 330.0 + 1)))) for x in range(0, RW + 60, 60)]
    cv2.fillPoly(img, [np.array(pts + [(RW, RH), (0, RH)])], (170, 110, 110), cv2.LINE_AA)
    return img


def sky(kind):
    return _sky(kind).copy()


DESERT_L = dict(key_dir=(0.4, 0.85, 0.45), key_col=(1.0, 0.92, 0.78), key=1.0, sky=(0.62, 0.72, 0.95),
                ground=(0.6, 0.38, 0.28), amb=0.62, fog_col=np.array([0.95, 0.82, 0.7]), fog_near=14, fog_far=55)
GOLD_L = dict(key_dir=(-0.6, 0.35, 0.5), key_col=(1.0, 0.72, 0.42), key=1.05, sky=(0.75, 0.6, 0.55),
              ground=(0.5, 0.4, 0.25), amb=0.62, fog_col=np.array([1.0, 0.78, 0.55]), fog_near=12, fog_far=48)


def dust(img, t, density=0.5, col=(240, 200, 150)):
    rng = np.random.default_rng(21)
    n = int(70 * density)
    p = rng.random((n, 3))
    for k in range(n):
        x = (p[k, 0] * W + t * (40 + 80 * p[k, 2])) % W
        y = (p[k, 1] * H + 20 * math.sin(t * 1.3 + k)) % H
        cv2.circle(img, (int(x), int(y)), 2 + int(3 * p[k, 2]), col, -1, cv2.LINE_AA)


def ground_at(Wd, x, z):
    return float(Wd.h(np.array(x), np.array(z)))


# ------------------------------------------------------------------ desert: ride, flat, pumping
def shot_ride_desert(t):
    Wd = world_h("desert")
    v = 6.0
    x = 3.0 + v * t
    pos, yaw = _trail_pose(Wd, x)
    Mb, info = build_bike(pos, yaw=yaw, pitch=-math.atan(Wd.slope), spin=-(v / 0.37) * 0.8 * t)
    Mh, Qh = rider_on_bike(info, t, "hype")
    cam = Camera(pos + np.array([-3.3, 2.0, 1.5]), pos + np.array([2.5, 0.25, -0.3]), fov=58,
                 roll=0.02 * math.sin(t * 9))
    img = sky("desert")
    render(img, cam, Wd.meshes + Mb + Mh, Light(**DESERT_L), Qh + [info["light_q"]])
    out = down(img)
    dust(out, t, 0.6)
    O.speed_lines(out, t, 0.5)
    return out


def _trail_pose(Wd, x):
    z = float(Wd.trail(np.array(x)))
    y = ground_at(Wd, x, z)
    dz = float(Wd.trail(np.array(x + 0.5))) - float(Wd.trail(np.array(x - 0.5)))
    return np.array([x, y, z]), -math.atan2(dz, 1.0)


FLAT_X = 15.0   # where the tyre goes soft and the pumping happens


def shot_tire_soft(t):
    """The rear tyre goes soft: bike rolls to a stop, rim sinks, air hisses out of it."""
    Wd = world_h("desert")
    T = 0.8; v0 = 2.4
    tt = min(t, T)
    dist = v0 * (tt - tt * tt / (2 * T)) - v0 * T / 2   # stops at FLAT_X
    x = FLAT_X + dist
    pos, yaw = _trail_pose(Wd, x)
    soft = 0.1 * min(1, max(0, t / 0.6)) ** 0.7
    Mb, info = build_bike(pos, yaw=yaw, pitch=-math.atan(Wd.slope), spin=-(dist + 5) / 0.37, soft=soft)
    Mh, Qh = rider_on_bike(info, 0.0, "shock", bob=0.0)
    A = info["rear_axle"]
    cam = Camera(A + info["R"] @ np.array([0.35, 0.25, 1.35]), A + info["R"] @ np.array([0.1, 0.05, 0]), fov=50)
    img = sky("desert")
    render(img, cam, Wd.meshes + Mb + Mh, Light(**DESERT_L), Qh + [info["light_q"]])
    out = down(img)
    # escaping air
    vx, vy = project(cam, A + info["R"] @ np.array([0.2, -0.24, 0.05]))
    for kk in range(6):
        ph = (t * 3 + kk / 6) % 1
        r0 = 40 + 220 * ph
        a = -2.4 + kk * 0.35
        p0 = (int(vx + math.cos(a) * r0), int(vy + math.sin(a) * r0 * 0.6))
        p1 = (int(vx + math.cos(a) * (r0 + 70)), int(vy + math.sin(a) * (r0 + 70) * 0.6))
        cv2.line(out, p0, p1, (255, 255, 255), max(2, int(9 * (1 - ph))), cv2.LINE_AA)
    O.pop_text(out, ["PSSSHH"], 0, 515, 330, t - 0.1, size=130)
    return out


def _kneel_pump(t, rate, expr, cam_fn, sky_shift=0.0):
    """The dummy kneels behind the soft rear wheel, pumping a mini pump. Returns out, cam, handle point."""
    Wd = world_h("desert")
    pos, yaw = _trail_pose(Wd, FLAT_X)
    Mb, info = build_bike(pos, yaw=yaw, pitch=-math.atan(Wd.slope), spin=-(5.0) / 0.37, soft=0.1)
    R, A = info["R"], info["rear_axle"]
    Lp = lambda x, y, z: A + R @ np.array([x, y, z])
    # valve on the rim (rear, upper), short hose out toward the camera side, pump barrel almost upright
    valve = Lp(-0.255, 0.15, 0.02)
    head = Lp(-0.34, 0.02, 0.2)
    u = R @ norm(np.array([-0.22, 1.0, 0.0]))
    ext = 0.03 + 0.1 * (0.5 - 0.5 * math.cos(2 * math.pi * rate * t))   # t = k/rate: handle bottomed out
    Mp, hc = build_minipump(head, u, R @ np.array([0, 0, 1.0]), ext)
    Mp.append(cylinder(valve, valve + (head - valve) * 0.5 + R @ np.array([0, 0.03, 0.04]), 0.008, BLK, seg=6))
    Mp.append(cylinder(valve + (head - valve) * 0.5 + R @ np.array([0, 0.03, 0.04]), head, 0.008, BLK, seg=6))
    # kneeling dummy behind the wheel, facing the bike's forward direction
    fwd, left, up = info["fwd"], info["left"], np.array([0, 1.0, 0])
    gy = ground_at(Wd, *(Lp(-0.85, 0, 0.2)[[0, 2]]))
    pel = Lp(-0.86, 0, 0.22); pel[1] = gy + 0.5 + 0.03 * math.sin(2 * math.pi * rate * t)
    feet = (pel + fwd * 0.34 + left * 0.12, pel - fwd * 0.42 - left * 0.12)
    feet = (np.array([feet[0][0], gy + 0.06, feet[0][2]]), np.array([feet[1][0], gy + 0.09, feet[1][2]]))
    hands = (head + u * 0.13 + R @ np.array([0, 0, -0.03]), hc + R @ np.array([0, 0, -0.02]))
    P = pose(pel, fwd, lean=24 + 6 * (ext - 0.08) / 0.05, hands=hands, feet=feet, head_pitch=22,
             knee_pole=fwd * 1.0 + up * 0.4, elbow_pole=-fwd * 0.1 + left * 0.9 - up * 0.6)
    # right knee down on the dirt: re-solve the back leg with a downward pole
    from characters import ik
    P.rkn, P.ran = ik(P.rhip, feet[1], 0.45, 0.45, -up * 1.0 + fwd * 0.4)
    Hm, Hq = build_human(P, expr)
    cam = cam_fn(Lp, R)
    img = sky("desert")
    L = dict(DESERT_L)
    if sky_shift:
        L["key_col"] = (1.0, 0.92 - 0.25 * sky_shift, 0.78 - 0.4 * sky_shift)
        img = (img * np.array([1.0, 1 - 0.2 * sky_shift, 1 - 0.35 * sky_shift])).astype(np.uint8)
    render(img, cam, Wd.meshes + Mb + Mp + Hm, Light(**L), Hq + [info["light_q"]])
    out = down(img)
    return out, cam, hc


PUMP_RATE = 4.2


def pump_count(t):
    return min(200, 194 + int(math.floor(t * PUMP_RATE)))


def shot_hook(t):
    """Frame 1 + the loop shot: frantic mini-pump strokes, the counter racing toward 200."""
    def cam_fn(Lp, R):
        push = 0.07 * t
        return Camera(Lp(0.85 - push, 1.2, 2.95 - push), Lp(-0.45, 0.64, 0.1), fov=48,
                      roll=0.015 * math.sin(t * 23))
    out, cam, hc = _kneel_pump(t, PUMP_RATE, "annoyed", cam_fn)
    dust(out, t, 0.35)
    n = pump_count(t)
    since = (t * PUMP_RATE) % 1 / PUMP_RATE if n < 200 else t - 200 / PUMP_RATE + 194 / PUMP_RATE
    hx, hy = project(cam, hc)
    O.label(out, f"x{n}", min(860, hx + 230), max(640, hy - 40), since + 0.02, filled=True)
    return out


def shot_pump_forever(t):
    """Wide, time-lapse: still pumping while the light shifts."""
    def cam_fn(Lp, R):
        return Camera(Lp(-0.45 + 0.1 * t, 1.25, 3.1), Lp(-0.45, 0.45, 0.05), fov=50)
    out, cam, hc = _kneel_pump(t * 1.6, 6.0, "annoyed" if t < 0.8 else "shock", cam_fn, sky_shift=min(1, t / 1.4))
    n = 60 + int(t * 60)
    hx, hy = project(cam, hc)
    O.label(out, f"x{n}", min(860, hx + 200), max(620, hy - 60), (t * 60) % 1 / 60 + 0.05, filled=True)
    # spinning clock hand pop
    cx, cy = 870, 330
    cv2.circle(out, (cx, cy), 82, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(out, (cx, cy), 82, (20, 20, 20), 9, cv2.LINE_AA)
    a = t * 9
    cv2.line(out, (cx, cy), (int(cx + 60 * math.sin(a)), int(cy - 60 * math.cos(a))), (220, 24, 24), 9, cv2.LINE_AA)
    cv2.line(out, (cx, cy), (int(cx + 38 * math.sin(a / 12)), int(cy - 38 * math.cos(a / 12))), (20, 20, 20), 10, cv2.LINE_AA)
    return out


# ------------------------------------------------------------------ face shots
def face_shot(t, expr, bg="desert"):
    P = pose(np.array([0, 0.95, 0]), (0, 0, 1), lean=4 + 2 * math.sin(t * 3), head_yaw=0.12 * math.sin(t * 2.2),
             head_pitch=3, arm_spread=0.02)
    M, Q = build_human(P, expr)
    hc = P.head_c
    cam = Camera(hc + np.array([0.15, 0.0, 1.15]), hc + np.array([0.0, -0.2, 0]), fov=42)
    if bg == "desert":
        img = O.vgrad((60, 125, 215), (245, 205, 160), h=RH, w=RW)
        L = Light(key_dir=(0.5, 0.6, 0.7), key_col=(1, 0.93, 0.8), key=0.95, amb=0.6, sky=(0.6, 0.7, 0.95))
    else:
        img = O.vgrad((255, 160, 90), (255, 215, 150), h=RH, w=RW)
        L = Light(key_dir=(-0.6, 0.35, 0.7), key_col=(1, 0.72, 0.45), key=1.0, amb=0.62, sky=(0.8, 0.65, 0.6))
    render(img, cam, M, L, Q, wobble=2)
    out = down(img)
    dust(out, t, 0.4, (255, 235, 200))
    return out


# ------------------------------------------------------------------ bike shop
@functools.lru_cache(None)
def sign_tex():
    w, h = 1100, 260
    im = Image.new("RGBA", (w, h), (18, 18, 22, 255))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(O.ANTON, 170)
    txt = "BIKE SHOP"
    tw = d.textlength(txt, font=f)
    d.text(((w - tw) / 2, 18), txt, font=f, fill=(255, 255, 255, 255))
    d.rectangle((60, 222, w - 60, 236), fill=(220, 24, 24, 255))
    return np.array(im)


@functools.lru_cache(None)
def open_tex():
    im = Image.new("RGBA", (200, 90), (220, 24, 24, 255))
    ImageDraw.Draw(im).text((28, 4), "OPEN", font=ImageFont.truetype(O.ANTON, 70), fill=(255, 255, 255, 255))
    return np.array(im)


@functools.lru_cache(None)
def shop_static():
    M = []
    wall = (0.93, 0.8, 0.6)
    # facade z=0, x -2.5..2.5, y 0..4.5, window x -2.1..-0.3 / y 0.5..2.5, door x 0.6..1.6 / y 0..2.4
    for i in range(10):
        for j in range(9):
            x0, y0 = -2.5 + i * 0.5, j * 0.5
            xc, yc = x0 + 0.25, y0 + 0.25
            if -2.0 <= x0 < -0.5 and 0.5 <= y0 < 2.5:
                continue
            if 0.5 <= x0 < 1.5 and y0 < 2.5:
                continue
            M.append(box((0.5, 0.5, 0.12), tuple(np.array(wall) * (0.97 if (i + j) % 2 else 1.0)), center=(xc, yc, 0)))
    # parapet + cornice
    M.append(box((5.3, 0.18, 0.3), (0.62, 0.3, 0.2), center=(0, 4.55, 0.05)))
    M.append(box((5.2, 0.1, 0.25), (0.62, 0.3, 0.2), center=(0, 2.62, 0.08)))
    # window: interior back wall, display floor, frame
    M.append(box((1.6, 2.1, 0.05), (1.0, 0.94, 0.82), center=(-1.25, 1.5, -1.4), emissive=0.45))
    M.append(box((1.6, 0.05, 1.4), (0.5, 0.42, 0.36), center=(-1.25, 0.5, -0.7)))
    for x in (-2.05, -0.45):
        M.append(box((0.05, 2.0, 1.4), (0.95, 0.9, 0.8), center=(x, 1.5, -0.7), emissive=0.25))
    for (cx, cy, sx, sy) in [(-1.25, 0.5, 1.72, 0.1), (-1.25, 2.5, 1.72, 0.1), (-2.06, 1.5, 0.1, 2.1), (-0.44, 1.5, 0.1, 2.1),
                             (-1.25, 1.5, 0.05, 2.0)]:
        M.append(box((sx, sy, 0.16), (0.16, 0.16, 0.18), center=(cx, cy, 0.04)))
    # door: frame, lit interior, door leaf swung inward
    for (cx, cy, sx, sy) in [(0.48, 1.2, 0.1, 2.5), (1.62, 1.2, 0.1, 2.5), (1.05, 2.45, 1.24, 0.1)]:
        M.append(box((sx, sy, 0.18), (0.16, 0.16, 0.18), center=(cx, cy, 0.04)))
    M.append(box((1.0, 0.04, 2.0), (0.6, 0.6, 0.62), center=(1.05, 0.0, -1.0)))
    M.append(box((1.0, 2.4, 0.05), (0.98, 0.9, 0.74), center=(1.05, 1.2, -2.0), emissive=0.5))
    for x in (0.55, 1.55):
        M.append(box((0.05, 2.4, 2.0), (0.92, 0.84, 0.7), center=(x, 1.2, -1.0), emissive=0.3))
    for kk in range(3):   # tyres on the back wall seen through the door
        tt = torus((0, 0, 0), 0.22, 0.04, (0.08, 0.08, 0.08), seg=16, tseg=5, axis="z")
        tt.v += np.array([0.82 + kk * 0.24, 1.6, -1.95]); M.append(tt)
    Rd = rot_y(-1.2)
    M.append(box((0.98, 2.35, 0.05), (0.12, 0.3, 0.22), center=np.array([0.55, 1.18, -0.02]) + Rd @ [0.49, 0, 0], R=Rd))
    # awning over the window (striped)
    for kk in range(8):
        x = -2.1 + kk * 0.225 + 0.1125
        M.append(box((0.225, 0.04, 0.8), (0.85, 0.12, 0.12) if kk % 2 == 0 else (0.97, 0.97, 0.95),
                     center=(x, 2.85, 0.42), R=rot_x(0.45)))
    # sidewalk, curb, street
    M.append(grid(-6, 6, 0.06, 3.0, 12, 6, lambda X, Z: X * 0, lambda i, j, x, z:
                  (0.8, 0.77, 0.72) if (i + j) % 2 else (0.75, 0.72, 0.68), double=True))
    M.append(box((12, 0.15, 0.2), (0.62, 0.6, 0.58), center=(0, 0.0, 3.05)))
    M.append(grid(-8, 8, 3.15, 12, 10, 6, lambda X, Z: X * 0 - 0.08, lambda i, j, x, z:
                  (0.27, 0.27, 0.29) if abs(z - 7) > 0.08 else (0.9, 0.85, 0.3), double=True))
    # neighbours (plain blocks) left and right
    M.append(box((3.0, 3.6, 2.0), (0.72, 0.56, 0.44), center=(-4.05, 1.8, -0.9)))
    M.append(box((3.0, 3.2, 2.0), (0.62, 0.66, 0.7), center=(4.05, 1.6, -0.9)))
    # foreground props: cactus planters, a bike rack
    for x, z in ((-1.75, 2.6), (1.85, 2.6)):
        M.append(cylinder((x, 0.0, z), (x, 0.45, z), 0.3, (0.7, 0.4, 0.26), seg=10))
        M.append(loft((x, 0.4, z), (x, 1.3, z), [(0, 0.12, 0.12), (0.9, 0.11, 0.11), (1, 0.06, 0.06)], (0.24, 0.46, 0.25),
                      seg=8, p=2.0))
        M.append(cylinder((x, 0.85, z), (x + 0.28 * np.sign(x), 0.85, z), 0.07, (0.24, 0.46, 0.25), seg=6))
        M.append(cylinder((x + 0.28 * np.sign(x), 0.8, z), (x + 0.28 * np.sign(x), 1.1, z), 0.07, (0.24, 0.46, 0.25), seg=6))
    return M


def walk_pose(pel_x, z, t, fwd, bar_hand, expr="neutral", rate=9.0):
    ph = math.sin(t * rate)
    left = norm(np.cross([0, 1.0, 0], fwd))
    pel = np.array([pel_x, 0.95 + 0.025 * abs(math.cos(t * rate)), z])
    feet = (pel + fwd * 0.22 * ph + left * 0.1 - np.array([0, 0.88 - 0.05 * max(0, ph), 0]),
            pel - fwd * 0.22 * ph - left * 0.1 - np.array([0, 0.88 - 0.05 * max(0, -ph), 0]))
    lsh = pel + np.array([0, 0.47, 0]) + left * 0.205
    hands = (lsh - np.array([0, 0.55, 0]) - fwd * 0.18 * ph + left * 0.05, bar_hand)
    P = pose(pel, fwd, lean=6, hands=hands, feet=feet, head_pitch=2, head_yaw=-0.25)
    return build_human(P, expr)


def shot_shop_front(t):
    M = list(shop_static())
    # sign + OPEN board
    Q = [Quad(quad_pts((0, 3.7, 0.09), (1, 0, 0), (0, 1, 0), 3.9, 0.92), sign_tex(), bias=-0.02),
         Quad(quad_pts((1.05, 2.0, -0.25), (1, 0, 0), (0, 1, 0), 0.5, 0.22), open_tex(), bias=-0.02)]
    M.append(box((4.1, 1.06, 0.08), (0.1, 0.1, 0.12), center=(0, 3.7, 0.04)))
    # display bike in the window
    Mb2, info2 = build_bike((-2.0, 0.52, -0.7), spin=0.6, light=False, frame_col=(0.85, 0.15, 0.12))
    for m in Mb2:
        m.v = (m.v - [-2.0, 0.52, -0.7]) * 0.9 + [-2.02, 0.52, -0.7]
    M += Mb2
    # the dummy walks his bike sideways (left -> right) to the door
    x = -2.3 + 3.0 * min(1, t / 1.45)
    spin = -(x + 2.3) / 0.37
    Mb, info = build_bike((x, 0.0, 1.55), spin=spin, light=False)
    Hm, Hq = walk_pose(x + 0.55, 1.05, t, np.array([1.0, 0, 0]), info["grip_l"] + np.array([0, -0.01, 0]), "neutral")
    M += Mb + Hm; Q += Hq
    cam = Camera((0.0, 2.05, 9.4), (0.0, 1.75, 0), fov=54)
    L = Light(key_dir=(0.35, 0.8, 0.6), key_col=(1, 0.93, 0.8), key=0.95, sky=(0.6, 0.7, 0.95), ground=(0.55, 0.5, 0.45),
              amb=0.62)
    img = O.vgrad((60, 125, 215), (235, 215, 190), h=RH, w=RW)
    render(img, cam, M, L, Q)
    out = down(img)
    return out


@functools.lru_cache(None)
def shop_inside_static():
    M = []
    # floor + back wall (tiled)
    M.append(grid(-3.5, 3.5, -2.2, 3.0, 14, 10, lambda X, Z: X * 0, lambda i, j, x, z:
                  (0.62, 0.62, 0.64) if (i + j) % 2 else (0.5, 0.5, 0.53), double=True))
    for i in range(14):
        for j in range(8):
            M.append(box((0.5, 0.5, 0.05), (0.93, 0.86, 0.72) if (i + j) % 2 else (0.9, 0.83, 0.69),
                         center=(-3.25 + i * 0.5, 0.25 + j * 0.5, -2.25)))
    # wall racks: hanging tyres, a rail of tubes, shelves with boxes
    M.append(cylinder((-3.0, 2.85, -2.1), (3.0, 2.85, -2.1), 0.025, (0.3, 0.3, 0.32), seg=6))
    for kk in range(9):
        tt = torus((0, 0, 0), 0.3, 0.05, (0.08, 0.08, 0.08), seg=18, tseg=5, axis="z")
        tt.v += np.array([-2.8 + kk * 0.7, 2.5, -2.12]); M.append(tt)
    rng = np.random.default_rng(3)
    for sy in (1.35, 1.85):
        M.append(box((6.0, 0.05, 0.35), (0.55, 0.4, 0.26), center=(0, sy, -2.05)))
        for kk in range(16):
            col = [(0.85, 0.15, 0.12), (0.15, 0.3, 0.75), (0.95, 0.75, 0.1), (0.15, 0.15, 0.17)][int(rng.integers(0, 4))]
            hh = rng.uniform(0.16, 0.3)
            M.append(box((0.24, hh, 0.22), col, center=(-2.8 + kk * 0.37, sy + 0.025 + hh / 2, -2.05)))
    # a repair stand with a bike on the left wall
    M.append(cylinder((-2.6, 0, -1.4), (-2.6, 1.2, -1.4), 0.03, (0.3, 0.3, 0.32), seg=6))
    # counter
    M.append(box((2.6, 1.0, 0.7), (0.15, 0.15, 0.17), center=(1.0, 0.5, -0.65)))
    M.append(box((2.7, 0.07, 0.8), (0.58, 0.4, 0.25), center=(1.0, 1.03, -0.65)))
    M.append(box((2.6, 0.12, 0.02), (0.85, 0.12, 0.12), center=(1.0, 0.8, -0.29)))
    M.append(box((0.35, 0.22, 0.3), (0.2, 0.2, 0.22), center=(2.0, 1.17, -0.75)))
    M.append(box((0.3, 0.12, 0.02), (0.3, 0.7, 0.5), center=(2.0, 1.24, -0.59), emissive=0.6))
    return M


def shot_shop_inside(t, close=False):
    """The mechanic (orange) behind the counter lifts a '?' box: one thing fixes this."""
    M = list(shop_inside_static())
    Q = []
    lift = min(1, max(0, (t - (0.15 if close else 0.45)) / 0.3))
    if close:
        lift = 1.0
    mc = np.array([1.05, 0.95, -1.25])
    bxc = mc + np.array([-0.5, 0.45 + 0.5 * lift, 0.5])
    Pm = pose(mc, (-0.35, 0, 1), lean=6, head_pitch=-2, head_yaw=0.15,
              hands=(bxc + np.array([0.1, -0.19, 0.02]), bxc + np.array([-0.19, -0.03, 0.02])) if lift > 0 else None)
    Mm, Qm = build_human(Pm, "smirk", outfit="mechanic", helmet=False, seed="m")
    M += Mm; Q += Qm
    if lift > 0:
        from shots import _mystery_box
        bm, bq = _mystery_box(bxc, 0.34, 0.25 * math.sin(t * 3))
        M += bm; Q += bq
    # the dummy at the counter (profile), facing the mechanic
    P = pose(np.array([-0.2, 0.95, -0.02]), (1, 0, -0.35), lean=4, head_pitch=-6 + (6 if lift > 0.5 else 0),
             hands=(np.array([0.08, 1.07, -0.4]), np.array([0.06, 1.07, -0.2])))
    Hm, Hq = build_human(P, "neutral" if lift < 0.5 else "shock")
    M += Hm; Q += Hq
    if close:
        cam = Camera((0.55, 1.75, 2.3), (0.6, 1.4, -0.8), fov=46)
    else:
        cam = Camera((0.25, 1.7, 3.9), (0.25, 1.2, -0.7), fov=52)
    L = Light(key_dir=(-0.3, 0.8, 0.6), key_col=(1, 0.9, 0.75), key=0.75, sky=(0.75, 0.75, 0.8), ground=(0.45, 0.42, 0.4),
              amb=0.7)
    img = O.vgrad((60, 58, 56), (90, 86, 80), h=RH, w=RW)
    render(img, cam, M, L, Q)
    out = down(img)
    if close:
        O.pop_text(out, ["ONE", "THING?"], 1, 515, 265, t - 0.1, size=125)
    return out


# ------------------------------------------------------------------ paper beats
def paper_scene(t, objects_fn, label_text, cam_dist=3.0, fov=34, floor_y=-0.42, label_y=705, cam_y=0.32,
                target_y=-0.62):
    img = up2(O.paper())
    M, Q, shadow_r = objects_fn(t)
    cam = Camera((0, cam_y, cam_dist), (0, target_y, 0), fov=fov)
    L = Light(key_dir=(-0.5, 0.8, 0.6), key_col=(1, 0.97, 0.92), key=0.85, sky=(0.75, 0.78, 0.85),
              ground=(0.5, 0.45, 0.4), amb=0.7)
    sx, sy = project(cam, (0, floor_y, 0), RW, RH)
    O.shadow_ellipse(img, sx, sy, shadow_r * RW * 0.22, shadow_r * RW * 0.045, 0.42)
    render(img, cam, M, L, Q, wobble=2)
    out = down(img)
    if label_text:
        O.label(out, label_text, 515, label_y, t - 0.15)
    return out, cam


def shot_reveal(t):
    yaw = math.radians(26) * math.sin(t * 1.5 + 0.4)
    rise = max(0, 1 - t / 0.3) ** 2

    def objs(tt):
        Q, _ = sprite3d((0, -0.12 - 0.6 * rise, 0), 0.37, yaw)
        return [], Q, 0.7
    out, _ = paper_scene(t, objs, "HOTO AIR PUMP POCKET")
    return out


def shot_price(t):
    yaw = math.radians(24) * math.sin(t * 1.4 + 1.6)

    def objs(tt):
        Q, geo = sprite3d((-0.05, -0.12, 0), 0.37, yaw)
        r, u, n, w, h = geo
        # red price tag hanging off the hose arm on a string
        knot = np.array([-0.05, -0.12, 0]) + r * (w * 0.47) + u * (h * 0.36) + n * 0.01
        sw = 0.35 * math.sin(tt * 4.2) * math.exp(-tt * 1.2) + 0.08 * math.sin(tt * 2.3)
        dn = np.array([math.sin(sw), -math.cos(sw), 0.0])
        top = knot + dn * 0.1
        side = np.array([math.cos(sw), math.sin(sw), 0.0])
        Q.append(Quad(quad_pts(top + dn * 0.062 + side * 0.04, side, -dn, 0.22, 0.13), tag_tex(), bias=-0.3))
        M = [cylinder(knot, top, 0.0025, (0.95, 0.95, 0.95), seg=4)]
        return M, Q, 0.7
    out, _ = paper_scene(t, objs, "ON APXBIKE.COM")
    return out


@functools.lru_cache(None)
def tag_tex():
    im = Image.new("RGBA", (440, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 439, 259), 30, fill=(220, 24, 24, 255), outline=(255, 255, 255, 255), width=8)
    d.ellipse((205, 14, 235, 44), fill=(245, 245, 245, 255))
    f = ImageFont.truetype(O.ANTON, 150)
    tw = d.textlength("$59.99", font=f)
    d.text(((440 - tw) / 2, 40), "$59.99", font=f, fill=(255, 255, 255, 255))
    return np.array(im)


@functools.lru_cache(None)
def website(clicked=False):
    w, h = 1000, 640
    im = Image.new("RGB", (w, h), (246, 246, 248))
    d = ImageDraw.Draw(im)
    fb = ImageFont.truetype(INTER + "Inter-Bold.otf", 30)
    fr = ImageFont.truetype(INTER + "Inter-SemiBold.otf", 24)
    fa = ImageFont.truetype(O.ANTON, 44)
    d.rectangle((0, 0, w, 58), fill=(225, 227, 232))
    for i in range(3):
        d.ellipse((18 + i * 30, 20, 36 + i * 30, 38), fill=(170, 170, 175))
    d.rounded_rectangle((130, 12, 760, 46), 16, fill=(255, 255, 255))
    d.text((152, 15), "apxbike.com", font=fr, fill=(40, 40, 45))
    d.rectangle((0, 58, w, 128), fill=(12, 12, 14))
    d.text((30, 66), "APX BIKE", font=fa, fill=(255, 255, 255))
    d.text((620, 84), "SHOP   TOOLS   PARTS", font=fr, fill=(200, 200, 205))
    p = Image.fromarray(photo())
    p.thumbnail((400, 400))
    d.rounded_rectangle((30, 150, 480, 600), 18, fill=(232, 233, 236))
    im.paste(p, (30 + (450 - p.width) // 2, 150 + (450 - p.height) // 2), p)
    ft = ImageFont.truetype(INTER + "Inter-Bold.otf", 34)
    y = 160
    for line in ("HOTO Air Pump", "Pocket"):
        d.text((510, y), line, font=ft, fill=(20, 20, 24)); y += 44
    d.rectangle((510, 270, 700, 332), fill=(220, 24, 24))
    d.text((524, 272), "$59.99", font=ImageFont.truetype(O.ANTON, 50), fill=(255, 255, 255))
    d.text((510, 356), "Up to 150 PSI · 2 presets", font=fr, fill=(80, 80, 88))
    d.text((510, 390), "2,000 mAh battery", font=fr, fill=(80, 80, 88))
    btn = (60, 60, 64) if clicked else (12, 12, 14)
    d.rounded_rectangle((510, 470, 960, 548), 12, fill=btn)
    d.text((620, 486), "ADD TO CART", font=fb, fill=(255, 255, 255))
    a = np.array(im)
    return np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])


def shot_screen(t, click_t=0.75):
    out = O.vgrad((14, 14, 18), (34, 34, 40))
    clicked = t > click_t
    tex = website(clicked)
    zoom = 1.0 + 0.12 * min(1, t / 1.4)
    yaw = 0.07 * math.sin(t * 1.4)
    w, h = 960 * zoom, 614 * zoom
    cx, cy = 520, 500
    d = h * yaw
    dst = np.float32([[cx - w / 2, cy - h / 2 - d], [cx + w / 2, cy - h / 2 + d], [cx + w / 2, cy + h / 2 - d],
                      [cx - w / 2, cy + h / 2 + d]])
    bez = dst + np.float32([[-26, -30], [26, -30], [26, 30], [-26, 30]]) * zoom
    cv2.fillConvexPoly(out, bez.astype(np.int32), (12, 12, 14), cv2.LINE_AA)
    draw_quad(out, dst, tex)
    tgt = np.array([cx - w / 2 + 735 * w / 1000, cy - h / 2 + 509 * h / 640])
    start = tgt + np.array([170, 330])
    a = min(1, t / click_t); a = 1 - (1 - a) ** 3
    p = start + (tgt - start) * a
    arrow = np.array([[0, 0], [0, 52], [14, 40], [24, 62], [33, 58], [23, 37], [42, 37]], np.float32) + p
    cv2.fillPoly(out, [arrow.astype(np.int32)], (255, 255, 255), cv2.LINE_AA)
    cv2.polylines(out, [arrow.astype(np.int32)], True, (0, 0, 0), 3, cv2.LINE_AA)
    if clicked and t - click_t < 0.25:
        cv2.circle(out, tuple(tgt.astype(int)), int(30 + (t - click_t) * 300), (220, 24, 24), 6, cv2.LINE_AA)
    if clicked:
        O.label(out, "apxbike.com", 515, 1160, t - click_t, filled=True)
    return out


# ------------------------------------------------------------------ pocket
@functools.lru_cache(None)
def denim_layers():
    rng = np.random.default_rng(8)
    base = np.zeros((H, W, 3), np.float32)
    base[:] = (52, 84, 132)
    n = rng.random((H // 4, W // 4)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
    base *= (0.85 + 0.25 * n)[..., None]
    yy, xx = np.mgrid[0:H, 0:W]
    twill = ((xx + yy) % 9 < 3).astype(np.float32)
    base *= (1 - 0.08 * twill)[..., None]
    back = np.clip(base, 0, 255).astype(np.uint8)
    # front: the pocket panel below a curved mouth, with orange stitching
    mouth = lambda x: 1350 + 0.00055 * (x - 540) ** 2 - 60 * math.sin((x - 540) / 900)
    mask = np.zeros((H, W), np.uint8)
    pts = [(x, int(mouth(x))) for x in range(80, 1001, 10)]
    poly = np.array(pts + [(1000, H), (80, H)])
    cv2.fillPoly(mask, [poly], 255, cv2.LINE_AA)
    front = np.clip(base * 1.08, 0, 255).astype(np.uint8)
    for off in (10, 28):
        cv2.polylines(front, [np.array([(x, y + off) for x, y in pts])], False, (230, 150, 60), 4, cv2.LINE_AA)
        for x in range(90, 1000, 26):
            cv2.line(front, (x, int(mouth(x)) + off), (x + 10, int(mouth(x + 10)) + off), (52, 84, 132), 3)
    cv2.polylines(front, [np.array(pts)], False, (22, 34, 60), 10, cv2.LINE_AA)
    shade = np.zeros((H, W), np.float32)
    cv2.fillPoly(shade, [np.array([(x, y - 2) for x, y in pts] + [(1000, 1290), (80, 1290)])], 1.0)
    back = (back * (1 - 0.45 * cv2.GaussianBlur(shade, (0, 0), 25)[..., None])).astype(np.uint8)
    rivet = (80, 1340), (1000, 1340)
    for rx, ry in rivet:
        cv2.circle(front, (rx + (40 if rx < 500 else -40), ry + 40), 18, (190, 150, 80), -1, cv2.LINE_AA)
    return back, front, mask


def shot_pocket(t):
    back, front, mask = denim_layers()
    out = back.copy()
    p = photo()
    a = min(1, t / 0.55); a = 1 - (1 - a) ** 3
    sc = 1.0
    w, h = p.shape[1] * sc, p.shape[0] * sc
    cx = 540 + 20 * math.sin(t * 2)
    rest = 1350 - 0.45 * h
    top = -h + (rest + h) * a if a < 1 else rest + 8 * math.sin((t - 0.55) * 18) * math.exp(-(t - 0.55) * 6)
    ang = math.radians(-8 + 8 * a)
    c, s = math.cos(ang), math.sin(ang)
    pts = np.array([[-w / 2, 0], [w / 2, 0], [w / 2, h], [-w / 2, h]])
    pts = pts @ np.array([[c, s], [-s, c]]) + [cx, top]
    draw_quad(out, pts.astype(np.float32), p)
    m = (mask.astype(np.float32) / 255)[..., None]
    out = (out * (1 - m) + front * m).astype(np.uint8)
    O.label(out, "POCKET SIZE", 515, 520, t - 0.35, filled=True)
    return out


# ------------------------------------------------------------------ 3D pump explainers on paper
K_PAPER = 5.0
PUMP_C = np.array([-0.05, -0.1, 0])


def _pump_paper(t, yaw, arm_deg, screen, label_text, cam_dist=3.0, fov=34, inside=False, slice_z=None,
                target_y=-0.62, cam_y=0.32):
    holder = {}

    def objs(tt):
        R = rot_y(yaw) @ rot_x(math.radians(-6))
        M, Q, info = build_pump(PUMP_C, R, K_PAPER, arm_deg, screen=screen, inside=inside,
                                sliceable=slice_z is not None, panel=slice_z is None)
        holder.update(info=info, R=R)
        return M, Q, 0.85
    if slice_z is None:
        out, cam = paper_scene(t, objs, label_text, cam_dist, fov, target_y=target_y, cam_y=cam_y, floor_y=-0.34)
    else:
        # sliced: render by hand so the slice plane can be passed
        img = up2(O.paper())
        M, Q, _ = objs(t)
        cam = Camera((0, cam_y, cam_dist), (0, target_y, 0), fov=fov)
        sx, sy = project(cam, (0, -0.34, 0), RW, RH)
        O.shadow_ellipse(img, sx, sy, 0.85 * RW * 0.22, 0.85 * RW * 0.045, 0.42)
        R = holder["R"]
        plane = (PUMP_C + R @ np.array([0, 0, slice_z * 0.001 * K_PAPER]), R @ np.array([0, 0, 1.0]))
        render(img, cam, M, Light(key_dir=(-0.5, 0.8, 0.6), key_col=(1, 0.97, 0.92), key=0.85, sky=(0.75, 0.78, 0.85),
                                  ground=(0.5, 0.45, 0.4), amb=0.7), Q, slice_plane=plane, wobble=2)
        out = down(img)
    return out, cam, holder["info"]


def shot_psi(t, close=False):
    if not close:
        val = int(150 * min(1, max(0, t / 1.25)) ** 1.6)
        yaw = math.radians(-22 + 14 * math.sin(t * 1.3))
        out, cam, info = _pump_paper(t, yaw, -40, (str(val), "psi", "", True), "UP TO 150 PSI")
    else:
        yaw = math.radians(-8 + 5 * math.sin(t * 1.5))
        out, cam, info = _pump_paper(t, yaw, -40, ("150", "psi", "", True), None, cam_dist=2.1, fov=34,
                                     target_y=-0.42, cam_y=0.1)
        sx, sy = project(cam, info["screen"])
        O.glow(out, sx, sy, 120, 0.5)
    # air blasting out of the nozzle
    nx, ny = project(cam, info["nozzle"])
    d = np.array(project(cam, info["nozzle"] + (info["nozzle"] - info["pivot"]) * 0.6)) - [nx, ny]
    d = d / (np.linalg.norm(d) + 1e-6)
    for kk in range(5):
        ph = (t * 4 + kk / 5) % 1
        p0 = np.array([nx, ny]) + d * (20 + 200 * ph) + np.array([-d[1], d[0]]) * (kk - 2) * 18 * ph
        p1 = p0 + d * 60
        cv2.line(out, tuple(p0.astype(int)), tuple(p1.astype(int)), (255, 255, 255), max(2, int(8 * (1 - ph))), cv2.LINE_AA)
    return out


def shot_flick(t):
    f = min(1, max(0, (t - 0.12) / 0.14))
    arm = -90 + 38 * (1 - (1 - f) ** 3) + (4 * math.sin((t - 0.26) * 30) * math.exp(-(t - 0.26) * 8) if t > 0.26 else 0)
    lit = t > 0.3
    yaw = math.radians(-18 + 10 * math.sin(t * 1.6))
    out, cam, info = _pump_paper(t, yaw, arm, ("0" if lit else "", "psi", "", lit), "FLICK TO START")
    px, py = project(cam, info["pivot"])
    if 0.1 < t < 0.6:   # motion arc
        r = 230
        cv2.ellipse(out, (int(px), int(py)), (r, r), 0, 90 - 8, 90 - 8 - 60 * min(1, (t - 0.1) / 0.2), (220, 24, 24), 12,
                    cv2.LINE_AA)
    return out


def shot_setup(t):
    yaw = math.radians(20 * math.sin(t * 1.5 + 0.6))
    out, cam, info = _pump_paper(t, yaw, -52, ("25", "psi", "", True), "5-SEC SETUP")
    # 5-second stopwatch ring filling
    cx, cy = 175, 400
    a = min(1, t / 1.0)
    cv2.circle(out, (cx, cy), 105, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.ellipse(out, (cx, cy), (105, 105), -90, 0, 360 * a, (220, 24, 24), 20, cv2.LINE_AA)
    cv2.circle(out, (cx, cy), 105, (20, 20, 20), 6, cv2.LINE_AA)
    r = O.text_rgba(f"{min(5, 1 + int(a * 5))}s", 96, fill=(20, 20, 20), stroke=0, shadow=False)
    O.paste_rgba(out, r, cx - r.shape[1] / 2, cy - r.shape[0] / 2)
    return out


def shot_presets(t):
    m2 = t > 0.55
    screen = ("30", "psi", "M2", True) if m2 else ("25", "psi", "M1", True)
    yaw = math.radians(-10 + 8 * math.sin(t * 1.4))
    out, cam, info = _pump_paper(t, yaw, -52, screen, "2 PRESETS")
    sx, sy = project(cam, info["screen"])
    if 0.5 < t < 0.75:
        O.glow(out, sx, sy + 60, 80, 0.7, (255, 230, 120))
    O.pop_text(out, ["M2" if m2 else "M1"], 0, 175, 400, t - (0.55 if m2 else 0.05), size=120)
    return out


def shot_battery(t):
    cut = min(1, t / 0.35)
    yaw = math.radians(-28 + 8 * math.sin(t * 1.2))
    out, cam, info = _pump_paper(t, yaw, -52, ("", "psi", "", False), None, inside=True,
                                 slice_z=19.5 - 21 * (1 - (1 - cut) ** 3))
    R = rot_y(yaw) @ rot_x(math.radians(-6))
    cell = PUMP_C + R @ (np.array([-9, 10, 2]) * 0.001 * K_PAPER)
    lx, ly = project(cam, cell)
    tx, ty = 515, 705
    if cut >= 1:
        O.leader(out, (lx, ly), (tx, ty - 45), t - 0.4)
        O.label(out, "2,000 mAh", tx, ty, t - 0.4, filled=True)
    return out


# ------------------------------------------------------------------ golden park: top-up + payoff jump
TOP_X = 4.0


def shot_topup(t):
    """Quick stop: the HOTO on the valve, numbers climbing, the tyre firming up (close insert)."""
    Wd = world_h("gold")
    pos, yaw = _trail_pose(Wd, TOP_X)
    fill = min(1, max(0, (t - 0.15) / 1.2))
    Mb, info = build_bike(pos, yaw=yaw, pitch=-math.atan(Wd.slope), spin=-2.2, soft=0.07 * (1 - fill))
    R, A = info["R"], info["rear_axle"]
    Lp = lambda x, y, z: A + R @ np.array([x, y, z])
    valve = Lp(-0.255, 0.15, 0.03)
    psi = int(round(18 + 7 * fill))
    Rp = R @ rot_z(math.radians(-25))
    Mp, Qp, pinf = pump_at_nozzle(valve, Rp, 1.8, -70, screen=(str(psi), "psi", "", True))
    # forearm + hand from the upper left, gripping the pump's side
    kk = 0.001 * 1.8
    centre = pinf["body_right"] - pinf["ex"] * 29 * kk
    hold = centre + pinf["ey"] * 56 * kk - pinf["ez"] * 4 * kk          # hand on the top edge, behind the screen
    elbow = hold + pinf["ey"] * 0.22 - pinf["ex"] * 0.2 - pinf["ez"] * 0.1
    M = [loft(elbow, hold, [(0, 0.05, 0.048), (0.6, 0.045, 0.04), (1, 0.034, 0.028)], SKIN, seg=8, p=2.3,
              front=(0, 1, 0)),
         loft(hold, hold - pinf["ez"] * 0.03 - pinf["ey"] * 0.05, [(0, 0.04, 0.024), (1, 0.034, 0.02)], SKIN, seg=6,
              p=3.2, front=(0, 1, 0)),
         loft(elbow + (hold - elbow) * 0.05, elbow - (hold - elbow) * 0.25, [(0, 0.075, 0.075), (1, 0.08, 0.078)],
              (0.07, 0.07, 0.08), seg=10, p=2.2, front=(0, 1, 0))]
    cam = Camera(pinf["screen"] + R @ np.array([0.16, 0.06, 1.0]), pinf["screen"] + R @ np.array([0.03, -0.17, 0]), fov=36,
                 roll=0.01 * math.sin(t * 5))
    img = sky("gold")
    render(img, cam, Wd.meshes + Mb + Mp + M, Light(**GOLD_L), Qp + [info["light_q"]])
    out = down(img)
    dust(out, t, 0.3, (255, 230, 170))
    sx, sy = project(cam, pinf["screen"])
    O.glow(out, sx, sy, 90, 0.25)
    return out


def shot_ride_jump(t):
    Wd = world_h("gold")
    v = 7.0
    x = 6.4 + v * t
    pos, yaw = _trail_pose(Wd, x)
    off = jump_offset(x)
    dy = (jump_offset(x + 0.05) - jump_offset(x - 0.05)) / 0.1
    pitch = -math.atan(Wd.slope) + math.atan(dy) * 0.9
    p = pos + np.array([0, off, 0])
    Mb, info = build_bike(p, yaw=yaw, pitch=pitch, spin=-(v / 0.37) * 0.8 * t)
    Mh, Qh = rider_on_bike(info, t, "hype", bob=0.0 if off > 0.05 else 0.02)
    cy = pos[1] + 0.55 * off
    cam = Camera(np.array([x + 0.9, cy + 1.0, pos[2] + 5.6]), np.array([x + 0.6, cy + 0.45, pos[2]]), fov=54)
    img = sky("gold")
    render(img, cam, Wd.meshes + Mb + Mh, Light(**GOLD_L), Qh + [info["light_q"]])
    out = down(img)
    dust(out, t, 0.4, (255, 230, 170))
    O.speed_lines(out, t, 0.6)
    return out


# ------------------------------------------------------------------ end card
def shot_end(t):
    img = up2(O.paper())
    yaw = math.radians(20) * math.sin(t * 1.6)
    Q, _ = sprite3d((0, 0.05, 0), 0.3, yaw)
    cam = Camera((0, 0, 3.2), (0, 0.42, 0), fov=34)
    sx, sy = project(cam, (0, -0.13, 0), RW, RH)
    O.shadow_ellipse(img, sx, sy, RW * 0.13, RW * 0.025, 0.4)
    render(img, cam, [], Light(), Q, wobble=0)
    out = down(img)
    O.title3d(out, ["APX", "BIKE"], 1, 515, 420, t, size=170, depth=12)
    if t > 0.3:
        O.label(out, "apxbike.com", 515, 625, t - 0.3, filled=True)
    if t > 0.5:
        r = O.text_rgba("LINK IN BIO", 64, fill=(255, 255, 255), stroke=0, shadow=False, box=(15, 15, 18), pad=16)
        s = min(1, (t - 0.5) / 0.12)
        r = cv2.resize(r, None, fx=0.6 + 0.4 * s, fy=0.6 + 0.4 * s)
        O.paste_rgba(out, r, 515 - r.shape[1] / 2, 770 - r.shape[0] / 2)
    return out
