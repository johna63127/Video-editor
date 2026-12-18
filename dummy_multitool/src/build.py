"""APX BIKE Dummy-Style Short: ROCKBROS folding ratchet multi-tool.
Renders the timeline frame by frame (3D at 2x, downsampled) and pipes to ffmpeg."""
import json
import math
import os
import sys
import subprocess
import numpy as np
import cv2
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng3d import (Camera, Light, render, cat, sky_gradient, slice_mesh, box, quad, cyl, nrm, project, rz, ry)
import actors as A
import sets as S
import gfx2d as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
W, H = 1080, 1920
SS = 2  # supersample
SPEED = 1.1  # final speed-up
PRICE = '$39.49'

# ------------------------------------------------------------------ timing from voice
VOICE = json.load(open(os.path.join(ROOT, 'voice', 'timeline.json')))  # written by audio.py
SENT = VOICE['sentences']  # list of {start, end, words:[(w,s,e)]} in FINAL (sped) seconds
TOTAL = VOICE['total']


def sent(i):
    return SENT[i]['start'], SENT[i]['end']


def word_t(i, k):
    return SENT[i]['words'][k][1]


# ------------------------------------------------------------------ helpers
_cache = {}


def setmesh(name):
    if name not in _cache:
        _cache[name] = getattr(S, 'build_' + name)()
    return _cache[name]


def sprite(name):
    key = 'spr_' + name
    if key not in _cache:
        _cache[key] = cv2.imread(os.path.join(ROOT, 'assets', 'cut', name + '.png'), cv2.IMREAD_UNCHANGED)
    return _cache[key]


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def back_out(x, s=1.7):
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + x * x * ((s + 1) * x + s)


def r3d(mesh, cam, light, sky=None, bg=None, slice_mode=False, snap=0):
    if bg is not None:
        img = cv2.resize(bg, (W * SS, H * SS), interpolation=cv2.INTER_LINEAR)
    else:
        img = sky_gradient(W * SS, H * SS, sky)
    render(mesh, cam, img, light, slice_mode=slice_mode, snap=snap)
    return cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)


def proj(p, cam):
    s, z = project(np.asarray(p, float)[None], cam, W, H)
    return s[0]


def aim(eye, P, y, fov, x=None):
    """Camera target so that world point P lands at screen row y (and column x)."""
    eye = np.asarray(eye, float); P = np.asarray(P, float)
    up = np.array([0, 1.0, 0])
    lo, hi = -20.0, 20.0
    for _ in range(40):
        k = (lo + hi) / 2
        cam = Camera(eye, P + up * k, fov=fov)
        py = proj(P, cam)[1]
        if py < y:
            lo = k
        else:
            hi = k
    tgt = P + up * (lo + hi) / 2
    if x is not None:
        cam = Camera(eye, tgt, fov=fov)
        dx = proj(P, cam)[0] - x
        side = cam.r
        lo, hi = -10.0, 10.0
        for _ in range(30):
            k = (lo + hi) / 2
            c2 = Camera(eye, tgt + side * k, fov=fov)
            if proj(P, c2)[0] - x > 0:
                lo = k
            else:
                hi = k
        tgt = tgt + side * (lo + hi) / 2
    return tgt


def face_cam(P, ang, dist=2.0, fov=44, y=600):
    head = P.head0 + P.hu * 0.14
    eye = head + np.array([dist * math.cos(ang), 0.08, dist * math.sin(ang)])
    return Camera(eye, aim(eye, head, y, fov, x=W * 0.47), fov=fov)


def shake(t, amp, seed=0):
    return np.array([math.sin(t * 37 + seed) * 0.6 + math.sin(t * 61 + seed * 2) * 0.4,
                     math.sin(t * 43 + seed * 3) * 0.6 + math.sin(t * 71) * 0.4, 0]) * amp


def dust(img, pts, t0, t, col=(150, 190, 225)):
    for k, (x, y) in enumerate(pts):
        age = t - t0 - k * 0.02
        if age < 0 or age > 0.6:
            continue
        r = int(20 + age * 160)
        a = 0.55 * (1 - age / 0.6)
        ov = img.copy()
        cv2.circle(ov, (int(x + (k - len(pts) / 2) * age * 120), int(y - age * 60)), r, col, -1, cv2.LINE_AA)
        img[:] = cv2.addWeighted(ov, a, img, 1 - a, 0)


def arrow_arc(img, c, r, a0, a1, col=G.RED, th=14):
    cx, cy = int(c[0]), int(c[1])
    n = 30
    pts = [(int(cx + r * math.cos(a0 + (a1 - a0) * i / n)), int(cy + r * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    for col_, t_ in (((0, 0, 0), th + 8), (col, th)):
        cv2.polylines(img, [np.array(pts)], False, col_, t_, cv2.LINE_AA)
    # head
    ae = a1
    d = 1 if a1 > a0 else -1
    tip = np.array([cx + r * math.cos(ae), cy + r * math.sin(ae)])
    tang = np.array([-math.sin(ae), math.cos(ae)]) * d
    nor = np.array([math.cos(ae), math.sin(ae)])
    tri = np.array([tip + tang * 42, tip - nor * 30, tip + nor * 30]).astype(np.int32)
    cv2.fillConvexPoly(img, tri, (0, 0, 0), cv2.LINE_AA)
    cv2.fillConvexPoly(img, ((tri - tip.astype(np.int32)) * 0.75 + tip).astype(np.int32), col, cv2.LINE_AA)


# ------------------------------------------------------------------ shot renderers
# each: f(u, d, seed) -> (img BGR uint8, meta) ; meta keys: cap_y, banner


def shot_desert_chase(u, d):
    m, L, sky = setmesh('desert')
    v = 6.0
    x = 4.0 + v * u
    pos = np.array([x, S.desert_h(x, 0), 0.0])
    tw = -0.62 * ease(u / 0.12) + 0.07 * math.sin(u * 38) * math.exp(-u * 2.5)
    roll = 0.10 * math.sin(u * 22) * math.exp(-u * 1.5)
    pitch = -math.atan(S.SLOPE_D)
    wa = -(x / 0.37) * 0.8
    bm, g, p, R = A.bike_world(pos, pitch=pitch, roll=roll, wheel_ang=wa, bar_twist=tw, spokes=6, knobs=False)
    P = A.rider_on_bike(R, pos, g, p, expr='shock' if u > 0.12 else 'hype', crouch=0.3, bob=0.02 * math.sin(u * 30))
    sh = shake(u, 0.05 + 0.06 * math.exp(-u * 3))
    eye = pos + np.array([-3.6, 1.25, 0.8]) + sh
    tgt = aim(eye, pos + np.array([0, 1.0, 0]), 640, 54, x=W * 0.5) + sh * 0.5
    cam = Camera(eye, tgt, fov=54, roll=0.03 * math.sin(u * 9))
    img = r3d(cat([m, bm, A.dummy_mesh(P)]), cam, L, sky)
    img = G.speed_lines(img, u, seed=1, strength=0.35)
    return img, {}


def shot_desert_freeze(u, d):
    m, L, sky = setmesh('desert')
    x = 4.0 + 6.0 * 0.35
    pos = np.array([x, S.desert_h(x, 0) + 0.28, 0.0])
    pitch = -math.atan(S.SLOPE_D) + 0.12
    bm, g, p, R = A.bike_world(pos, pitch=pitch, roll=0.08, wheel_ang=-3.0, bar_twist=-0.62, spokes=6, knobs=False)
    P = A.rider_on_bike(R, pos, g, p, expr='shock', crouch=0.2, head_tilt=0.15)
    cam = face_cam(P, 0.45 + 0.6 * ease(u / d), dist=2.1 - 0.2 * u / d, fov=46, y=620)
    img = r3d(cat([m, bm, A.dummy_mesh(P)]), cam, L, sky)
    return img, {'cap_y': 1010, 'banner': 'LOOSE BOLT'}


def pocket_scene(u, d, seed, payoff):
    bg = G.paper(seed)
    P = A.pose_stand((0, 0, 0), yaw=0.0, expr='smirk' if not payoff else 'hype', t=u)
    up = np.array([0, 1.0, 0])
    nrm_c = nrm(P.fwd * 0.75 + P.side * 0.66)
    plane_p = P.hip_r + P.fwd * 0.0 + P.side * 0.02
    lower = cat([A.jorts_hips(P), A.leg_mesh(P, 1, only='jorts')])
    lower = slice_mesh(lower, plane_p, nrm_c)
    upper = cat([A.torso_mesh(P), A.arm_mesh(P, -1), A.arm_mesh(P, 1), A.leg_mesh(P, -1), A.leg_mesh(P, 1, only='rest'),
                 A.head_mesh(P, P.expr)])
    a = (0.80 if not payoff else 0.60) + 0.2 * u / d
    eye = np.array([3.5 * math.cos(a), 1.2, 3.5 * math.sin(a)])
    pocket0 = P.hip_r + P.fwd * 0.03 - up * 0.13
    cam = Camera(eye, aim(eye, pocket0, 1020, 40, x=W * 0.42), fov=40)
    L = Light(key_dir=(0.6, 0.8, 0.5))
    img = r3d(cat([upper, lower]), cam, L, bg=bg, slice_mode=True)
    pocket = P.hip_r + P.fwd * 0.03 - up * 0.13
    pp = proj(pocket, cam)
    return img, cam, pp


def shot_pocket_q(u, d):
    img, cam, pp = pocket_scene(u, d, 1, False)
    s = back_out(u / 0.25)
    q = G.text_rgba('?', 120, fill=(255, 255, 255), box=G.RED, sw=0, pad=(26, 6), shadow=6)
    G.blit(img, q, pp[0], pp[1], scale=0.75 * s * (1 + 0.06 * math.sin(u * 14)))
    if u > 0.15:
        G.leader_label(img, 'WHAT\'S IN HERE?', pp + np.array([40, -30]), (W * 0.62, 1250), sz=64)
    return img, {}


def shot_pocket_payoff(u, d):
    img, cam, pp = pocket_scene(u, d, 1, True)
    tool = sprite('folded')
    s = back_out(u / 0.2)
    G.blit(img, G.drop_shadow(tool, off=6, blur=5), pp[0], pp[1] - 10, scale=0.13 * s)
    G.leader_label(img, 'MULTI-TOOL', pp + np.array([30, -50]), (W * 0.64, 1250), sz=68)
    return img, {}


def shot_trailhead_walk(u, d):
    m, L, sky = setmesh('trailhead')
    x = -1.0 + 1.05 * u
    phase = x / 0.30 * math.pi / 2 * 1.0
    bx = x + 0.55
    bike_pos = np.array([bx, 0, -0.35])
    wa = -(bx / 0.37) * 0.8
    bm, g, p, R = A.bike_world(bike_pos, wheel_ang=wa, bar_twist=0.6)
    P = A.pose_walk((x, 0, 0.18), 0.0, phase, expr='annoyed', hand_l=g[1], head_yaw=-0.25)
    cx = -0.35 + 0.5 * u
    eye = np.array([cx + 0.2, 1.3, 7.0])
    cam = Camera(eye, aim(eye, np.array([x + 0.25, 0.0, 0.1]), 1510, 44, x=W * 0.47), fov=44)
    img = r3d(cat([m, bm, A.dummy_mesh(P)]), cam, L, sky)
    sp = proj((-0.5, 2.0, -3.45), cam)
    t = G.text_rgba('TRAILHEAD', 52, fill=(225, 240, 235), stroke=(30, 60, 30), sw=3)
    G.blit(img, t, sp[0], sp[1])
    return img, {}


def shot_trailhead_face(u, d):
    m, L, sky = setmesh('trailhead')
    x = 0.1
    bm, g, p, R = A.bike_world(np.array([x + 0.55, 0, -0.35]), wheel_ang=-0.4, bar_twist=0.6)
    P = A.pose_walk((x, 0, 0.18), 0.0, 0.3, expr='annoyed', hand_l=g[1], head_yaw=-0.9)
    cam = face_cam(P, 0.5 - 0.15 * u / d, dist=2.0 - 0.15 * u / d, fov=44, y=620)
    img = r3d(cat([m, bm, A.dummy_mesh(P)]), cam, L, sky)
    return img, {'cap_y': 1010, 'banner': 'LONG WALK'}


def phone_screen(stage):
    """stage 0..1 product page, >1 order placed."""
    pw, ph = 560, 1100
    im = np.zeros((ph, pw, 4), np.uint8)
    cv2.rectangle(im, (0, 0), (pw - 1, ph - 1), (25, 25, 28, 255), -1)
    cv2.rectangle(im, (22, 60), (pw - 23, ph - 60), (250, 250, 250, 255), -1)
    cv2.rectangle(im, (pw // 2 - 60, 26), (pw // 2 + 60, 38), (60, 60, 60, 255), -1)
    hdr = im[60:170, 22:pw - 23]
    hdr[:] = (255, 255, 255, 255)
    logo = sprite('logo')
    G.blit(im, logo, pw // 2, 118, scale=0.23)
    cv2.line(im, (22, 172), (pw - 23, 172), (220, 220, 220, 255), 2)
    G.blit(im, sprite('open'), pw // 2, 360, scale=0.33)
    for k, line in enumerate(('ROCKBROS Folding Ratchet', 'Multi-Tool with Tire Lever')):
        t = G.text_rgba(line, 34, fill=(30, 30, 30), stroke=(255, 255, 255), sw=0)
        G.blit(im, t, pw // 2, 600 + k * 50)
    pt = G.text_rgba(PRICE, 64, fill=(36, 36, 222), stroke=(255, 255, 255), sw=0)
    G.blit(im, pt, pw // 2, 730)
    btn_col = (30, 30, 30, 255) if stage < 0.7 else (20, 108, 250, 255)
    cv2.rectangle(im, (60, 820), (pw - 60, 910), btn_col, -1)
    bt = G.text_rgba('ADD TO CART', 46, fill=(255, 255, 255), stroke=(0, 0, 0), sw=0)
    G.blit(im, bt, pw // 2, 865)
    url = G.text_rgba('apxbike.com', 30, fill=(120, 120, 120), stroke=(255, 255, 255), sw=0)
    G.blit(im, url, pw // 2, 990)
    if stage > 1.0:
        ov = im.copy()
        cv2.rectangle(ov, (22, 60), (pw - 23, ph - 60), (60, 170, 60, 255), -1)
        a = min(1.0, (stage - 1.0) * 4)
        im[:, :, :3] = (im[:, :, :3] * (1 - a * 0.85) + ov[:, :, :3] * a * 0.85).astype(np.uint8)
        s = G.text_rgba('ORDER', 110, fill=(255, 255, 255), stroke=(0, 0, 0), sw=0)
        s2 = G.text_rgba('PLACED', 110, fill=(255, 255, 255), stroke=(0, 0, 0), sw=0)
        G.blit(im, s, pw // 2, 470, alpha=a)
        G.blit(im, s2, pw // 2, 600, alpha=a)
        cv2.circle(im, (pw // 2, 780), 70, (255, 255, 255, 255), 10, cv2.LINE_AA)
        cv2.polylines(im, [np.array([[pw // 2 - 35, 780], [pw // 2 - 8, 808], [pw // 2 + 38, 752]])], False, (255, 255, 255, 255), 14, cv2.LINE_AA)
    return im


def living_room(u, d, phone_glow=True):
    m, L, sky = setmesh('living')
    yaw = -math.pi / 2
    phone_c = np.array([0.02, 1.02, -1.18])
    P = A.pose_sit((0, 0.52, -1.62), yaw, expr='smirk', hand_l=phone_c + (-0.07, -0.03, 0.0), hand_r=phone_c + (0.07, -0.03, 0.0), head_tilt=-0.42)
    phone = box(phone_c, (0.085, 0.16, 0.012), (30, 30, 30), R=np.array([[1, 0, 0], [0, math.cos(-0.5), -math.sin(-0.5)], [0, math.sin(-0.5), math.cos(-0.5)]]))
    scr = box(phone_c + (0, 0.0, 0.006 * math.cos(-0.5)) + (0, 0.004, 0), (0.075, 0.145, 0.004), (250, 230, 200),
              R=np.array([[1, 0, 0], [0, math.cos(-0.5), -math.sin(-0.5)], [0, math.sin(-0.5), math.cos(-0.5)]])).set(unlit=True, bias=0.01)
    eye = np.array([0.15 * u, 1.45, 1.25 - 0.15 * u])
    head = P.head0 + P.hu * 0.14
    cam = Camera(eye, aim(eye, head, 1060, 46, x=W * 0.47), fov=46)
    img = r3d(cat([m, A.dummy_mesh(P), phone, scr]), cam, L, sky)
    return img


def shot_living(u, d):
    return living_room(u, d), {}


def shot_phone(u, d):
    bgk = 'phone_bg'
    if bgk not in _cache:
        b = living_room(0.5, 1)
        _cache[bgk] = cv2.GaussianBlur(b, (0, 0), 18)
    img = (_cache[bgk].astype(np.float32) * 0.7).astype(np.uint8)
    stage = u / (d * 0.62)
    ph = phone_screen(stage)
    yaw = 0.18 * math.sin(u * 3.0)
    card = G.extrude(ph, yaw=yaw, pitch=-0.06, depth=12, dark=0.5)
    s = 0.92 * (0.85 + 0.15 * back_out(u / 0.25))
    G.blit(img, card, W * 0.47, 700, scale=s)
    # finger tap
    if 0.45 < stage < 1.05:
        tp = np.array([W * 0.47, 700 + (865 - 550) * s])
        img[:] = G.click_rings(img, tp[0], tp[1], u, period=0.3)
    return img, {'cap_y': 1380}


def product_card(u, d, name, seed, scale, label, cy=420, sway=0.45, price=False, reveal=True):
    img = G.paper(seed)
    spr = sprite(name)
    yaw = sway * math.sin(u * 2.6 + 0.4)
    rev = min(1.0, u / 0.22) if reveal else 1.0
    face = G.pixel_reveal(spr, rev)
    card = G.extrude(face, yaw=yaw, pitch=0.05 * math.sin(u * 2), depth=10, dark=0.35, f=2200)
    hh = card.shape[0] * scale
    G.shadow_ellipse(img, W * 0.47, cy + hh * 0.48, card.shape[1] * scale * 0.42, 26, 0.35)
    G.blit(img, G.drop_shadow(card, off=10, blur=8, a=0.25), W * 0.47, cy + 4 * math.sin(u * 4), scale=scale)
    if label:
        G.outlined_label(img, label, W * 0.47, 705, sz=58)
    if price:
        pt = G.text_rgba(PRICE, 110, fill=(255, 255, 255), box=G.RED, sw=0, pad=(34, 14), shadow=10)
        pt = G.extrude(pt, yaw=0.25 * math.sin(u * 3), pitch=0.1, depth=12)
        G.blit(img, pt, W * 0.47, 1110, scale=back_out((u - 0.15) / 0.3) if u > 0.15 else 0.01)
    return img


def shot_product_hero(u, d):
    return product_card(u, d, 'open', 2, 0.62, 'ROCKBROS RATCHET MULTI-TOOL', cy=400, sway=0.45, price=True), {}


def shot_ratchet_a(u, d):
    img = G.paper(3)
    spr = sprite('ratchet')
    ang = 0.35 * math.sin(u * 7)
    rot = cv2.rotate(spr, cv2.ROTATE_90_CLOCKWISE)
    face = G.pixel_reveal(rot, min(1, u / 0.18))
    card = G.extrude(face, yaw=0.2, pitch=0.25 * math.sin(u * 3), roll=ang, depth=9, dark=0.4)
    G.shadow_ellipse(img, W * 0.47, 600, 330, 24, 0.3)
    G.blit(img, card, W * 0.47, 420, scale=2.3)
    head = (W * 0.47 - 0.5 * 377 * 2.3 * 0.82 * math.cos(ang), 420 - 0.5 * 377 * 1.65 * 0.82 * math.sin(ang))
    tighten = u < d * 0.5
    a0, a1 = (-2.2, -0.4) if tighten else (-0.4, -2.2)
    arrow_arc(img, (head[0] + 20, head[1]), 190, a0, a0 + (a1 - a0) * ease((u % (d * 0.5)) / (d * 0.3)))
    img = G.click_rings(img, head[0] + 20, head[1], u, period=0.16)
    G.outlined_label(img, '2-WAY RATCHET', W * 0.47, 705, sz=62)
    return img, {}


def shot_ratchet_b(u, d):
    img = G.paper(4)
    spr = sprite('ratchet')
    for k, (lab, dirn, x) in enumerate((('TIGHTEN', 1, 300), ('LOOSEN', -1, 720))):
        appear = u - k * 0.25
        if appear < 0:
            continue
        s = back_out(appear / 0.25)
        ang = dirn * 0.5 * math.sin(u * 8)
        card = G.extrude(spr, yaw=0.2 * dirn, roll=ang, depth=8, dark=0.4)
        G.blit(img, card, x, 440, scale=1.35 * s)
        arrow_arc(img, (x, 440 - 377 * 1.35 * 0.42), 120, -math.pi / 2 - 1.3 * dirn, -math.pi / 2 + 1.3 * dirn * ease(appear / 0.4))
        lt = G.text_rgba(lab, 64, fill=(255, 255, 255), box=G.RED, sw=0, shadow=6)
        G.blit(img, lt, x, 705, scale=s)
    return img, {}


def shot_bits(u, d):
    img = G.paper(5)
    holder = sprite('holder')
    bits = sprite('bits')
    hx, hy = W * 0.47, 450
    G.shadow_ellipse(img, hx, 660, 150, 20, 0.3)
    hc = G.extrude(holder, yaw=0.3 * math.sin(u * 3), depth=8, dark=0.4)
    G.blit(img, hc, hx, hy, scale=1.55)
    # 10 bits, sliced from the real strip, fly in one after another
    n = 10
    bw = bits.shape[1] / n
    top = hy - holder.shape[0] * 1.55 / 2
    for k in range(n):
        tk = (u - k * 0.06) / 0.22
        if tk < 0:
            continue
        b = bits[:, int(k * bw):int((k + 1) * bw)]
        ang0 = k * 0.63
        sx, sy = hx + 430 * math.cos(ang0), hy - 80 + 330 * math.sin(ang0)
        e = ease(tk)
        if k < n - 1 or tk < 1:
            x = sx + (hx - sx) * e
            y = sy + (top - 40 - sy) * e
            if tk >= 1:
                continue
            G.blit(img, b, x, y, scale=1.8)
        else:
            G.blit(img, b, hx, top - 40, scale=1.8)
            img = G.click_rings(img, hx, top - 30, u, period=0.25, col=(60, 60, 230))
    # magnet field lines
    for k in range(3):
        r = 60 + k * 45 + 20 * math.sin(u * 8)
        cv2.ellipse(img, (int(hx), int(top - 20)), (int(r), int(r * 0.5)), 0, 200, 340, (60, 60, 230), 4, cv2.LINE_AA)
    G.outlined_label(img, 'MAGNETIC BITS', W * 0.47, 705, sz=62)
    return img, {}


def shot_levers(u, d):
    return product_card(u, d, 'levers', 6, 1.65, 'TIRE LEVER', cy=420, sway=0.4), {}


def shot_fold(u, d):
    img = G.paper(7)
    p = ease((u - 0.1) / (d * 0.6))
    a = sprite('open')
    b = sprite('folded')
    G.shadow_ellipse(img, W * 0.47, 640, 260, 22, 0.3)
    if p < 1:
        ca = G.extrude(a, yaw=0.3 * math.sin(u * 3) + p * 1.2, depth=10, dark=0.35)
        G.blit(img, ca, W * 0.47, 400, scale=0.62 * (1 - 0.5 * p), alpha=1 - p)
    if p > 0:
        cb = G.extrude(b, yaw=-1.2 * (1 - p) + 0.25 * math.sin(u * 3), depth=10, dark=0.35)
        G.blit(img, cb, W * 0.47, 400, scale=0.42 * (0.6 + 0.4 * p), alpha=p)
    G.outlined_label(img, 'FOLDS UP SMALL', W * 0.47, 705, sz=62)
    return img, {}


def shot_pouch(u, d):
    img = G.paper(8)
    pouch = sprite('pouch')
    tool = sprite('folded')
    G.shadow_ellipse(img, W * 0.47, 640, 330, 24, 0.32)
    drop = ease(u / (d * 0.55))
    ty = 100 + drop * 340
    G.blit(img, G.extrude(tool, yaw=0.2, roll=0.3 * (1 - drop), depth=8, dark=0.35), W * 0.47 + 40, ty, scale=0.3)
    pc = G.extrude(pouch, yaw=0.15 * math.sin(u * 3), depth=10, dark=0.35)
    G.blit(img, pc, W * 0.47, 530, scale=1.3)
    if drop >= 1:
        img = G.click_rings(img, W * 0.47, 480, u, period=0.35)
    G.outlined_label(img, 'OWN POUCH', W * 0.47, 705, sz=62)
    return img, {}


def garage_setup(u, bar_twist, expr, hand_off=0.0):
    m, L, sky = setmesh('garage')
    bm, g, p, R = A.bike_world(np.array([-0.1, 0.32, -0.6]), wheel_ang=0.2, bar_twist=bar_twist)
    stem = A.BikeGeo.ht_top + np.array([-0.1, 0.32 + 0.03, -0.6])
    hand_r = stem + np.array([0.06, 0.07 + 0.015 * math.sin(hand_off), 0.06 * math.cos(hand_off)])
    P = A.pose_stand((0.78, 0, -0.25), yaw=math.pi * 0.92, expr=expr, hand_r=hand_r, hand_l=g[1] + np.array([0.0, 0.03, 0]), head_tilt=-0.35, t=u)
    tool = A.multitool_mesh().tf(s=2.2, R=rz(hand_off * 0.6), t=hand_r + np.array([-0.02, -0.04, 0]))
    return m, L, sky, cat([m, bm, A.dummy_mesh(P), tool]), P, stem


def shot_garage_ratchet(u, d):
    hand = math.sin(u * 16) * 0.8
    m, L, sky, mesh, P, stem = garage_setup(u, 0.45 * (1 - ease(u / d) * 0.3), 'neutral', hand)
    eye = stem + np.array([-0.55, 0.32, 0.95])
    cam = Camera(eye, aim(eye, stem + np.array([0.05, 0.0, 0.05]), 700, 44, x=W * 0.45), fov=44)
    img = r3d(mesh, cam, L, sky)
    sp = proj(stem, cam)
    img = G.click_rings(img, sp[0], sp[1], u, period=0.13)
    G.leader_label(img, 'STEM BOLT', (sp[0], sp[1]), (W * 0.40, 330), sz=70)
    return img, {}


def shot_garage_straight(u, d):
    tw = 0.32 * (1 - ease(u / 0.25))
    m, L, sky, mesh, P, stem = garage_setup(u, tw, 'hype', 0.0)
    cam = face_cam(P, 2.75 - 0.15 * u / d, dist=2.0 - 0.15 * u / d, fov=46, y=620)
    img = r3d(mesh, cam, L, sky)
    return img, {'cap_y': 1010, 'banner': 'FIXED'}


def shot_park(u, d):
    m, L, sky = setmesh('park')
    v = 5.8
    x = S.KICK_X - 2.2 + v * u
    k0x = S.KICK_X - 1.4
    lip_y = S.park_h(S.KICK_X, 0) + 0.55
    ramp_ang = math.atan2(0.55, 1.4)
    if x < k0x:
        y = S.park_h(x, 0); pitch = -math.atan(S.SLOPE_P); air = False
    elif x < S.KICK_X:
        f = (x - k0x) / 1.4
        y = S.park_h(k0x, 0) + f * (lip_y - S.park_h(k0x, 0)); pitch = ramp_ang * 0.9; air = False
    else:
        tt = (x - S.KICK_X) / v
        vy = v * math.sin(ramp_ang) * 1.1
        y = lip_y + vy * tt - 4.9 * tt * tt
        g_y = S.park_h(x, 0)
        pitch = math.atan2(vy - 9.8 * tt, v) * 0.8
        air = y > g_y
        if not air:
            y = g_y; pitch = -math.atan(S.SLOPE_P)
    pos = np.array([x, y, 0.0])
    wa = -(x / 0.37) * 0.8
    bm, g, p, R = A.bike_world(pos, pitch=pitch, wheel_ang=wa, spokes=6, knobs=False)
    P = A.rider_on_bike(R, pos, g, p, expr='hype', crouch=0.1 if air else 0.35, lean_f=0.3)
    cx = x - 0.3
    eye = np.array([cx - 1.2, S.park_h(cx, 4.5) + 0.35, 4.6])
    cam = Camera(eye, aim(eye, pos + np.array([0, 0.9, 0]), 520, 54, x=W * 0.5), fov=54)
    img = r3d(cat([m, bm, A.dummy_mesh(P)]), cam, L, sky)
    return img, {'land_x': None}


def shot_price(u, d):
    return product_card(u, d, 'kit', 9, 0.42, 'ROCKBROS MULTI-TOOL', cy=390, sway=0.35, price=True, reveal=False), {}


def shot_end(u, d):
    img = G.paper(10)
    logo = sprite('logo')
    rv = min(1.0, u / 0.35)
    G.blit(img, G.extrude(G.pixel_reveal(logo, rv), yaw=0.15 * math.sin(u * 2), depth=6, dark=0.5), W * 0.47, 420, scale=1.05)
    if u > 0.25:
        s = back_out((u - 0.25) / 0.25)
        url = G.text_rgba('APXBIKE.COM', 110, fill=(255, 255, 255), box=G.RED, sw=0, pad=(40, 16), shadow=10)
        G.blit(img, G.extrude(url, yaw=0.12 * math.sin(u * 2.5), depth=10), W * 0.47, 690, scale=s)
    if u > 0.5:
        s = back_out((u - 0.5) / 0.25)
        tag = G.text_rgba('LINK IN BIO', 84, fill=(255, 255, 255), stroke=(0, 0, 0), sw=0, box=(20, 20, 20), pad=(34, 12), shadow=8)
        G.blit(img, tag, W * 0.47, 1080, scale=s)
        # arrow pointing down to bio
        ax, ay = int(W * 0.47), int(1190 + 14 * math.sin(u * 10))
        cv2.fillConvexPoly(img, np.array([[ax - 40, ay], [ax + 40, ay], [ax, ay + 50]]), G.RED, cv2.LINE_AA)
    return img, {}


# ------------------------------------------------------------------ timeline


def build_timeline():
    sh = []

    def add(t0, t1, fn):
        sh.append((t0, t1, fn))

    s0, e0 = sent(0)
    add(0.0, word_t(0, 4), shot_desert_chase)           # "one loose bolt can"
    add(word_t(0, 4), sent(1)[0], shot_desert_freeze)   # "end your whole ride"
    add(sent(1)[0], sent(2)[0], shot_pocket_q)          # unless this is in your pocket
    add(sent(2)[0], word_t(2, 5), shot_trailhead_walk)  # my stem slipped and I walked
    add(word_t(2, 5), sent(3)[0], shot_trailhead_face)  # all the way back
    add(sent(3)[0], word_t(3, 3), shot_living)          # so I grabbed this
    add(word_t(3, 3), sent(4)[0], shot_phone)           # from apxbike.com
    add(sent(4)[0], word_t(4, 3), shot_pocket_payoff)   # the rock bros folding
    add(word_t(4, 3), sent(5)[0], shot_product_hero)    # ratchet multi-tool
    add(sent(5)[0], word_t(5, 5), shot_ratchet_a)       # a two-way ratchet for
    add(word_t(5, 5), sent(6)[0], shot_ratchet_b)       # tightening and loosening
    add(sent(6)[0], word_t(6, 5), shot_bits)            # magnetic bits that lock in
    add(word_t(6, 5), sent(7)[0], shot_levers)          # and a tire lever too
    add(sent(7)[0], word_t(7, 4), shot_fold)            # it folds up small
    add(word_t(7, 4), sent(8)[0], shot_pouch)           # and rides in its own pouch
    add(sent(8)[0], word_t(8, 2), shot_garage_ratchet)  # stem tight
    add(word_t(8, 2), word_t(8, 4), shot_garage_straight)  # bars straight
    add(word_t(8, 4), sent(9)[0], shot_park)            # back on the trail
    add(sent(9)[0], sent(10)[0], shot_price)            # and it's only 39.49
    add(sent(10)[0], TOTAL, shot_end)                   # check out the link in my bio
    return sh


SHOTS = build_timeline()

# caption chunks
FIX = {'apxbike': 'apxbike.com', '.com.': '', '39': PRICE, '.49.': '', 'multi': 'multi-tool', '-tool.': '',
       'two': 'two-way', '-way': '', 'bros.': 'bros'}


def caption_chunks():
    chunks = []
    for si, s in enumerate(SENT):
        ws = []
        for w, a, b in s['words']:
            t = w.lower().strip(',').rstrip('.')
            key = w.lower()
            if key in FIX:
                t = FIX[key]
            elif t in FIX:
                t = FIX[t]
            if t == '':
                if ws:
                    ws[-1] = (ws[-1][0], ws[-1][1], b)
                continue
            ws.append((t, a, b))
        i = 0
        while i < len(ws):
            w, a, b = ws[i]
            grp = [w]
            if i + 1 < len(ws) and len(w) + len(ws[i + 1][0]) <= 10 and not w.startswith('$'):
                grp.append(ws[i + 1][0]); b = ws[i + 1][2]; i += 1
            chunks.append((' '.join(grp), a))
            i += 1
        # end time
    out = []
    for k, (txt, a) in enumerate(chunks):
        b = chunks[k + 1][1] if k + 1 < len(chunks) else TOTAL
        out.append((txt, a, b))
    return out


CAPS = caption_chunks()


def frame(fi):
    t = fi / FPS
    for k, (t0, t1, fn) in enumerate(SHOTS):
        if t0 <= t < t1 or k == len(SHOTS) - 1:
            break
    u = t - t0
    img, meta = fn(u, t1 - t0)
    img = np.ascontiguousarray(img)
    if meta.get('banner'):
        G.banner(img, meta['banner'], y=230)
    cap_y = meta.get('cap_y', 864)
    for txt, a, b in CAPS:
        if a <= t < b:
            pop = back_out((t - a) / 0.08)
            ct = G.text_rgba(txt, 118, fill=(255, 255, 255), stroke=(0, 0, 0), sw=10, shadow=8)
            if ct.shape[1] > 900:
                ct = cv2.resize(ct, (900, int(ct.shape[0] * 900 / ct.shape[1])), interpolation=cv2.INTER_AREA)
            G.blit(img, ct, W * 0.47, cap_y, scale=0.85 + 0.15 * pop)
            break
    # white flash on every cut: 60% for 2 frames, then 25% for 2
    lf = int(round(u * FPS))
    if k > 0 or fi > 0:
        a = 0.6 if lf < 2 else (0.25 if lf < 4 else 0)
        img = G.flash(img, a)
    return img


def _work(fi):
    return fi, frame(fi).tobytes()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out', 'video_noaudio.mp4')
    n = int(math.ceil(TOTAL * FPS))
    if len(sys.argv) > 2 and sys.argv[2] == 'stills':
        os.makedirs(os.path.join(ROOT, 'out', 'stills'), exist_ok=True)
        for t0, t1, fn in SHOTS:
            fi = int((t0 + (t1 - t0) * 0.6) * FPS)
            cv2.imwrite(os.path.join(ROOT, 'out', 'stills', '%04d_%s.jpg' % (fi, fn.__name__)), frame(fi))
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H),
                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', out],
                          stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for fi, buf in pool.imap(_work, range(n), chunksize=4):
            ff.stdin.write(buf)
            if fi % 60 == 0:
                print('frame', fi, '/', n, flush=True)
    ff.stdin.close()
    ff.wait()
    print('done', out)


if __name__ == '__main__':
    main()
