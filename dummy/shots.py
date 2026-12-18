"""Every location/shot of the BC15R dummy short. Each shot(t_local) -> 1080x1920 RGB uint8."""
import math, os, functools
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from engine import (Mesh, Quad, Camera, Light, Spot, render, box, cylinder, cone, sphere, loft, grid, torus,
                    rot_y, rot_x, rot_z, norm, draw_quad)
from characters import (build_human, build_bike, rider_on_bike, pose, build_headlight, quad_pts, SKIN, frng)
import overlay as O

W, H = 1080, 1920
S2 = 2
RW, RH = W * S2, H * S2
ASSETS = "/tmp/claude-0/s/833245349973/scratchpad/dl"
INTER = "/usr/share/fonts/opentype/inter/"


def down(img2x):
    return cv2.resize(img2x, (W, H), interpolation=cv2.INTER_AREA)


def up2(img):
    return cv2.resize(img, (RW, RH), interpolation=cv2.INTER_LINEAR)


def project(cam, p, w=W, h=H):
    fpx = (h / 2) / math.tan(math.radians(cam.fov) / 2)
    rel = np.asarray(p) - cam.pos
    x, y, z = rel @ cam.r, rel @ cam.u, rel @ cam.f
    return (w / 2 + fpx * x / z, h / 2 - fpx * y / z)


# ------------------------------------------------------------------ product images
@functools.lru_cache(None)
def product(name):
    f = {"front": "fx-bc15r-9136908.png", "angle": "fx-bc15r-6367204.png", "usb": "fx-bc15r-5324981.png"}[name]
    im = Image.open(os.path.join(ASSETS, f)).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    return np.array(im)


@functools.lru_cache(None)
def silhouette(name):
    p = product(name).copy()
    p[..., :3] = (22, 22, 26)
    return p


def sprite3d(name, center, width, yaw, depth_layers=9, step=0.006, tilt=0.0):
    """Product photo as an extruded card turning in space."""
    tex = product(name)
    h = width * tex.shape[0] / tex.shape[1]
    R = rot_y(yaw) @ rot_x(tilt)
    r = R @ np.array([1.0, 0, 0]); u = R @ np.array([0, 1.0, 0]); n = R @ np.array([0, 0, 1.0])
    c = np.asarray(center, float)
    qs = []
    sil = silhouette(name)
    for i in range(depth_layers, 0, -1):
        qs.append(Quad(quad_pts(c - n * step * i, r, u, width, h), sil, bias=0.0))
    qs.append(Quad(quad_pts(c, r, u, width, h), tex, bias=-0.01))
    return qs, (r, u, n, width, h)


# ------------------------------------------------------------------ website mock
@functools.lru_cache(None)
def website(clicked=False):
    w, h = 1000, 640
    im = Image.new("RGB", (w, h), (246, 246, 248))
    d = ImageDraw.Draw(im)
    fb = ImageFont.truetype(INTER + "Inter-Bold.otf", 30)
    fr = ImageFont.truetype(INTER + "Inter-SemiBold.otf", 24)
    fa = ImageFont.truetype(O.ANTON, 44)
    d.rectangle((0, 0, w, 58), fill=(225, 227, 232))
    for i, c in enumerate([(235, 95, 85), (240, 190, 70), (110, 190, 110)]):
        d.ellipse((18 + i * 30, 20, 36 + i * 30, 38), fill=(170, 170, 175))
    d.rounded_rectangle((130, 12, 760, 46), 16, fill=(255, 255, 255))
    d.text((152, 15), "apxbike.com", font=fr, fill=(40, 40, 45))
    d.rectangle((0, 58, w, 128), fill=(12, 12, 14))
    d.text((30, 66), "APX BIKE", font=fa, fill=(255, 255, 255))
    d.text((620, 84), "SHOP   LIGHTS   PARTS", font=fr, fill=(200, 200, 205))
    p = Image.fromarray(product("angle"))
    p.thumbnail((430, 330))
    d.rounded_rectangle((30, 150, 480, 600), 18, fill=(232, 233, 236))
    im.paste(p, (40 + (430 - p.width) // 2, 160 + (430 - p.height) // 2), p)
    ft = ImageFont.truetype(INTER + "Inter-Bold.otf", 34)
    y = 160
    for line in ("Fenix BC15R", "Lightweight Rechargeable", "Bicycle Light"):
        d.text((510, y), line, font=ft, fill=(20, 20, 24)); y += 44
    d.rectangle((510, 310, 700, 372), fill=(220, 24, 24))
    d.text((524, 312), "$36.49", font=ImageFont.truetype(O.ANTON, 50), fill=(255, 255, 255))
    d.text((510, 392), "400 lumens · IP66 · USB-C", font=fr, fill=(80, 80, 88))
    btn = (60, 60, 64) if clicked else (12, 12, 14)
    d.rounded_rectangle((510, 470, 960, 548), 12, fill=btn)
    d.text((620, 486), "ADD TO CART", font=fb, fill=(255, 255, 255))
    a = np.array(im)
    return np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])


# ------------------------------------------------------------------ ride worlds
class World:
    pass


def _pine(x, y, z, h, rng, M):
    M.append(cylinder((x, y - 0.2, z), (x, y + h * 0.3, z), 0.1 * h / 5, (0.22, 0.16, 0.12), seg=5))
    for k, (f0, f1, rr) in enumerate([(0.18, 0.62, 0.36), (0.45, 0.85, 0.27), (0.7, 1.0, 0.17)]):
        col = (0.1, 0.19, 0.22) if k % 2 == 0 else (0.12, 0.22, 0.25)
        M.append(cone((x, y + h * f0, z), (x, y + h * f1, z), h * rr, col, seg=6, caps=False))
        M.append(cone((x, y + h * (f1 - 0.1), z), (x, y + h * f1 + 0.02, z), h * rr * 0.32, (0.9, 0.93, 0.97),
                      seg=6, caps=False))


def _birch(x, y, z, h, rng, M):
    M.append(cylinder((x, y - 0.2, z), (x, y + h, z), 0.09, (0.88, 0.88, 0.85), seg=6))
    for k in range(4):
        yy = y + rng.uniform(0.6, h * 0.8)
        M.append(cylinder((x, yy, z), (x, yy + 0.08, z), 0.095, (0.12, 0.12, 0.13), seg=6))
    for k in range(3):
        yy = y + h * rng.uniform(0.55, 0.9)
        a = rng.uniform(0, 2 * np.pi)
        M.append(cylinder((x, yy, z), (x + math.cos(a) * 1.0, yy + 0.8, z + math.sin(a) * 1.0), 0.03,
                          (0.8, 0.8, 0.78), seg=4))


@functools.lru_cache(None)
def world(kind):
    Wd = World()
    rng = np.random.default_rng(1 if kind == "dusk" else 2)
    if kind == "dusk":
        Wd.slope, Wd.trail = 0.2, (lambda x: 1.1 * np.sin(0.12 * x))
    else:
        Wd.slope, Wd.trail = 0.1, (lambda x: 0.9 * np.sin(0.18 * x + 1.0))
    sl, tr = Wd.slope, Wd.trail

    def hfn(X, Z):
        d = Z - tr(X)
        return -sl * X + 0.12 * np.sin(0.6 * X + 0.4 * Z) + 0.03 * np.clip(d * d, 0, 25)

    Wd.h = hfn
    nz = np.random.default_rng(5).random((400, 400))

    def cfn(i, j, x, z):
        d = abs(z - tr(x))
        r = nz[i % 400, j % 400]
        if kind == "dusk":
            if d < 0.85:
                return (0.4, 0.29, 0.2) if r > 0.25 else (0.82, 0.84, 0.88)
            return tuple(np.array([0.86, 0.89, 0.95]) * (0.9 + 0.12 * r))
        if d < 0.75:
            return (0.22, 0.18, 0.15) if r > 0.3 else (0.5, 0.48, 0.46)
        return tuple(np.array([0.78, 0.84, 0.95]) * (0.85 + 0.15 * r))

    M = [grid(-12, 70, -14, 14, 55, 28, hfn, cfn, double=True)]
    for _ in range(85 if kind == "dusk" else 70):
        x = rng.uniform(-10, 68)
        side = rng.choice([-1, 1])
        z = tr(x) + side * rng.uniform(2.3, 13)
        if kind == "dusk" and side > 0 and 8 < x < 34 and z - tr(x) < 9:
            continue  # clearing for the side camera
        y = float(hfn(np.array(x), np.array(z)))
        if kind == "dusk":
            _pine(x, y, z, rng.uniform(3.5, 7), rng, M)
        else:
            _birch(x, y, z, rng.uniform(4, 7.5), rng, M)
    for _ in range(28):
        x = rng.uniform(-6, 66)
        z = tr(x) + rng.choice([-1, 1]) * rng.uniform(0.9, 4)
        y = float(hfn(np.array(x), np.array(z)))
        M.append(sphere((x, y + 0.05, z), rng.uniform(0.15, 0.45), (0.42, 0.42, 0.45), seg=6, rings=4,
                        jitter=0.25, rng=rng, squash=(1.2, 0.6, 1)))
    Wd.skinny = None
    if kind == "night":
        # wooden skinny bridge x 18..24 on the trail
        x0, x1 = 18.0, 24.0
        for k in range(int((x1 - x0) / 0.25)):
            x = x0 + k * 0.25
            z = float(tr(np.array(x)))
            y = float(hfn(np.array(x), np.array(z))) + 0.45
            M.append(box((0.22, 0.06, 0.5), (0.55, 0.38, 0.22) if k % 2 else (0.5, 0.34, 0.2), center=(x, y, z),
                         R=rot_y(-math.atan(0.18 * 0.9 * math.cos(0.18 * x + 1.0))) @ rot_z(-math.atan(sl))))
            if k % 6 == 0:
                for s in (-0.2, 0.2):
                    M.append(box((0.08, 0.5, 0.08), (0.35, 0.24, 0.15), center=(x, y - 0.27, z + s)))
        Wd.skinny = (x0, x1)
        # berm walls of packed snow at a turn
        for k in range(10):
            x = 34 + k * 0.6
            z = float(tr(np.array(x))) + 1.2
            y = float(hfn(np.array(x), np.array(z)))
            M.append(box((0.6, 0.5, 0.5), (0.7, 0.74, 0.82), center=(x, y + 0.2, z), R=rot_x(0.6)))
    Wd.meshes = M
    return Wd


def ride_state(Wd, x):
    z = float(Wd.trail(np.array(x)))
    y = float(Wd.h(np.array(x), np.array(z)))
    if Wd.skinny and Wd.skinny[0] - 0.4 <= x <= Wd.skinny[1] + 0.3:
        y += 0.48
    dz = (float(Wd.trail(np.array(x + 0.5))) - float(Wd.trail(np.array(x - 0.5))))
    yaw = -math.atan2(dz, 1.0)
    return np.array([x, y, z]), yaw


def rider(Wd, x, t, v, expr="neutral", light_on=False, seed="d", cap_mode=False):
    pos, yaw = ride_state(Wd, x)
    spin = -(v / 0.37) * 0.8 * t
    Mb, info = build_bike(pos, yaw=yaw, pitch=-math.atan(Wd.slope), spin=spin, light_on=light_on)
    Mh, Qh = rider_on_bike(info, t, expr, seed=seed, cap_mode=cap_mode)
    return Mb, Mh, Qh + [info["light_q"]], info


def sky_bg(kind, dark=0.0, sun_y=0.0):
    if kind == "dusk":
        top = np.array([70, 60, 120]) * (1 - dark) + np.array([6, 8, 22]) * dark
        mid = np.array([235, 130, 95]) * (1 - dark) + np.array([22, 24, 48]) * dark
        bot = np.array([250, 190, 140]) * (1 - dark) + np.array([30, 32, 58]) * dark
        img = O.vgrad(top, bot, mid=mid, mid_at=0.55, h=RH, w=RW)
        # sun
        sy = int(RH * (0.33 + sun_y))
        if dark < 0.9:
            cv2.circle(img, (int(RW * 0.62), sy), 150, tuple(int(c) for c in (np.array([255, 225, 170]) * (1 - dark))), -1, cv2.LINE_AA)
        # distant fogged hills
        hill = (np.array([120, 95, 130]) * (1 - dark) + np.array([14, 16, 32]) * dark).astype(int)
        pts = [(0, int(RH * 0.4))] + [(x, int(RH * (0.36 + 0.03 * math.sin(x / 300.0) + 0.02 * math.sin(x / 117.0))))
                                       for x in range(0, RW + 60, 60)] + [(RW, RH), (0, RH)]
        cv2.fillPoly(img, [np.array(pts)], tuple(int(c) for c in hill), cv2.LINE_AA)
        return img
    # night: moon + stars
    img = O.vgrad((4, 6, 18), (26, 34, 70), h=RH, w=RW)
    rng = np.random.default_rng(3)
    for _ in range(260):
        x, y = rng.integers(0, RW), rng.integers(0, RH // 2)
        cv2.circle(img, (int(x), int(y)), int(rng.integers(1, 4)), (200, 210, 235), -1)
    cv2.circle(img, (int(RW * 0.28), int(RH * 0.12)), 110, (235, 238, 245), -1, cv2.LINE_AA)
    cv2.circle(img, (int(RW * 0.28) + 40, int(RH * 0.12) - 20), 100, (26, 30, 58), -1, cv2.LINE_AA)
    pts = [(0, int(RH * 0.42))] + [(x, int(RH * (0.38 + 0.04 * math.sin(x / 400.0 + 2))))
                                   for x in range(0, RW + 60, 60)] + [(RW, RH), (0, RH)]
    cv2.fillPoly(img, [np.array(pts)], (14, 18, 38), cv2.LINE_AA)
    return img


@functools.lru_cache(None)
def _sky_cached(kind, dark_q, sun_q):
    return sky_bg(kind, dark_q / 20.0, sun_q / 100.0)


def sky(kind, dark=0.0, sun_y=0.0):
    return _sky_cached(kind, int(round(dark * 20)), int(round(sun_y * 100))).copy()


# ------------------------------------------------------------------ shots
def shot_ride_dusk_chase(t):
    """A1: chase cam on the dusk pine slope."""
    Wd = world("dusk")
    v = 6.0
    x = 2.0 + v * t
    Mb, Mh, Q, info = rider(Wd, x, t, v, "hype")
    pos = info["o"]
    cam = Camera(pos + np.array([-3.4, 2.1, 1.3]), pos + np.array([2.5, 0.3, -0.2]), fov=58,
                 roll=0.02 * math.sin(t * 9))
    L = Light(key_dir=(0.7, 0.35, -0.4), key_col=(1.0, 0.62, 0.38), key=1.0, sky=(0.62, 0.5, 0.75),
              ground=(0.45, 0.38, 0.42), amb=0.6, fog_col=np.array([0.92, 0.6, 0.5]), fog_near=12, fog_far=45)
    img = sky("dusk")
    render(img, cam, Wd.meshes + Mb + Mh, L, Q)
    out = down(img)
    O.snow(out, t, 0.5, 1.0, 245)
    return out


def shot_ride_dusk_side(t, sun0=0.0):
    """B1: side tracking, the sun sinking and the light fading."""
    Wd = world("dusk")
    v = 6.0
    x = 14.0 + v * t
    dark = min(1, 0.15 + t / 1.6 * 0.6)
    Mb, Mh, Q, info = rider(Wd, x, t, v, "neutral")
    pos = info["o"]
    cam = Camera(pos + np.array([0.9, 2.6, 6.0]), pos + np.array([0.9, -0.2, 0]), fov=55)
    k = 1 - dark
    L = Light(key_dir=(0.7, 0.3, -0.4), key_col=(1.0, 0.6, 0.38), key=1.0 * k, sky=(0.62, 0.5, 0.75),
              ground=(0.45, 0.38, 0.42), amb=0.15 + 0.45 * k,
              fog_col=np.array([0.92, 0.6, 0.5]) * k + np.array([0.1, 0.1, 0.2]) * (1 - k), fog_near=10, fog_far=40)
    img = sky("dusk", dark, sun_y=0.05 + t * 0.07)
    render(img, cam, Wd.meshes + Mb + Mh, L, Q)
    out = down(img)
    O.snow(out, t + 3, 0.5, 1.0, int(240 * (0.4 + 0.6 * k)))
    return out


def shot_ride_black(t):
    """B2: the trail goes black."""
    Wd = world("dusk")
    v = 5.0
    x = 26.0 + v * t
    Mb, Mh, Q, info = rider(Wd, x, t, v, "annoyed")
    pos = info["o"]
    cam = Camera(pos + np.array([-3.0, 1.9, -1.2]), pos + np.array([2.5, 0.3, 0.3]), fov=58)
    L = Light(key_dir=(0.2, 0.9, 0.2), key_col=(0.5, 0.6, 0.9), key=0.12, sky=(0.3, 0.35, 0.6), ground=(0.1, 0.1, 0.15),
              amb=0.26, fog_col=np.array([0.03, 0.035, 0.07]), fog_near=5, fog_far=18)
    img = sky("dusk", 1.0)
    img = (img * 0.5).astype(np.uint8)
    render(img, cam, Wd.meshes + Mb + Mh, L, Q)
    out = down(img)
    O.snow(out, t + 7, 0.35, 1.0, 70)
    return out


def face_shot(t, expr, bg="dusk", lit=1.0, beam=False):
    P = pose(np.array([0, 0.95, 0]), (0, 0, 1), lean=4 + 2 * math.sin(t * 3), head_yaw=0.12 * math.sin(t * 2.2),
             head_pitch=3, arm_spread=0.02)
    M, Q = build_human(P, expr)
    hc = P.head_c
    cam = Camera(hc + np.array([0.15, 0.0, 1.15]), hc + np.array([0.0, -0.2, 0]), fov=42)
    if bg == "dusk":
        img = O.vgrad((80, 60, 120), (240, 150, 110), h=RH, w=RW)
        L = Light(key_dir=(0.5, 0.4, 0.8), key_col=(1, 0.7, 0.5), key=0.9, amb=0.6, sky=(0.7, 0.6, 0.85))
    elif bg == "dark":
        img = O.vgrad((4, 5, 12), (16, 18, 34), h=RH, w=RW)
        L = Light(key_dir=(-0.6, 0.2, 0.6), key_col=(0.55, 0.65, 1.0), key=0.55, amb=0.18, sky=(0.4, 0.45, 0.7))
    else:
        img = O.vgrad((6, 8, 24), (30, 36, 80), h=RH, w=RW)
        L = Light(key_dir=(0.3, 0.2, 0.9), key_col=(1, 0.97, 0.9), key=1.3, amb=0.35, sky=(0.5, 0.55, 0.85))
    render(img, cam, M, L, Q, wobble=2)
    out = down(img)
    O.snow(out, t, 0.4, 0.6, 210 if bg != "dark" else 90)
    if beam:
        O.glow(out, 980, 1500, 150, 0.9)
    return out


def paper_scene(t, objects_fn, label_text, cam_dist=3.0, fov=34, floor_y=-0.42):
    img = up2(O.paper())
    M, Q, shadow_r = objects_fn(t)
    cam = Camera((0, 0.32, cam_dist), (0, -0.75, 0), fov=fov)
    L = Light(key_dir=(-0.5, 0.8, 0.6), key_col=(1, 0.97, 0.92), key=0.85, sky=(0.75, 0.78, 0.85),
              ground=(0.5, 0.45, 0.4), amb=0.7)
    # soft shadow first
    sx, sy = project(cam, (0, floor_y, 0), RW, RH)
    O.shadow_ellipse(img, sx, sy, shadow_r * RW * 0.22, shadow_r * RW * 0.045, 0.42)
    render(img, cam, M, L, Q, wobble=2)
    out = down(img)
    O.label(out, label_text, 515, 705, t - 0.15)
    return out, cam


def _mystery_box(center, size, yaw):
    R = rot_y(yaw)
    M = [box((size, size, size), (0.72, 0.54, 0.34), center=center, R=R)]
    M.append(box((size * 1.01, size * 0.02, size * 0.25), (0.82, 0.68, 0.48), center=np.asarray(center) + R @ [0, size / 2, 0], R=R))
    Q = []
    q = qmark_tex()
    for k in range(4):
        Rk = R @ rot_y(k * np.pi / 2)
        n = Rk @ np.array([0, 0, 1.0]); r = Rk @ np.array([1.0, 0, 0])
        Q.append(Quad(quad_pts(np.asarray(center) + n * (size / 2 + 0.002), r, (0, 1, 0), size * 0.62, size * 0.62),
                      q, bias=-0.02))
    return M, Q


@functools.lru_cache(None)
def qmark_tex():
    im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((52, -10), "?", font=O.font(190), fill=(215, 25, 25, 255), stroke_width=6,
                            stroke_fill=(255, 255, 255, 255))
    return np.array(im)


def shot_mystery(t):
    def objs(tt):
        y = -0.2 + 0.03 * math.sin(tt * 3)
        drop = max(0, 1 - tt / 0.25)
        M, Q = _mystery_box((0, y + 0.5 * drop ** 2, 0), 0.4, 0.6 + 0.5 * math.sin(tt * 1.6))
        return M, Q, 0.8
    out, _ = paper_scene(t, objs, "THE FIX ?")
    return out


@functools.lru_cache(None)
def lcd_tex(val):
    im = Image.new("RGBA", (260, 110), (30, 40, 36, 255))
    ImageDraw.Draw(im).text((18, -4), f"{val} g", font=O.font(96), fill=(235, 240, 220, 255))
    return np.array(im)


def shot_scale(t):
    def objs(tt):
        yaw = 0.35 * math.sin(tt * 1.6)
        R = rot_y(yaw)
        M = [box((0.62, 0.14, 0.5), (0.9, 0.9, 0.92), center=(0, -0.22, 0), R=R),
             box((0.54, 0.025, 0.42), (0.7, 0.72, 0.75), center=(0, -0.14, 0), R=R)]
        drop = max(0, 1 - tt / 0.3)
        bm, bq = _mystery_box(R @ [0, -0.005 + 0.5 * drop ** 2, 0], 0.24, yaw + 0.3)
        val = int(109 * min(1, max(0, (tt - 0.3) / 0.5)))
        n = R @ np.array([0, 0, 1.0]); r = R @ np.array([1.0, 0, 0])
        Q = bq + [Quad(quad_pts(R @ [0, -0.22, 0.252], r, (0, 1, 0), 0.3, 0.12), lcd_tex(val), bias=-0.03)]
        return M + bm, Q, 0.85
    out, _ = paper_scene(t, objs, "109 GRAMS", floor_y=-0.29)
    return out


def shot_product_beam(t):
    """E1: the real BC15R photo turning, lens glowing."""
    yaw = math.radians(26) * math.sin(t * 1.7)
    cam_holder = {}

    def objs(tt):
        Q, geo = sprite3d("front", (0, -0.15, 0), 0.62, yaw)
        cam_holder["geo"] = geo
        return [], Q, 1.0
    out, cam = paper_scene(t, objs, "400 LUMENS")
    r, u, n, w, h = cam_holder["geo"]
    lens = np.array([0, -0.15, 0]) + r * (w * (0.198 - 0.5)) + u * (h * (0.5 - 0.239)) + n * 0.01
    lx, ly = project(cam, lens)
    face = max(0, math.cos(yaw))
    on = min(1, t / 0.3)
    O.glow(out, lx, ly, 55, 1.4 * on * face)
    O.beam_cone(out, (lx, ly), 195 + math.degrees(yaw) * 0.8, 520, 15, 0.3 * on * face)
    return out


def shot_usb(t):
    yaw = math.radians(24) * math.sin(t * 1.5 + 0.5)

    def objs(tt):
        Q, _ = sprite3d("usb", (0, -0.17, 0), 0.68, yaw)
        return [], Q, 0.85
    out, _ = paper_scene(t, objs, "USB-C")
    return out


@functools.lru_cache(None)
def battery_tex(n_bars):
    im = Image.new("RGBA", (300, 140), (16, 16, 18, 255))
    d = ImageDraw.Draw(im)
    for k in range(4):
        col = (255, 184, 0, 255) if k < n_bars else (55, 55, 60, 255)
        d.rectangle((16 + k * 70, 18, 16 + k * 70 + 58, 122), fill=col)
    return np.array(im)


def shot_battery(t):
    def objs(tt):
        yaw = math.radians(30) * math.sin(tt * 1.4)
        R = rot_y(yaw)
        M = [box((0.6, 0.27, 0.27), (0.13, 0.13, 0.15), center=(0, -0.24, 0), R=R),
             box((0.05, 0.11, 0.13), (0.55, 0.55, 0.6), center=R @ [0.325, -0.24, 0], R=R)]
        bars = min(4, int(tt / 0.3) + 1)
        Q = [Quad(quad_pts(R @ [0, -0.24, 0.137], R @ [1.0, 0, 0], (0, 1, 0), 0.52, 0.23), battery_tex(bars),
                  bias=-0.03)]
        return M, Q, 0.8
    out, _ = paper_scene(t, objs, "UP TO 31.5 HRS")
    return out


# ------------------------------------------------------------------ home desk
@functools.lru_cache(None)
def room_static():
    M = []
    M.append(grid(-3, 3, -2.6, 1.6, 12, 8, lambda X, Z: X * 0, lambda i, j, x, z:
                  (0.42, 0.28, 0.17) if (i + j) % 2 else (0.46, 0.31, 0.19), double=True))
    # wall behind the dummy (z=1.6) with a window
    for i in range(12):
        for j in range(6):
            x0, y0 = -3 + i * 0.5, j * 0.5
            if -1.0 <= x0 < 0.5 and 1.0 <= y0 < 2.0:
                continue
            M.append(box((0.5, 0.5, 0.05), (0.5, 0.55, 0.68), center=(x0 + 0.25, y0 + 0.25, 1.6)))
    M.append(box((1.5, 1.0, 0.02), (0.05, 0.07, 0.16), center=(-0.25, 1.5, 1.64)))
    for (cx, cy, sx, sy) in [(-0.25, 1.0, 1.6, 0.08), (-0.25, 2.0, 1.6, 0.08), (-1.0, 1.5, 0.08, 1.05), (0.5, 1.5, 0.08, 1.05), (-0.25, 1.5, 0.05, 1.0)]:
        M.append(box((sx, sy, 0.08), (0.92, 0.92, 0.9), center=(cx, cy, 1.58)))
    # desk
    M.append(box((1.5, 0.06, 0.75), (0.55, 0.38, 0.24), center=(0, 0.75, -1.3)))
    for x in (-0.68, 0.68):
        for z in (-1.6, -1.0):
            M.append(box((0.06, 0.72, 0.06), (0.25, 0.2, 0.18), center=(x, 0.36, z)))
    # lamp
    M.append(cylinder((-0.55, 0.78, -1.45), (-0.55, 1.15, -1.45), 0.015, (0.15, 0.15, 0.15)))
    M.append(cone((-0.55, 1.08, -1.45), (-0.55, 1.22, -1.45), 0.1, (1.0, 0.8, 0.45), seg=8, emissive=0.8))
    # chair
    M.append(box((0.5, 0.06, 0.5), (0.15, 0.15, 0.17), center=(0, 0.47, -0.55)))
    M.append(box((0.5, 0.6, 0.06), (0.15, 0.15, 0.17), center=(0, 0.8, -0.28)))
    M.append(cylinder((0, 0.05, -0.55), (0, 0.45, -0.55), 0.03, (0.3, 0.3, 0.3)))
    return M


def shot_desk(t):
    M = list(room_static())
    # laptop
    M.append(box((0.38, 0.02, 0.26), (0.2, 0.2, 0.22), center=(0, 0.79, -1.28)))
    hinge = np.array([0, 0.8, -1.41])
    ang = math.radians(105)
    up_s = np.array([0, math.sin(ang), -math.cos(ang)]) * -1
    up_s = np.array([0, 0.97, -0.26])
    sc = hinge + up_s * 0.12
    M.append(box((0.38, 0.25, 0.012), (0.18, 0.18, 0.2), center=sc - np.array([0, 0, 0.008]),
                 R=np.stack([[1, 0, 0], up_s, np.cross([1, 0, 0], up_s)], 1)))
    scr = Quad(quad_pts(sc + np.array([0, 0, 0.003]), (-1, 0, 0), up_s, 0.35, 0.225), website(t > 1.5), bias=-0.02)
    # seated dummy facing -z
    typing = 0.015 * math.sin(t * 22)
    P = pose(np.array([0, 0.62, -0.55]), (0, 0, -1), lean=12, seated=True,
             hands=(np.array([-0.12, 0.83 + typing, -1.18]), np.array([0.12, 0.83 - typing, -1.18])),
             feet=(np.array([-0.14, 0.06, -0.95]), np.array([0.14, 0.06, -0.95])),
             knee_pole=np.array([0, 0.5, -1]), elbow_pole=np.array([0, -0.5, 0.6]), head_pitch=-6,
             head_yaw=0.0)
    Hm, Hq = build_human(P, "smirk" if t > 0.5 else "neutral", helmet=False)
    cam = Camera((0.95, 1.18, -2.25), (0.0, 1.0, -0.75), fov=44)
    glowspot = Spot((0, 0.92, -1.38), (0, 0.2, 1), inner=30, outer=60, intensity=0.9, color=(0.6, 0.75, 1.0), rng=1.5,
                    cutoff=False)
    lamp = Spot((-0.55, 1.12, -1.45), (0.3, -0.7, 0.4), inner=35, outer=70, intensity=1.2, color=(1, 0.8, 0.5), rng=2.0,
                cutoff=False)
    L = Light(key_dir=(-0.3, 0.6, 0.3), key_col=(1, 0.85, 0.65), key=0.35, sky=(0.5, 0.5, 0.65), ground=(0.3, 0.25, 0.22),
              amb=0.45, spots=[glowspot, lamp])
    img = O.vgrad((20, 22, 30), (40, 34, 30), h=RH, w=RW)
    render(img, cam, M + Hm, L, Hq + [scr])
    out = down(img)
    return out


def shot_screen(t, click_t=None, zoom=1.0):
    """D2/D3: the laptop screen, sway-rotated; cursor heads for ADD TO CART; on click, ORDER PLACED pops."""
    out = O.vgrad((14, 14, 18), (34, 34, 40))
    clicked = click_t is not None and t > click_t
    tex = website(clicked)
    yaw = 0.07 * math.sin(t * 1.4)
    w, h = 960 * zoom, 614 * zoom
    # zoomed: centre on the price / button column
    cx = 520 - (735 - 500) * (w / 1000) * (1 - 1 / zoom) * 1.6 if zoom > 1 else 520
    cy = 500 - (430 - 320) * (h / 640) * (1 - 1 / zoom) * 1.6 if zoom > 1 else 500
    d = h * yaw
    dst = np.float32([[cx - w / 2, cy - h / 2 - d], [cx + w / 2, cy - h / 2 + d], [cx + w / 2, cy + h / 2 - d], [cx - w / 2, cy + h / 2 + d]])
    bez = dst + np.float32([[-26, -30], [26, -30], [26, 30], [-26, 30]]) * zoom
    cv2.fillConvexPoly(out, bez.astype(np.int32), (12, 12, 14), cv2.LINE_AA)
    draw_quad(out, dst, tex)
    tgt = np.array([cx - w / 2 + 735 * w / 1000, cy - h / 2 + 509 * h / 640])
    if click_t is None:
        start = np.array([cx + 380, cy + 420]); a = min(1, t / 1.3); a = a * 0.7
    else:
        start = tgt + np.array([150, 160]); a = min(1, t / max(0.05, click_t))
    a = 1 - (1 - a) ** 3
    p = start + (tgt - start) * a
    arrow = (np.array([[0, 0], [0, 52], [14, 40], [24, 62], [33, 58], [23, 37], [42, 37]], np.float32) * (zoom ** 0.5)) + p
    cv2.fillPoly(out, [arrow.astype(np.int32)], (255, 255, 255), cv2.LINE_AA)
    cv2.polylines(out, [arrow.astype(np.int32)], True, (0, 0, 0), 3, cv2.LINE_AA)
    if clicked and t - click_t < 0.25:
        cv2.circle(out, tuple(tgt.astype(int)), int(30 + (t - click_t) * 300), (220, 24, 24), 6, cv2.LINE_AA)
    if clicked and t > click_t + 0.12:
        O.pop_text(out, ["ORDER", "PLACED"], 1, 515, 470, t - click_t - 0.12, size=128)
    return out


# ------------------------------------------------------------------ porch
@functools.lru_cache(None)
def house_static():
    M = []
    wall_c = (0.7, 0.58, 0.45)
    # front wall at z=0 built from tiles, leaving the door and two window openings
    for i in range(14):
        for j in range(7):
            x0, y0 = -3.5 + i * 0.5, j * 0.5
            xc, yc = x0 + 0.25, y0 + 0.25
            if -0.5 <= x0 < 0.5 and y0 < 2.0:
                continue
            if (-2.5 <= x0 < -1.5 or 1.5 <= x0 < 2.5) and 1.0 <= y0 < 2.0:
                continue
            shade = 0.96 if j % 2 else 1.0
            M.append(box((0.5, 0.5, 0.1), tuple(np.array(wall_c) * shade), center=(xc, yc, 0)))
    # gable (single clean prism)
    v = np.array([[-3.7, 3.5, 0.15], [3.7, 3.5, 0.15], [0, 5.0, 0.15], [-3.7, 3.5, -3], [3.7, 3.5, -3], [0, 5.0, -3]])
    f = [(0, 1, 2), (3, 5, 4), (0, 2, 5), (0, 5, 3), (1, 4, 5), (1, 5, 2)]
    M.append(Mesh(v, f, (0.24, 0.22, 0.26), double=True))
    M.append(box((7.4, 0.12, 0.3), (0.92, 0.94, 0.98), center=(0, 3.5, 0.2)))
    # door frame + hallway (recessed, lit)
    for (cx, cy, sx, sy) in [(-0.55, 1.0, 0.1, 2.1), (0.55, 1.0, 0.1, 2.1), (0, 2.05, 1.2, 0.1)]:
        M.append(box((sx, sy, 0.16), (0.95, 0.95, 0.95), center=(cx, cy, 0.04)))
    M.append(box((1.0, 0.05, 2.0), (0.55, 0.42, 0.3), center=(0, 0.0, -1.0)))
    M.append(box((1.0, 2.1, 0.05), (1.0, 0.82, 0.55), center=(0, 1.05, -2.0), emissive=0.6))
    for x in (-0.5, 0.5):
        M.append(box((0.05, 2.1, 2.0), (0.9, 0.75, 0.55), center=(x, 1.05, -1.0), emissive=0.3))
    # windows: lit glass, white frames, shutters, flower boxes with snow
    for wx in (-2.0, 2.0):
        M.append(box((1.0, 1.0, 0.04), (1.0, 0.85, 0.55), center=(wx, 1.5, -0.03), emissive=0.7))
        for (cx, cy, sx, sy) in [(wx, 1.0, 1.1, 0.08), (wx, 2.0, 1.1, 0.08), (wx - 0.52, 1.5, 0.08, 1.08),
                                 (wx + 0.52, 1.5, 0.08, 1.08), (wx, 1.5, 0.05, 1.0)]:
            M.append(box((sx, sy, 0.1), (0.95, 0.95, 0.95), center=(cx, cy, 0.05)))
        for s in (-1, 1):
            M.append(box((0.35, 1.1, 0.05), (0.15, 0.2, 0.38), center=(wx + s * 0.75, 1.5, 0.08)))
        M.append(box((1.0, 0.18, 0.22), (0.45, 0.3, 0.2), center=(wx, 0.88, 0.14)))
        M.append(box((1.0, 0.05, 0.22), (0.95, 0.96, 1.0), center=(wx, 0.99, 0.14)))
    # porch roof + posts, mat, bell, lamp
    M.append(box((2.6, 0.12, 1.5), (0.92, 0.92, 0.94), center=(0, 2.55, 0.75)))
    M.append(box((2.6, 0.06, 1.5), (0.95, 0.97, 1.0), center=(0, 2.64, 0.75)))
    for x in (-1.2, 1.2):
        M.append(box((0.14, 2.5, 0.14), (0.95, 0.95, 0.95), center=(x, 1.25, 1.4)))
    M.append(box((0.9, 0.03, 0.55), (0.35, 0.25, 0.18), center=(0, 0.02, 0.45)))
    M.append(box((0.08, 0.12, 0.04), (0.2, 0.2, 0.2), center=(0.72, 1.2, 0.06)))
    M.append(box((0.03, 0.03, 0.02), (1, 0.9, 0.5), center=(0.72, 1.2, 0.09), emissive=1.0))
    M.append(box((0.16, 0.22, 0.12), (1.0, 0.88, 0.6), center=(0, 2.35, 0.1), emissive=1.2))
    # snowy yard + path
    M.append(grid(-6, 6, 0.05, 9, 12, 9, lambda X, Z: X * 0, lambda i, j, x, z:
                  (0.55, 0.5, 0.48) if abs(x) < 0.6 else (0.86, 0.9, 0.97), double=True))
    # foreground: snowy bushes along the path, path lamps, a mailbox
    rng = np.random.default_rng(4)
    for (x, z, r) in [(-1.7, 1.9, 0.45), (1.7, 1.9, 0.45), (-2.4, 3.2, 0.55), (2.5, 3.4, 0.5), (-1.4, 4.6, 0.4), (1.5, 5.0, 0.42)]:
        M.append(sphere((x, r * 0.6, z), r, (0.16, 0.24, 0.3), seg=8, rings=5, jitter=0.18, rng=rng, squash=(1.2, 0.8, 1)))
        M.append(sphere((x, r * 1.05, z), r * 0.8, (0.93, 0.95, 1.0), seg=8, rings=4, jitter=0.15, rng=rng, squash=(1.2, 0.45, 1)))
    for x, z in [(-0.85, 2.6), (0.85, 2.6), (-0.85, 4.4), (0.85, 4.4)]:
        M.append(box((0.08, 0.55, 0.08), (0.12, 0.12, 0.14), center=(x, 0.28, z)))
        M.append(box((0.14, 0.12, 0.14), (1.0, 0.85, 0.55), center=(x, 0.6, z), emissive=1.0))
    M.append(box((0.07, 1.0, 0.07), (0.25, 0.2, 0.18), center=(2.0, 0.5, 4.2)))
    M.append(box((0.28, 0.24, 0.42), (0.13, 0.15, 0.2), center=(2.0, 1.1, 4.2)))
    return M


def shot_porch(t):
    M = list(house_static())
    # door hinged at x=-0.48, swings inward after the bell
    ang = -min(1, max(0, (t - 0.85) / 0.4)) * 1.4
    Rd = rot_y(ang)
    hinge = np.array([-0.48, 1.02, -0.02])
    M.append(box((0.96, 2.02, 0.05), (0.55, 0.12, 0.12), center=hinge + Rd @ [0.48, 0, 0], R=Rd))
    M.append(sphere(hinge + Rd @ [0.85, 0, 0.04], 0.03, (0.85, 0.75, 0.3), seg=6, rings=4))
    Q = []
    # courier moves sideways (left to right) and sets the box down
    cxp = -2.6 + min(1, t / 0.55) * 1.6
    crouch = max(0, min(1, (t - 0.45) / 0.25)) * (1 - max(0, min(1, (t - 0.9) / 0.3)))
    walk = math.sin(t * 14) * (1 if t < 0.55 else 0)
    Pc = pose(np.array([cxp, 0.95 - 0.25 * crouch, 0.95]), (1, 0, 0), lean=10 + 30 * crouch,
              feet=(np.array([cxp + 0.12 * walk, 0.06, 0.85]), np.array([cxp - 0.12 * walk, 0.06, 1.05])),
              hands=(np.array([cxp + 0.38, 0.9 - 0.55 * crouch, 0.83]), np.array([cxp + 0.38, 0.9 - 0.55 * crouch, 1.07])),
              knee_pole=np.array([1, 0, 0]))
    Cm, Cq = build_human(Pc, "neutral", outfit="courier", helmet=False, seed="c")
    M += Cm; Q += Cq
    bx = np.array([cxp + 0.42, 0.86 - 0.55 * crouch + 0.1, 0.95]) if t < 0.75 else np.array([0.42, 0.16, 0.7])
    M.append(box((0.42, 0.3, 0.32), (0.72, 0.54, 0.34), center=bx))
    M.append(box((0.43, 0.02, 0.1), (0.85, 0.72, 0.5), center=bx + [0, 0.155, 0]))
    if t > 1.0:
        P = pose(np.array([0, 0.95, -0.55]), (0, 0, 1), lean=4, head_pitch=-4,
                 hands=(np.array([0.45, 1.25 + 0.1 * math.sin(t * 8), -0.3]), np.array([-0.3, 0.45, -0.45])))
        Hm, Hq = build_human(P, "hype", helmet=False)
        M += Hm; Q += Hq
    cam = Camera((0.0, 1.2, 9.5), (0.0, -0.47, 0), fov=52)
    porch = Spot((0, 2.3, 0.2), (0, -1, 0.35), inner=40, outer=75, intensity=1.3, color=(1, 0.85, 0.55), rng=3.0, cutoff=False)
    L = Light(key_dir=(0.3, 0.6, 0.7), key_col=(0.6, 0.7, 1.0), key=0.35, sky=(0.45, 0.5, 0.75), ground=(0.3, 0.3, 0.38),
              amb=0.65, spots=[porch])
    img = O.vgrad((10, 14, 36), (40, 50, 90), h=RH, w=RW)
    render(img, cam, M, L, Q)
    out = down(img)
    O.snow(out, t + 11, 0.45, 0.7, 225)
    if 0.5 < t:
        O.pop_text(out, ["DING", "DONG"], 1, 515, 270, t - 0.5, size=120)
    return out


# ------------------------------------------------------------------ garage install
@functools.lru_cache(None)
def pegboard_tex():
    im = Image.new("RGBA", (800, 500), (196, 160, 112, 255))
    d = ImageDraw.Draw(im)
    for x in range(20, 800, 40):
        for y in range(20, 500, 40):
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(120, 95, 62, 255))
    for (x, y, w_, h_) in [(80, 80, 30, 220), (160, 60, 110, 30), (330, 100, 40, 180), (460, 70, 170, 40), (520, 180, 30, 170)]:
        d.rounded_rectangle((x, y, x + w_, y + h_), 8, fill=(40, 40, 46, 255))
    return np.array(im)


def shot_install(t):
    Mb, info = build_bike((0, 0, 0), spin=0.0, light=False)
    M = [m for m in Mb]
    bar = info["bar"]
    drop = max(0, 1 - t / 0.45) ** 2 * 0.22
    bounce = 0.008 * math.sin(max(0, t - 0.45) * 40) * math.exp(-max(0, t - 0.45) * 8)
    on = t > 0.95
    lm, lq, lens, ldir = build_headlight(bar + np.array([0.02, 0.045 + drop + bounce, 0.07]), info["R"], on)
    M += lm
    Q = [lq, Quad(quad_pts((0.6, 1.3, -0.9), (1, 0, 0), (0, 1, 0), 3.2, 2.0), pegboard_tex())]
    M.append(box((3.4, 0.08, 0.7), (0.5, 0.36, 0.22), center=(0.6, 0.85, -0.55)))
    # hand pressing it down (dummy forearm from upper right)
    hp = bar + np.array([0.02, 0.1 + drop + bounce, 0.07])
    elbow = hp + np.array([0.25, 0.25, 0.32])
    M.append(loft(elbow, hp, [(0, 0.05, 0.048), (0.6, 0.045, 0.04), (1, 0.034, 0.028)], SKIN, seg=8, p=2.3, front=(0, 1, 0)))
    M.append(loft(hp, hp + np.array([-0.07, -0.02, -0.02]), [(0, 0.04, 0.022), (1, 0.036, 0.02)], SKIN, seg=6, p=3.2, front=(0, 1, 0)))
    cam = Camera(bar + np.array([0.42, 0.16, 0.5]), bar + np.array([0.02, -0.06, 0.04]), fov=40)
    L = Light(key_dir=(0.4, 0.8, 0.5), key_col=(1, 0.9, 0.75), key=0.8, amb=0.6)
    img = O.vgrad((40, 34, 30), (70, 60, 50), h=RH, w=RW)
    render(img, cam, M, L, Q, wobble=2)
    out = down(img)
    if t > 0.45:
        O.pop_text(out, ["CLICK!"], 0, 515, 300, t - 0.45, size=130)
    if on:
        lx, ly = project(cam, lens)
        O.glow(out, lx, ly, 60, 1.5)
    return out


# ------------------------------------------------------------------ slice-open in the rain
def shot_slice(t):
    Wd = world("night")
    v = 4.0
    x = 6.0 + v * t
    Mb, Mh, Q, info = rider(Wd, x, t, v, "neutral", light_on=True, cap_mode=True)
    for m in Mh:
        m.sliceable = True
    pos = info["o"]
    cam = Camera(pos + np.array([0.7, 1.3, 3.9]), pos + np.array([0.7, 0.2, 0]), fov=55)
    sp = Spot(info["light_pos"], info["light_dir"], inner=12, outer=28, intensity=4.0, rng=8)
    L = Light(key_dir=(0.2, 0.5, 0.8), key_col=(0.6, 0.7, 1.0), key=0.55, sky=(0.35, 0.4, 0.7), ground=(0.15, 0.15, 0.2),
              amb=0.55, fog_col=np.array([0.05, 0.06, 0.12]), fog_near=8, fog_far=25, spots=[sp])
    img = sky("night")
    plane_pt = info["o"] + np.array([0, 0, 0.0])
    render(img, cam, Wd.meshes + Mb + Mh, L, Q, slice_plane=(plane_pt, np.array([0, 0, 1.0])))
    out = down(img)
    O.rain(out, t, 0.8)
    lx, ly = project(cam, info["light_pos"])
    O.glow(out, lx, ly, 40, 1.3)
    tx, ty = min(lx + 170, 840), max(260, ly - 230)
    O.leader(out, (lx, ly), (tx, ty + 45), t - 0.2)
    O.label(out, "IP66", tx, ty, t - 0.2, filled=True)
    return out


# ------------------------------------------------------------------ payoff ride at night
def shot_ride_night(t):
    Wd = world("night")
    v = 6.0
    x = 14.5 + v * t
    Mb, Mh, Q, info = rider(Wd, x, t, v, "hype", light_on=True)
    pos = info["o"]
    shake = np.array([0, 0.03 * math.sin(t * 31), 0.03 * math.sin(t * 23)])
    cam = Camera(pos + np.array([4.0, 0.9, 2.5]) + shake, pos + np.array([0.4, 0.05, -0.1]), fov=56,
                 roll=0.03 * math.sin(t * 17))
    sp = Spot(info["light_pos"], info["light_dir"], inner=12, outer=30, intensity=5.0, rng=10)
    L = Light(key_dir=(-0.3, 0.6, 0.6), key_col=(0.55, 0.65, 1.0), key=0.45, sky=(0.3, 0.35, 0.65), ground=(0.12, 0.12, 0.18),
              amb=0.45, fog_col=np.array([0.04, 0.05, 0.12]), fog_near=10, fog_far=30, spots=[sp])
    img = sky("night")
    render(img, cam, Wd.meshes + Mb + Mh, L, Q)
    out = down(img)
    lx, ly = project(cam, info["light_pos"])
    O.glow(out, lx, ly, 55, 1.6)
    O.snow(out, t + 5, 0.4, 1.4, 200, drift=-300)
    O.speed_lines(out, t, 0.8)
    return out


# ------------------------------------------------------------------ end card
def shot_end(t):
    img = up2(O.paper())
    yaw = math.radians(20) * math.sin(t * 1.6)
    Q, _ = sprite3d("angle", (0, 0.0, 0), 0.62, yaw)
    cam = Camera((0, 0, 3.2), (0, 0.42, 0), fov=34)
    sx, sy = project(cam, (0, -0.2, 0), RW, RH)
    O.shadow_ellipse(img, sx, sy, RW * 0.14, RW * 0.025, 0.4)
    render(img, cam, [], Light(), Q, wobble=0)
    out = down(img)
    O.title3d(out, ["APX", "BIKE"], 1, 515, 420, t, size=170, depth=12)
    if t > 0.35:
        O.label(out, "apxbike.com", 515, 625, t - 0.35, filled=True)
    if t > 0.6:
        r = O.text_rgba("LINK IN BIO", 64, fill=(255, 255, 255), stroke=0, shadow=False, box=(15, 15, 18), pad=16)
        s = min(1, (t - 0.6) / 0.12)
        r = cv2.resize(r, None, fx=0.6 + 0.4 * s, fy=0.6 + 0.4 * s)
        O.paste_rgba(out, r, 515 - r.shape[1] / 2, 770 - r.shape[0] / 2)
    return out
