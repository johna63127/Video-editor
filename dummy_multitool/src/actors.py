"""The yellow dummy (lofted superellipse body, baggy clothes, half-shell helmet,
painted face) and a low-poly trail bike. X forward, Y up, Z rider's right."""
import math
import numpy as np
from eng3d import (Mesh, cat, nrm, bone_loft, box, cyl, sphere, torus, quad, loft,
                   rot_axis, rz, ry, frame_from, superellipse)

# BGR palette
SKIN = (40, 198, 246)
SKIN_D = (30, 165, 215)
TEE = (34, 32, 30)
PRINT_R = (40, 40, 220)
WHITE = (238, 238, 238)
DENIM = (168, 118, 66)
DENIM_L = (196, 150, 98)
SHOE = (236, 236, 236)
SOLE = (90, 90, 95)
HELM = (246, 246, 246)
HELM_R = (42, 40, 214)
DARK = (28, 26, 26)
FLESH = (120, 140, 232)
FRAME = (20, 108, 250)      # APX orange
FRAME_D = (16, 80, 190)
TIRE = (36, 36, 40)
RIM = (58, 58, 64)
SPOKE = (185, 185, 190)
GOLD = (50, 165, 225)
BLACK = (24, 24, 26)

LEN = dict(thigh=0.44, shin=0.45, uarm=0.30, farm=0.27)


def ik2(A, T, l1, l2, pole):
    A = np.asarray(A, float); T = np.asarray(T, float)
    d = T - A
    L = np.linalg.norm(d)
    L = min(max(L, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    dirv = nrm(d)
    a = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - a * a, 0))
    p = np.asarray(pole, float)
    p = p - dirv * np.dot(p, dirv)
    p = nrm(p)
    J = A + dirv * a + p * h
    E = A + dirv * L
    return J, E


class Pose:
    """World-space joints. Build with helpers below."""

    def __init__(self, pelvis, chest, fwd, side, head_tilt=0.0, head_yaw=0.0,
                 hand_l=None, hand_r=None, foot_l=None, foot_r=None,
                 elbow_pole_l=None, elbow_pole_r=None, knee_pole=None,
                 foot_fwd_l=None, foot_fwd_r=None, expr='neutral', fist=True):
        self.pelvis = np.asarray(pelvis, float)
        self.chest = np.asarray(chest, float)
        self.fwd = nrm(fwd)
        self.side = nrm(side)
        self.expr = expr
        up = nrm(self.chest - self.pelvis)
        self.up = up
        self.neck = self.chest + up * 0.02
        # head frame
        hf = self.fwd * math.cos(head_tilt) + up * math.sin(head_tilt)
        hf = nrm(hf)
        if head_yaw:
            hf = rot_axis(up, head_yaw) @ hf
        hs = nrm(np.cross(hf, up))
        hu = nrm(np.cross(hs, hf))
        self.hf, self.hs, self.hu = hf, hs, hu
        self.head0 = self.neck + up * 0.08
        sw = 0.205
        self.sh_l = self.chest - self.side * sw - up * 0.035
        self.sh_r = self.chest + self.side * sw - up * 0.035
        hw = 0.095
        self.hip_l = self.pelvis - self.side * hw
        self.hip_r = self.pelvis + self.side * hw
        dn = -up
        self.hand_l = np.asarray(hand_l if hand_l is not None else self.sh_l + dn * 0.55, float)
        self.hand_r = np.asarray(hand_r if hand_r is not None else self.sh_r + dn * 0.55, float)
        epl = elbow_pole_l if elbow_pole_l is not None else (-self.side * 0.6 - self.fwd * 0.8)
        epr = elbow_pole_r if elbow_pole_r is not None else (self.side * 0.6 - self.fwd * 0.8)
        self.el_l, self.hand_l = ik2(self.sh_l, self.hand_l, LEN['uarm'], LEN['farm'], epl)
        self.el_r, self.hand_r = ik2(self.sh_r, self.hand_r, LEN['uarm'], LEN['farm'], epr)
        kp = knee_pole if knee_pole is not None else self.fwd
        fl = np.asarray(foot_l if foot_l is not None else self.hip_l + dn * 0.86, float)
        fr = np.asarray(foot_r if foot_r is not None else self.hip_r + dn * 0.86, float)
        self.kn_l, self.an_l = ik2(self.hip_l, fl, LEN['thigh'], LEN['shin'], kp - self.side * 0.15)
        self.kn_r, self.an_r = ik2(self.hip_r, fr, LEN['thigh'], LEN['shin'], kp + self.side * 0.15)
        self.ff_l = nrm(foot_fwd_l if foot_fwd_l is not None else self.fwd)
        self.ff_r = nrm(foot_fwd_r if foot_fwd_r is not None else self.fwd)
        self.fist = fist


def _hash_seed(*a):
    return int(abs(hash(a))) % (2 ** 31)


def head_mesh(P, expr):
    hs, hu, hf, h0 = P.hs, P.hu, P.hf, P.head0
    H = 0.25
    # box head with square jaw
    prof = [(0.0, 0.070, 0.080, 3.2), (0.12, 0.084, 0.094, 3.6), (0.45, 0.090, 0.104, 3.8),
            (0.78, 0.090, 0.104, 3.6), (1.0, 0.074, 0.090, 3.0)]
    head = bone_loft(h0, h0 + hu * H, hs, prof, SKIN, n=16)
    parts = [head]
    # ears
    for s in (-1, 1):
        parts.append(box(h0 + hu * 0.12 + hs * s * 0.094 - hf * 0.005, (0.03, 0.055, 0.018), SKIN_D,
                         R=np.stack([hf, hu, hs], 1)))
    # nose
    parts.append(box(h0 + hu * 0.115 + hf * 0.108, (0.02, 0.05, 0.03), SKIN_D, R=np.stack([hf, hu, hs], 1)))
    parts.append(face_decals(P, expr))
    parts.append(helmet_mesh(P))
    return cat(parts)


def _dq(P, s0, y0, w, h, col, ang=0.0, depth=0.1065, bias=0.04):
    """Face decal quad centered at (s0,y0) on head front."""
    hs, hu, hf, h0 = P.hs, P.hu, P.hf, P.head0
    c, s = math.cos(ang), math.sin(ang)
    pts = []
    for (dx, dy) in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        x = s0 + dx * c - dy * s
        y = y0 + dx * s + dy * c
        pts.append(h0 + hs * x + hu * y + hf * depth)
    m = quad(*pts, col)
    return m.set(bias=bias, unlit=True)


def face_decals(P, expr):
    d = []
    eye_y, brow_y, mouth_y = 0.145, 0.178, 0.062
    eh = {'neutral': 0.016, 'hype': 0.018, 'shock': 0.024, 'smirk': 0.013, 'annoyed': 0.008}[expr]
    ew = 0.020 if expr != 'shock' else 0.024
    for sgn in (-1, 1):
        d.append(_dq(P, sgn * 0.036, eye_y, ew + 0.008, eh + 0.008, (245, 245, 245), bias=0.03))
        d.append(_dq(P, sgn * 0.036 + 0.002, eye_y, ew * 0.6, eh, (22, 20, 20), bias=0.05))
    # brows (heavy)
    for sgn in (-1, 1):
        if expr == 'neutral':
            ang, dy = 0.0, 0.0
        elif expr == 'hype':
            ang, dy = -sgn * 0.12, 0.012
        elif expr == 'shock':
            ang, dy = -sgn * 0.25, 0.022
        elif expr == 'smirk':
            ang, dy = (0.0, 0.014) if sgn > 0 else (sgn * 0.12, -0.002)
        else:  # annoyed: V toward center
            ang, dy = sgn * 0.38, -0.004
        d.append(_dq(P, sgn * 0.038, brow_y + dy, 0.050, 0.016, (30, 40, 55), ang=ang, bias=0.06))
    # mouth
    if expr == 'neutral':
        d.append(_dq(P, 0, mouth_y, 0.05, 0.010, (40, 40, 60)))
    elif expr == 'hype':
        d.append(_dq(P, 0, mouth_y - 0.004, 0.066, 0.036, (30, 25, 70)))
        d.append(_dq(P, 0, mouth_y + 0.008, 0.056, 0.010, (240, 240, 240), bias=0.06))
    elif expr == 'shock':
        d.append(_dq(P, 0, mouth_y - 0.006, 0.032, 0.040, (30, 25, 60)))
    elif expr == 'smirk':
        d.append(_dq(P, 0.012, mouth_y + 0.004, 0.050, 0.010, (40, 40, 60), ang=0.22))
    else:  # annoyed frown
        d.append(_dq(P, -0.016, mouth_y, 0.034, 0.010, (40, 40, 60), ang=0.30))
        d.append(_dq(P, 0.016, mouth_y, 0.034, 0.010, (40, 40, 60), ang=-0.30))
    return cat(d)


def helmet_mesh(P):
    hs, hu, hf, h0 = P.hs, P.hu, P.hf, P.head0
    R = np.stack([hf, hu, hs], 1)  # local (fwd, up, side) -> world
    c = h0 + hu * 0.205 - hf * 0.012
    sc = np.array([0.158, 0.128, 0.132])  # fwd, up, side radii
    tris, ins = [], []
    nu, nv = 22, 8
    for i in range(nv):
        t0, t1 = (math.pi * 0.58) * i / nv, (math.pi * 0.58) * (i + 1) / nv
        for j in range(nu):
            p0, p1 = 2 * math.pi * j / nu, 2 * math.pi * (j + 1) / nu
            def L(t, p):
                return np.array([math.sin(t) * math.cos(p), math.cos(t), math.sin(t) * math.sin(p)]) * sc
            a, b, cc, d = L(t0, p0), L(t0, p1), L(t1, p1), L(t1, p0)
            pm = (p0 + p1) / 2
            # ear cut-outs: skip lowest ring at the sides
            if i == nv - 1 and abs(math.sin(pm)) > 0.8:
                continue
            if i > 0:
                tris.append([a, b, cc]); ins.append([0, 0, 0])
            tris.append([a, cc, d]); ins.append([0, 0, 0])
    from eng3d import orient_out
    V = orient_out(np.array(tris), np.array(ins, float))
    shell = Mesh(V @ R.T + c, HELM, cull=False, cap=(70, 70, 70))
    parts = [shell]
    # red center ridge (series of boxes following arc)
    for k in range(7):
        t = -0.9 + k * 0.3
        pt = np.array([math.sin(t) * sc[0] * 1.03, math.cos(t) * sc[1] * 1.03, 0])
        tang = np.array([math.cos(t), -math.sin(t), 0])
        Rk = np.stack([tang, np.cross([0, 0, 1], tang), [0, 0, 1]], 1)
        parts.append(box(pt, (0.062, 0.012, 0.026), HELM_R, R=Rk).tf(R=R, t=c))
    # rim band (red) along bottom edge
    tb = math.pi * 0.58
    k = 26
    ring_hi, ring_lo = [], []
    for j in range(k):
        p = 2 * math.pi * j / k
        e = np.array([math.sin(tb) * math.cos(p), math.cos(tb), math.sin(tb) * math.sin(p)]) * sc * 1.04
        ring_hi.append(e + np.array([0, 0.012, 0]))
        ring_lo.append(e + np.array([0, -0.014, 0]))
    band = loft([np.array(ring_hi), np.array(ring_lo)],
                [np.array([0, ring_hi[0][1], 0]), np.array([0, ring_lo[0][1], 0])], HELM_R, caps=False, cull=False)
    parts.append(band.tf(R=R, t=c))
    # side vents
    for s in (-1, 1):
        for vv in range(3):
            ang = -0.5 + vv * 0.45
            pos = np.array([math.sin(ang) * 0.12, 0.05, s * 0.105])
            parts.append(box(pos, (0.035, 0.012, 0.02), DARK).tf(R=R, t=c).set(bias=0.02))
    # thick peak sticking out front
    peak = box((sc[0] * 0.92 + 0.03, -0.012, 0), (0.075, 0.02, 0.17), HELM, R=rz(-0.32))
    peak_edge = box((sc[0] * 0.92 + 0.066, -0.024, 0), (0.012, 0.024, 0.175), HELM_R, R=rz(-0.32))
    parts += [peak.tf(R=R, t=c), peak_edge.tf(R=R, t=c)]
    return cat(parts)


def torso_mesh(P, sliced=False):
    up, side, fwd = P.up, P.side, P.fwd
    parts = []
    body = bone_loft(P.pelvis - up * 0.02, P.neck, side,
                     [(0, 0.16, 0.11), (0.3, 0.14, 0.10), (0.62, 0.19, 0.12), (0.82, 0.22, 0.115), (1.0, 0.10, 0.075)],
                     SKIN, n=16)
    body = body.set(cap=FLESH)
    if getattr(P, 'show_hidden', False):
        parts.append(body)
    # baggy tee: neck -> below waist with zig-zag hem
    tee = bone_loft(P.neck + up * 0.005, P.pelvis - up * 0.13, side,
                    [(0.0, 0.125, 0.09), (0.14, 0.24, 0.15), (0.42, 0.235, 0.165), (0.75, 0.225, 0.17),
                     (1.0, 0.235, 0.175)],
                    TEE, n=18, jitter=0.045, seed=11, hem=0.03, caps=False)
    tee = tee.set(cull=False, cap=(60, 60, 64))
    parts.append(tee)
    # chest print (red block + white stripe)
    c0 = P.chest - up * 0.15 + fwd * 0.172
    def dec(cent, w, h, col, b):
        pts = [cent - side * w / 2 - up * h / 2, cent + side * w / 2 - up * h / 2,
               cent + side * w / 2 + up * h / 2, cent - side * w / 2 + up * h / 2]
        return quad(*pts, col).set(bias=b, unlit=True)
    parts.append(dec(c0, 0.15, 0.09, PRINT_R, 0.03))
    parts.append(dec(c0 + up * 0.012, 0.15, 0.022, WHITE, 0.05))
    parts.append(dec(c0 - up * 0.03, 0.08, 0.012, WHITE, 0.05))
    # neck
    parts.append(cyl(P.neck - up * 0.02, P.head0 + P.hu * 0.03, 0.055, SKIN, n=10))
    return cat(parts)


def arm_mesh(P, s):
    sh = P.sh_l if s < 0 else P.sh_r
    el = P.el_l if s < 0 else P.el_r
    ha = P.hand_l if s < 0 else P.hand_r
    side = P.side * s
    parts = []
    parts.append(bone_loft(sh, el, side, [(0, 0.068, 0.072), (0.28, 0.078, 0.082), (0.62, 0.060, 0.066), (1, 0.046, 0.046)],
                           SKIN, n=12).set(cap=FLESH))
    parts.append(sphere(sh, 0.075, SKIN, nu=10, nv=6))
    parts.append(bone_loft(el, ha, side, [(0, 0.048, 0.048), (0.25, 0.056, 0.060), (1, 0.034, 0.030)], SKIN, n=12).set(cap=FLESH))
    # wide sleeve
    parts.append(bone_loft(sh - (el - sh) * 0.15, sh + (el - sh) * 0.46, side,
                           [(0, 0.105, 0.11), (0.5, 0.118, 0.12), (1, 0.128, 0.125)], TEE, n=12,
                           jitter=0.06, seed=21 + s, hem=0.03, caps=False).set(cull=False, cap=(60, 60, 64)))
    # fist
    d = nrm(ha - el)
    parts.append(bone_loft(ha - d * 0.005, ha + d * 0.085, side, [(0, 0.040, 0.030, 3), (0.6, 0.048, 0.040, 3), (1, 0.040, 0.036, 3)],
                           SKIN, n=10))
    return cat(parts)


def leg_mesh(P, s, only=None):
    hip = P.hip_l if s < 0 else P.hip_r
    kn = P.kn_l if s < 0 else P.kn_r
    an = P.an_l if s < 0 else P.an_r
    ff = P.ff_l if s < 0 else P.ff_r
    parts = []
    if getattr(P, 'show_hidden', False):
        parts.append(bone_loft(hip, kn, ff, [(0, 0.072, 0.072), (1, 0.055, 0.055)], SKIN, n=10).set(cap=FLESH))
    parts.append(sphere(kn, 0.058, SKIN, nu=10, nv=6))
    # shin with calf bulge toward the back
    parts.append(bone_loft(kn, an, ff, [(0, 0.055, 0.052), (0.28, 0.066, 0.062), (0.7, 0.045, 0.042), (1, 0.036, 0.034)],
                           SKIN, n=12).set(cap=FLESH))
    # jorts leg, wide, knee length, zig-zag hem
    dkn = nrm(kn - hip)
    jl = bone_loft(hip - dkn * 0.04, kn + dkn * 0.07, ff,
                   [(0, 0.118, 0.118), (0.5, 0.125, 0.127), (1.0, 0.135, 0.132)], DENIM, n=14,
                   jitter=0.05, seed=31 + s, hem=0.022, caps=False).set(cull=False, cap=(110, 75, 45))
    if only == 'jorts':
        return jl
    if only != 'rest':
        parts.append(jl)
    # shoe
    up = np.array([0, 1.0, 0])
    sd = nrm(np.cross(ff, up))
    R = np.stack([ff, nrm(np.cross(sd, ff)), sd], 1)
    parts.append(box(an + ff * 0.055 - R[:, 1] * 0.035, (0.27, 0.085, 0.11), SHOE, R=R))
    parts.append(box(an + ff * 0.055 - R[:, 1] * 0.08, (0.28, 0.022, 0.115), SOLE, R=R))
    parts.append(box(an + ff * 0.10 - R[:, 1] * 0.012 + sd * 0.0, (0.10, 0.012, 0.112), (60, 60, 200), R=R).set(bias=0.01))
    if only == 'rest':
        parts = [p for p in parts if p is not None]
    return cat(parts)


def jorts_hips(P):
    up, side, fwd = P.up, P.side, P.fwd
    m = bone_loft(P.pelvis + up * 0.07, P.pelvis - up * 0.13, side,
                  [(0, 0.19, 0.135), (0.5, 0.205, 0.14), (1, 0.21, 0.14)], DENIM, n=16, jitter=0.05, seed=41)
    belt = bone_loft(P.pelvis + up * 0.075, P.pelvis + up * 0.05, side, [(0, 0.192, 0.137), (1, 0.194, 0.138)],
                     (40, 60, 90), n=16, caps=False)
    return cat([m.set(cap=(110, 75, 45)), belt])


def dummy_mesh(P):
    return cat([torso_mesh(P), jorts_hips(P), arm_mesh(P, -1), arm_mesh(P, 1), leg_mesh(P, -1), leg_mesh(P, 1),
                head_mesh(P, P.expr)])


# ------------------------------------------------------------------ poses

def pose_stand(base, yaw=0.0, expr='neutral', arms='down', t=0.0, head_yaw=0.0, head_tilt=0.0, hand_l=None, hand_r=None):
    base = np.asarray(base, float)
    fwd = np.array([math.cos(yaw), 0, -math.sin(yaw)])
    side = nrm(np.cross(fwd, [0, 1, 0]))
    br = 0.006 * math.sin(t * 2.5)
    pelvis = base + np.array([0, 0.95 + br, 0])
    chest = pelvis + np.array([0, 0.52, 0]) + fwd * 0.02
    up = np.array([0, 1.0, 0])
    if hand_l is None:
        hand_l = pelvis - side * 0.27 - up * 0.02 + fwd * 0.04
    if hand_r is None:
        hand_r = pelvis + side * 0.27 - up * 0.02 + fwd * 0.04
    return Pose(pelvis, chest, fwd, side, head_yaw=head_yaw, head_tilt=head_tilt, hand_l=hand_l, hand_r=hand_r,
                foot_l=base - side * 0.13 + up * 0.08, foot_r=base + side * 0.13 + up * 0.08,
                elbow_pole_l=-side - fwd * 0.3, elbow_pole_r=side - fwd * 0.3, expr=expr)


def pose_walk(base, yaw, phase, expr='neutral', hand_l=None, hand_r=None, head_yaw=0.0):
    base = np.asarray(base, float)
    fwd = np.array([math.cos(yaw), 0, -math.sin(yaw)])
    side = nrm(np.cross(fwd, [0, 1, 0]))
    up = np.array([0, 1.0, 0])
    s = math.sin(phase)
    bob = 0.025 * abs(math.cos(phase))
    pelvis = base + up * (0.93 + bob)
    chest = pelvis + up * 0.52 + fwd * 0.04
    stride = 0.30
    fl = base - side * 0.12 + fwd * (s * stride) + up * (0.08 + 0.07 * max(0, -math.cos(phase)) * (s < 0.9))
    fr = base + side * 0.12 - fwd * (s * stride) + up * (0.08 + 0.07 * max(0, math.cos(phase)) * (s > -0.9))
    if hand_l is None:
        hand_l = pelvis - side * 0.26 - fwd * s * 0.18 + up * 0.0
    if hand_r is None:
        hand_r = pelvis + side * 0.26 + fwd * s * 0.18
    return Pose(pelvis, chest, fwd, side, hand_l=hand_l, hand_r=hand_r, foot_l=fl, foot_r=fr,
                elbow_pole_l=-side - fwd * 0.4, elbow_pole_r=side - fwd * 0.4, expr=expr, head_yaw=head_yaw)


def pose_sit(seat, yaw, expr='neutral', hand_l=None, hand_r=None, head_tilt=-0.25):
    seat = np.asarray(seat, float)
    fwd = np.array([math.cos(yaw), 0, -math.sin(yaw)])
    side = nrm(np.cross(fwd, [0, 1, 0]))
    up = np.array([0, 1.0, 0])
    pelvis = seat + up * 0.10
    chest = pelvis + up * 0.50 + fwd * 0.06
    floor_y = 0.0
    fl = np.array([0, floor_y + 0.08, 0]) + (seat - side * 0.13 + fwd * 0.50) * np.array([1, 0, 1])
    fr = np.array([0, floor_y + 0.08, 0]) + (seat + side * 0.13 + fwd * 0.50) * np.array([1, 0, 1])
    return Pose(pelvis, chest, fwd, side, hand_l=hand_l, hand_r=hand_r, foot_l=fl, foot_r=fr,
                elbow_pole_l=-side * 0.5 - fwd * 0.2 - up, elbow_pole_r=side * 0.5 - fwd * 0.2 - up,
                knee_pole=fwd + up, expr=expr, head_tilt=head_tilt)


# ------------------------------------------------------------------ bike

class BikeGeo:
    rear = np.array([-0.62, 0.37, 0.0])
    front = np.array([0.58, 0.37, 0.0])
    bb = np.array([-0.12, 0.32, 0.0])
    st_top = np.array([-0.29, 0.86, 0.0])
    ht_top = np.array([0.40, 0.98, 0.0])
    ht_bot = np.array([0.46, 0.82, 0.0])
    saddle = np.array([-0.35, 0.91, 0.0])
    crank = 0.17
    wheel_r = 0.37


def wheel_mesh(center, angle, spokes=16, flat=False, knobs=True):
    c = np.asarray(center, float)
    R_tire = 0.335 if not flat else 0.30
    parts = [torus(c, (0, 0, 1), R_tire, 0.036, TIRE, nu=40, nv=8, ref=(1, 0, 0)),
             torus(c, (0, 0, 1), 0.298, 0.016, RIM, nu=36, nv=4, ref=(1, 0, 0)),
             cyl(c - np.array([0, 0, 0.055]), c + np.array([0, 0, 0.055]), 0.022, (150, 150, 155), n=10)]
    # spokes rotate with the wheel (angle decreases rolling forward)
    for k in range(spokes):
        a = angle + 2 * math.pi * k / spokes
        d = np.array([math.cos(a), math.sin(a), 0])
        zoff = 0.04 if k % 2 else -0.04
        p0 = c + np.array([0, 0, zoff])
        p1 = c + d * 0.29
        parts.append(cyl(p0, p1, 0.0035, SPOKE, n=4, caps=False))
    # tread knobs (help read rotation)
    for k in range(20 if knobs else 0):
        a = angle + 2 * math.pi * k / 20
        d = np.array([math.cos(a), math.sin(a), 0])
        Rk = np.stack([d, np.cross([0, 0, 1], d), [0, 0, 1]], 1)
        parts.append(box(c + d * (R_tire + 0.034), (0.018, 0.03, 0.06), (30, 30, 34), R=Rk))
    # valve cap marker
    a = angle + 0.3
    d = np.array([math.cos(a), math.sin(a), 0])
    parts.append(box(c + d * 0.285, (0.02, 0.02, 0.02), (40, 40, 220), R=np.stack([d, np.cross([0, 0, 1], d), [0, 0, 1]], 1)))
    return cat(parts)


def bike_local(wheel_ang=0.0, crank_ang=0.0, bar_twist=0.0, frame_col=FRAME, spokes=16, knobs=True):
    G = BikeGeo
    z = np.array([0, 0, 1.0])
    parts = []
    parts.append(wheel_mesh(G.rear, wheel_ang, spokes, knobs=knobs))
    parts.append(wheel_mesh(G.front, wheel_ang * 1.0 + 0.7, spokes, knobs=knobs))
    tr = 0.03
    # main frame
    parts.append(cyl(G.st_top + np.array([0.0, 0.0, 0]), G.ht_top + np.array([0, -0.02, 0]), 0.026, frame_col, n=12))
    parts.append(cyl(G.bb, G.ht_bot, 0.034, frame_col, n=12))
    parts.append(cyl(G.bb, G.st_top + np.array([0.01, 0.03, 0]), 0.028, frame_col, n=12))
    parts.append(cyl(G.ht_bot - (G.ht_top - G.ht_bot) * 0.1, G.ht_top + (G.ht_top - G.ht_bot) * 0.12, 0.034, frame_col, n=12))
    for s in (-1, 1):
        parts.append(cyl(G.bb + z * s * 0.04, G.rear + z * s * 0.065, 0.016, frame_col, n=8))
        parts.append(cyl(G.st_top + np.array([0.02, -0.05, 0]) + z * s * 0.02, G.rear + z * s * 0.065, 0.014, frame_col, n=8))
    # rear shock
    parts.append(cyl(G.st_top + np.array([0.12, -0.12, 0]), G.bb + np.array([0.05, 0.22, 0]), 0.022, BLACK, n=8))
    # fork
    steer = nrm(G.ht_top - G.ht_bot)
    crown = G.ht_bot - steer * 0.04
    parts.append(box(crown, (0.07, 0.04, 0.17), BLACK, R=np.stack([np.cross(steer, z), steer, z], 1)))
    for s in (-1, 1):
        top = crown + z * s * 0.065
        bot = G.front + z * s * 0.065
        mid = top + (bot - top) * 0.45
        parts.append(cyl(top, mid, 0.019, GOLD, n=10))
        parts.append(cyl(mid, bot + np.array([0, -0.02, 0]), 0.026, BLACK, n=10))
    # seatpost + saddle
    parts.append(cyl(G.st_top, G.saddle - np.array([0.0, 0.03, 0]), 0.016, BLACK, n=8))
    parts.append(box(G.saddle + np.array([0.02, 0, 0]), (0.25, 0.04, 0.12), BLACK, R=rz(-0.04)))
    parts.append(box(G.saddle + np.array([-0.06, 0.006, 0]), (0.08, 0.042, 0.124), (40, 40, 200), R=rz(-0.04)).set(bias=0.005))
    # drivetrain on the right (+z)
    parts.append(torus(G.bb + z * 0.06, z, 0.085, 0.008, (60, 60, 64), nu=20, nv=4, ref=(1, 0, 0)))
    parts.append(cyl(G.bb - z * 0.08, G.bb + z * 0.08, 0.02, (90, 90, 95), n=8))
    # chain
    for s in (1, -1):
        parts.append(cyl(G.bb + np.array([0, s * 0.085, 0.06]), G.rear + np.array([0, s * 0.05, 0.06]), 0.006, (110, 110, 115), n=4, caps=False))
    pedals = {}
    for s in (-1, 1):
        a = crank_ang + (0 if s > 0 else math.pi)
        d = np.array([math.cos(a), math.sin(a), 0])
        end = G.bb + d * G.crank + z * s * 0.10
        parts.append(cyl(G.bb + z * s * 0.085, end, 0.014, BLACK, n=6))
        ped = end + z * s * 0.05
        parts.append(box(ped, (0.10, 0.022, 0.10), (50, 50, 55)))
        pedals[s] = ped + np.array([0, 0.03, 0])
    # cockpit, rotated about steerer by bar_twist
    Rt = rot_axis(steer, bar_twist)
    piv = G.ht_top
    ck = []
    stem_end = piv + np.array([0.05, 0.025, 0])
    ck.append(box((piv + stem_end) / 2 + np.array([0, 0.005, 0]), (0.07, 0.035, 0.045), BLACK, R=rz(0.45)))
    barc = stem_end + np.array([0.0, 0.01, 0])
    pts = [barc + np.array(p) for p in ((-0.012, 0.035, -0.39), (-0.01, 0.035, -0.30), (0, 0, -0.08),
                                         (0, 0, 0.08), (-0.01, 0.035, 0.30), (-0.012, 0.035, 0.39))]
    for i in range(len(pts) - 1):
        ck.append(cyl(pts[i], pts[i + 1], 0.012, BLACK, n=8))
    grips = {}
    for s in (-1, 1):
        g0 = barc + np.array([-0.011, 0.035, s * 0.30])
        g1 = barc + np.array([-0.013, 0.035, s * 0.40])
        ck.append(cyl(g0, g1, 0.019, (40, 40, 44), n=10))
        ck.append(cyl(g0 - z * s * 0.008, g0 + z * s * 0.008, 0.023, (40, 40, 200), n=10))
        ck.append(box(g0 + np.array([0.04, -0.005, -s * 0.03]), (0.09, 0.012, 0.016), (60, 60, 64), R=ry(s * 0.4)))
        grips[s] = (g0 + g1) / 2
    ckm = cat(ck).tf(t=-piv).tf(R=Rt, t=piv)
    grips = {s: Rt @ (g - piv) + piv for s, g in grips.items()}
    parts.append(ckm)
    # brake rotors (help sell 'real' bike)
    for c in (G.rear, G.front):
        parts.append(torus(c - z * 0.07, z, 0.08, 0.006, (170, 170, 175), nu=18, nv=3, ref=(1, 0, 0)))
    return cat(parts), grips, pedals


def bike_world(pos, yaw=0.0, pitch=0.0, roll=0.0, wheel_ang=0.0, crank_ang=0.0, bar_twist=0.0, frame_col=FRAME, spokes=16, knobs=True):
    m, grips, pedals = bike_local(wheel_ang, crank_ang, bar_twist, frame_col, spokes, knobs)
    R = ry(yaw) @ rz(pitch) @ rot_axis((1, 0, 0), roll)
    pos = np.asarray(pos, float)
    tfp = lambda p: R @ p + pos
    return m.tf(R=R, t=pos), {s: tfp(g) for s, g in grips.items()}, {s: tfp(p) for s, p in pedals.items()}, R


def rider_on_bike(R, pos, grips, pedals, expr='neutral', crouch=0.0, lean_f=0.0, head_tilt=0.05, bob=0.0):
    """Attack position: standing on level pedals, knees/elbows bent."""
    fwd = R @ np.array([1.0, 0, 0])
    up = R @ np.array([0, 1.0, 0])
    side = R @ np.array([0, 0, 1.0])
    pelvis = pos + R @ np.array([-0.30 + lean_f * 0.05, 1.10 - crouch * 0.12 + bob, 0])
    chest = pelvis + up * (0.40 - crouch * 0.05) + fwd * (0.26 + lean_f * 0.06)
    return Pose(pelvis, chest, fwd, side, head_tilt=head_tilt,
                hand_l=grips[-1], hand_r=grips[1], foot_l=pedals[-1] + up * 0.06, foot_r=pedals[1] + up * 0.06,
                elbow_pole_l=-side * 0.9 - fwd * 0.2 + up * 0.1, elbow_pole_r=side * 0.9 - fwd * 0.2 + up * 0.1,
                knee_pole=fwd * 1.0 + side * 0.0, expr=expr)


# ------------------------------------------------------------------ product prop (3D multi-tool)

def multitool_mesh(open_amt=1.0):
    """Low-poly ROCKBROS folding ratchet tool in its real colors (black frame, chrome ratchet, red bit holder)."""
    parts = []
    # black folding frame
    parts.append(box((0, 0, 0), (0.03, 0.10, 0.016), (30, 30, 32)))
    parts.append(box((0, 0.052, 0), (0.032, 0.008, 0.018), (45, 45, 48)))
    # chrome ratchet handle
    parts.append(box((0.025, 0.0, 0), (0.012, 0.09, 0.012), (205, 205, 210)))
    parts.append(cyl((0.025, -0.05, -0.008), (0.025, -0.05, 0.008), 0.012, (205, 205, 210), n=10))
    # red bit holder
    parts.append(cyl((-0.025, 0.02, 0), (-0.025, 0.05, 0), 0.008, (40, 40, 215), n=10))
    parts.append(cyl((-0.025, -0.02, 0), (-0.025, 0.02, 0), 0.005, (190, 190, 195), n=8))
    return cat(parts)
