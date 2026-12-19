"""Yellow dummy rider, courier, bike and the Fenix BC15R model for the engine."""
import math
import numpy as np
import cv2
from engine import (Mesh, Quad, loft, box, cylinder, sphere, torus, norm, rot_y, rot_z, rot_x)

SKIN = (0.98, 0.78, 0.14)
SHIRT = (0.07, 0.07, 0.08)
DENIM = (0.26, 0.40, 0.62)
WHITE = (0.93, 0.93, 0.92)
RED = (0.85, 0.08, 0.08)
DARK = (0.05, 0.05, 0.06)
FLESH_CAP = (0.95, 0.55, 0.45)


def ik(root, target, l1, l2, pole):
    root = np.asarray(root, float); target = np.asarray(target, float)
    d = target - root
    dist = np.linalg.norm(d)
    dist_c = min(max(dist, 1e-3), l1 + l2 - 1e-3)
    u = d / max(dist, 1e-6)
    a = (l1 * l1 - l2 * l2 + dist_c * dist_c) / (2 * dist_c)
    h = math.sqrt(max(l1 * l1 - a * a, 0))
    p = np.asarray(pole, float); p = p - u * np.dot(p, u); p = norm(p)
    mid = root + u * a + p * h
    end = root + u * dist_c
    return mid, end


def quad_pts(c, r, u, w, h):
    c = np.asarray(c); r = np.asarray(r); u = np.asarray(u)
    return np.array([c - r * w / 2 + u * h / 2, c + r * w / 2 + u * h / 2,
                     c + r * w / 2 - u * h / 2, c - r * w / 2 - u * h / 2])


def poly_mesh(c, r, u, pts2d, col, bias=-0.03, flat=False):
    """Flat polygon in a plane (face features). pts2d in (right, up) metres."""
    c = np.asarray(c); r = np.asarray(r); u = np.asarray(u)
    v = np.array([c + r * x + u * y for x, y in pts2d])
    n = len(v)
    f = [(0, i, i + 1) for i in range(1, n - 1)]
    return Mesh(v, f, col, double=True, bias=bias, flat=flat)


# --------------------------------------------------------------------------- pose
class Pose:
    """World joint positions. Build with pose()."""
    pass


def pose(pelvis, fwd, lean=10, hands=None, feet=None, head_pitch=0.0, head_yaw=0.0,
         knee_pole=None, elbow_pole=None, seated=False, arm_spread=0.0):
    P = Pose()
    up0 = np.array([0, 1.0, 0])
    fwd = norm(np.array([fwd[0], 0, fwd[2]]))
    left = norm(np.cross(up0, fwd))
    lr = math.radians(lean)
    spine = up0 * math.cos(lr) + fwd * math.sin(lr)
    P.fwd, P.left, P.up, P.spine = fwd, left, up0, spine
    P.pelvis = np.asarray(pelvis, float)
    P.chest = P.pelvis + spine * 0.50
    P.neck = P.chest + spine * 0.07
    # head frame
    hf = rot_about(fwd, up0, head_yaw)
    hl = norm(np.cross(up0, hf))
    hp = math.radians(head_pitch)
    hu = up0 * math.cos(hp) - hf * math.sin(hp)
    hf2 = norm(np.cross(hl, hu))
    P.hf, P.hl, P.hu = hf2, hl, hu
    P.head_base = P.neck + spine * 0.05 + hu * 0.0
    P.head_c = P.head_base + hu * 0.13
    P.lsh = P.chest + left * 0.205 - spine * 0.03
    P.rsh = P.chest - left * 0.205 - spine * 0.03
    P.lhip = P.pelvis + left * 0.10 - up0 * 0.03
    P.rhip = P.pelvis - left * 0.10 - up0 * 0.03
    if hands is None:
        hands = (P.lsh - up0 * 0.55 + left * (0.05 + arm_spread), P.rsh - up0 * 0.55 - left * (0.05 + arm_spread))
    if feet is None:
        feet = (P.lhip - up0 * 0.86 + fwd * 0.02, P.rhip - up0 * 0.86 + fwd * 0.02)
    ep = elbow_pole
    kp = knee_pole if knee_pole is not None else fwd
    P.lel, P.lwr = ik(P.lsh, hands[0], 0.30, 0.27, (ep if ep is not None else (-fwd * 0.6 + left * 0.8 - up0 * 0.2)))
    P.rel, P.rwr = ik(P.rsh, hands[1], 0.30, 0.27, (ep * np.array([1, 1, 1]) if ep is not None else (-fwd * 0.6 - left * 0.8 - up0 * 0.2)))
    if ep is not None:  # mirror the side component for the right arm
        e = np.asarray(ep, float)
        er = e - 2 * left * np.dot(e, left)
        P.rel, P.rwr = ik(P.rsh, hands[1], 0.30, 0.27, er)
    P.lkn, P.lan = ik(P.lhip, feet[0], 0.45, 0.45, kp + left * 0.15)
    P.rkn, P.ran = ik(P.rhip, feet[1], 0.45, 0.45, kp - left * 0.15)
    P.hand_dir = (norm(P.lwr - P.lel), norm(P.rwr - P.rel))
    return P


def rot_about(v, axis, ang):
    v = np.asarray(v, float); k = norm(axis)
    return v * math.cos(ang) + np.cross(k, v) * math.sin(ang) + k * np.dot(k, v) * (1 - math.cos(ang))


# --------------------------------------------------------------------------- dummy
_FOLD_RNG = {}


def frng(key):
    if key not in _FOLD_RNG:
        _FOLD_RNG[key] = np.random.default_rng(abs(hash(key)) % (2 ** 32))
    return np.random.default_rng(abs(hash(key)) % (2 ** 32))


def face_features(P, expr):
    c = P.head_c + P.hf * 0.116
    r = P.hl           # viewer's right when looking at the face
    u = P.hu
    m = []
    ink = (0.08, 0.06, 0.05)
    eye_w = 0.022
    ey = 0.022
    br = 0.055
    if expr == "shock":
        for s in (-1, 1):
            m.append(poly_mesh(c, r, u, [(s * 0.042 - 0.02, ey - 0.018), (s * 0.042 + 0.02, ey - 0.018),
                                         (s * 0.042 + 0.02, ey + 0.018), (s * 0.042 - 0.02, ey + 0.018)], WHITE, -0.03))
            m.append(poly_mesh(c, r, u, [(s * 0.042 - 0.008, ey - 0.008), (s * 0.042 + 0.008, ey - 0.008),
                                         (s * 0.042 + 0.008, ey + 0.008), (s * 0.042 - 0.008, ey + 0.008)], ink, -0.04))
            m.append(poly_mesh(c, r, u, [(s * 0.042 - 0.03, br + 0.012), (s * 0.042 + 0.03, br + 0.012),
                                         (s * 0.042 + 0.026, br + 0.028), (s * 0.042 - 0.026, br + 0.028)], ink, -0.03))
        o = [(0.026 * math.cos(a), -0.05 + 0.032 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]]
        m.append(poly_mesh(c, r, u, o, (0.25, 0.05, 0.05), -0.03))
        return m
    # eyes
    eh = 0.012 if expr == "annoyed" else 0.018
    for s in (-1, 1):
        m.append(poly_mesh(c, r, u, [(s * 0.042 - eye_w / 2, ey - eh / 2), (s * 0.042 + eye_w / 2, ey - eh / 2),
                                     (s * 0.042 + eye_w / 2, ey + eh / 2), (s * 0.042 - eye_w / 2, ey + eh / 2)], ink, -0.03))
    # brows (heavy)
    for s in (-1, 1):
        x0, x1 = s * 0.015, s * 0.075
        if expr == "annoyed":
            y0, y1 = br - 0.012, br + 0.008
        elif expr == "hype":
            y0, y1 = br + 0.01, br + 0.012
        elif expr == "smirk":
            y0, y1 = (br + 0.012, br + 0.02) if s > 0 else (br - 0.004, br - 0.004)
        else:
            y0, y1 = br, br
        m.append(poly_mesh(c, r, u, [(x0, y0 - 0.008), (x1, y1 - 0.008), (x1, y1 + 0.01), (x0, y0 + 0.01)], ink, -0.03))
    # mouth
    if expr == "hype":
        m.append(poly_mesh(c, r, u, [(-0.045, -0.035), (0.045, -0.035), (0.03, -0.075), (-0.03, -0.075)], (0.25, 0.04, 0.04), -0.03))
        m.append(poly_mesh(c, r, u, [(-0.042, -0.036), (0.042, -0.036), (0.04, -0.045), (-0.04, -0.045)], WHITE, -0.04))
    elif expr == "smirk":
        m.append(poly_mesh(c, r, u, [(-0.035, -0.055), (0.02, -0.052), (0.045, -0.038), (0.04, -0.03), (0.018, -0.044), (-0.035, -0.047)], ink, -0.03))
    elif expr == "annoyed":
        m.append(poly_mesh(c, r, u, [(-0.035, -0.06), (0.035, -0.06), (0.035, -0.052), (-0.035, -0.052)], ink, -0.03))
        m.append(poly_mesh(c, r, u, [(-0.045, -0.066), (-0.033, -0.06), (-0.033, -0.053), (-0.045, -0.06)], ink, -0.03))
    else:
        m.append(poly_mesh(c, r, u, [(-0.03, -0.055), (0.03, -0.055), (0.03, -0.047), (-0.03, -0.047)], ink, -0.03))
    return m


_PRINT = None


def shirt_print():
    global _PRINT
    if _PRINT is None:
        t = np.zeros((64, 96, 4), np.uint8)
        cv2.fillConvexPoly(t, np.array([[6, 58], [40, 6], [56, 6], [22, 58]]), (215, 25, 25, 255))
        cv2.putText(t, "APX", (34, 52), cv2.FONT_HERSHEY_DUPLEX, 1.05, (240, 240, 240, 255), 3, cv2.LINE_AA)
        _PRINT = t
    return _PRINT


def build_human(P, expr="neutral", outfit="dummy", helmet=True, cap_mode=False, seed="d"):
    """Return (meshes, quads)."""
    M, Q = [], []
    skin = SKIN if outfit == "dummy" else (0.82, 0.82, 0.84)
    shirt = SHIRT if outfit == "dummy" else (0.12, 0.2, 0.45)
    pants = DENIM if outfit == "dummy" else (0.3, 0.22, 0.14)
    if outfit == "mechanic":  # shop mechanic: grey skin, orange work shirt, charcoal pants, red cap
        shirt, pants = (0.95, 0.45, 0.08), (0.2, 0.2, 0.23)
    sp, fw, lf, up = P.spine, P.fwd, P.left, P.up
    cap = FLESH_CAP if cap_mode else None
    shirt_cap = (0.02, 0.02, 0.02) if cap_mode else None
    # torso (skin inside the tee) - only needed when sliced open; otherwise it fights the tee in the sort
    if cap_mode:
      M.append(loft(P.pelvis - sp * 0.02, P.neck, [(0, 0.15, 0.095), (0.4, 0.145, 0.095), (0.78, 0.2, 0.11),
                                                (0.93, 0.18, 0.1), (1.0, 0.07, 0.065)],
                  skin, seg=10, p=2.8, front=fw, cap=cap))
    # baggy tee: lofted from the collar down to a jagged hem
    M.append(loft(P.neck + sp * 0.01, P.pelvis - sp * 0.1,
                  [(0, 0.1, 0.09), (0.08, 0.225, 0.125), (0.25, 0.24, 0.13), (0.6, 0.2, 0.12), (1.0, 0.21, 0.125)],
                  shirt, seg=12, p=2.4, front=fw, jitter=0.045, rng=frng(seed + "tee"), caps=False,
                  hem_zigzag=0.05, cap=shirt_cap))
    # chest print
    pc = P.chest - sp * 0.12 + fw * 0.142
    Q.append(Quad(quad_pts(pc, lf, sp, 0.16, 0.105), shirt_print(), bias=-0.03))
    # neck + head
    M.append(cylinder(P.neck - sp * 0.02, P.head_base + P.hu * 0.02, 0.055, skin, seg=8, cap=cap))
    M.append(loft(P.head_base, P.head_base + P.hu * 0.27,
                  [(0, 0.075, 0.085), (0.12, 0.098, 0.105), (0.55, 0.105, 0.112), (0.85, 0.1, 0.105), (1, 0.08, 0.085)],
                  skin, seg=10, p=3.6, front=P.hf, cap=cap))
    for s in (1, -1):
        M.append(box((0.035, 0.05, 0.02), skin, center=P.head_c + P.hl * s * 0.108, R=frame_R(P.hl, P.hu, P.hf), cap=cap))
    M += face_features(P, expr)
    if helmet:
        # half-shell: axis tilted back so the front edge sits above the brows and the back covers the skull
        hax = norm(P.hu - P.hf * 0.42)
        base = P.head_base + P.hu * 0.16 - P.hf * 0.005
        hel_col = (0.15, 0.15, 0.15) if cap_mode else None
        M.append(loft(base, base + hax * 0.2,
                      [(0, 0.132, 0.142), (0.3, 0.134, 0.144), (0.7, 0.112, 0.122), (1, 0.035, 0.04)],
                      WHITE, seg=14, p=2.3, front=P.hf, caps=True, cap=hel_col))
        M.append(loft(base - hax * 0.004, base + hax * 0.022, [(0, 0.137, 0.147), (1, 0.137, 0.147)],
                      RED, seg=14, p=2.3, front=P.hf, caps=False))
        hfw = norm(np.cross(P.hl, hax))
        # red centre ridge over the top
        for k in range(5):
            a = -1.0 + k * 0.5
            pos = base + hax * (0.075 + 0.105 * math.cos(a)) + hfw * (0.13 * math.sin(a))
            M.append(box((0.07, 0.022, 0.03), RED, center=pos, R=frame_R(P.hl, hax * math.cos(a) + hfw * math.sin(a))))
        # side vents + ear cut-out shadow
        for s in (1, -1):
            for k in range(2):
                pos = base + hax * (0.08 + 0.03 * k) + P.hl * s * 0.13 + hfw * (0.03 - 0.055 * k)
                M.append(box((0.045, 0.016, 0.012), (0.42, 0.42, 0.45), center=pos, R=frame_R(P.hl, hax, hfw), bias=-0.01))
        # thick peak sticking out front, angled slightly down
        pk = base + hax * 0.035 + hfw * 0.15
        pr = frame_R(P.hl, rot_about(hax, P.hl, -0.35))
        M.append(box((0.075, 0.016, 0.2), WHITE, center=pk, R=pr, emissive=0.35))
    elif cap_mode is False and outfit != "dummy":
        # courier cap
        capc = (0.42, 0.28, 0.12) if outfit == "courier" else (0.75, 0.1, 0.1)
        M.append(loft(P.head_base + P.hu * 0.2, P.head_base + P.hu * 0.3, [(0, 0.115, 0.12), (1, 0.06, 0.065)],
                      capc, seg=12, p=2.4, front=P.hf))
        M.append(box((0.1, 0.015, 0.17), capc, center=P.head_base + P.hu * 0.205 + P.hf * 0.14,
                     R=frame_R(P.hl, P.hu, P.hf)))
    # arms
    for sh, el, wr, hd, side in ((P.lsh, P.lel, P.lwr, P.hand_dir[0], 1), (P.rsh, P.rel, P.rwr, P.hand_dir[1], -1)):
        a0 = sh if cap_mode else sh + (el - sh) * 0.5
        M.append(loft(a0, el, [(0, 0.064, 0.066), (1, 0.046, 0.046)] if not cap_mode else
                      [(0, 0.07, 0.07), (0.2, 0.072, 0.07), (0.55, 0.06, 0.066), (1, 0.046, 0.046)],
                      skin, seg=8, p=2.3, front=fw, cap=cap))
        M.append(sphere(el, 0.046, skin, seg=8, rings=5, cap=cap))
        M.append(loft(el, wr, [(0, 0.046, 0.046), (0.3, 0.053, 0.048), (1, 0.034, 0.028)], skin, seg=8, p=2.3,
                      front=fw, cap=cap))
        M.append(loft(wr, wr + hd * 0.1, [(0, 0.04, 0.022), (0.6, 0.045, 0.025), (1, 0.035, 0.02)], skin, seg=6,
                      p=3.4, front=lf * side, cap=cap))
        # wide sleeve
        sl_end = sh + (el - sh) * 0.62
        M.append(loft(sh - sp * 0.02 + lf * side * (-0.01), sl_end,
                      [(0, 0.1, 0.1), (0.5, 0.098, 0.1), (1, 0.095, 0.096)], shirt, seg=10, p=2.2, front=fw,
                      jitter=0.1, rng=frng(seed + "sl" + str(side)), caps=False, hem_zigzag=0.06, cap=shirt_cap))
    # legs
    M.append(loft(P.pelvis + sp * 0.06, P.pelvis - up * 0.1, [(0, 0.19, 0.125), (1, 0.2, 0.13)], pants, seg=12,
                  p=2.4, front=fw, jitter=0.06, rng=frng(seed + "jp"), cap=(0.12, 0.2, 0.35) if cap_mode else None))
    for hip, kn, an, side in ((P.lhip, P.lkn, P.lan, 1), (P.rhip, P.rkn, P.ran, -1)):
        if cap_mode:
            M.append(loft(hip, kn, [(0, 0.085, 0.09), (0.5, 0.075, 0.08), (1, 0.055, 0.055)], skin, seg=8, p=2.3,
                          front=fw, cap=cap))
        M.append(sphere(kn, 0.058, skin, seg=8, rings=5, cap=cap))
        M.append(loft(kn, an, [(0, 0.055, 0.055), (0.3, 0.063, 0.068), (1, 0.036, 0.036)], skin, seg=8, p=2.3,
                      front=-fw, cap=cap))
        jend = hip + (kn - hip) * 1.12
        M.append(loft(hip + up * 0.03, jend, [(0, 0.1, 0.1), (0.5, 0.1, 0.098), (1, 0.102, 0.1)], pants,
                      seg=12, p=2.2, front=fw, jitter=0.1, rng=frng(seed + "jo" + str(side)), caps=False,
                      hem_zigzag=0.05, cap=(0.12, 0.2, 0.35) if cap_mode else None))
        # shoe
        fd = norm(fw - up * 0.1)
        sc = an + fd * 0.07 - up * 0.04
        M.append(box((0.27, 0.085, 0.11), WHITE, center=sc, R=frame_R(lf, up, fd)))
        M.append(box((0.28, 0.025, 0.115), (0.55, 0.55, 0.55), center=sc - up * 0.05, R=frame_R(lf, up, fd)))
    return M, Q


def frame_R(left, up, fwd=None):
    """Rotation whose columns are (fwd, up, left) -> local x=fwd? Use: local x=right(-left), y=up, z=fwd."""
    up = norm(up); left = norm(left - up * np.dot(left, up))
    if fwd is None:
        fwd = norm(np.cross(left, up))
    fwd = norm(fwd)
    right = norm(np.cross(up, fwd))
    up2 = np.cross(fwd, right)
    return np.stack([fwd, up2, right], 1)


# --------------------------------------------------------------------------- bike
FRAME_COL = (0.13, 0.33, 0.85)


def build_bike(origin, yaw=0.0, pitch=0.0, spin=0.0, crank=0.0, light_on=False, light=True, frame_col=FRAME_COL,
               dropper=True, soft=0.0):
    """Bike local: x forward, y up, z left. origin = ground under rear axle.
    Returns meshes, info(dict of world points)."""
    R = rot_y(yaw) @ rot_z(pitch)
    o = np.asarray(origin, float)

    def W(p):
        return R @ np.asarray(p, float) + o

    M = []
    WR = 0.37
    ra, fa = np.array([0, WR - soft, 0]), np.array([1.22, WR, 0])  # soft: rear tyre losing air, rim sinks
    bb = np.array([0.44, 0.34, 0])
    st_top = np.array([0.24, 0.86, 0])
    ht_top, ht_bot = np.array([1.0, 0.98, 0]), np.array([1.06, 0.80, 0])
    tube = lambda a, b, r, c=frame_col: cylinder(W(a), W(b), r, c, seg=8)
    M += [tube(ht_bot, bb, 0.032), tube(ht_top, st_top + [0.05, -0.04, 0], 0.026), tube(bb, st_top, 0.028),
          tube(ht_top, ht_bot, 0.035)]
    for z in (0.055, -0.055):
        M += [tube(bb + [0, 0, z * 0.6], ra + [0, 0, z], 0.018), tube(st_top + [-0.02, -0.08, z * 0.3], ra + [0, 0, z], 0.016)]
        M.append(tube(ht_bot + [0, 0, z * 0.9], fa + [0, 0, z], 0.02, (0.15, 0.15, 0.17)))
    # fork crown + stanchions
    M.append(box((0.06, 0.04, 0.16), (0.15, 0.15, 0.17), center=W(ht_bot + [0, -0.02, 0]), R=R))
    # shock
    M.append(tube(st_top + [0.02, -0.25, 0], bb + [0.12, 0.12, 0], 0.025, (0.85, 0.45, 0.1)))
    # seatpost + saddle
    sp_top = st_top + ([-0.03, 0.04, 0] if dropper else [-0.06, 0.18, 0])
    M.append(tube(st_top, sp_top, 0.016, (0.1, 0.1, 0.1)))
    M.append(box((0.26, 0.05, 0.12), (0.08, 0.08, 0.09), center=W(sp_top + [0, 0.03, 0]), R=R))
    # stem + bars
    bar_c = np.array([1.03, 1.06, 0])
    M.append(tube(ht_top, bar_c, 0.02, (0.1, 0.1, 0.1)))
    M.append(cylinder(W(bar_c + [0, 0, 0.39]), W(bar_c + [0, 0, -0.39]), 0.0175, (0.12, 0.12, 0.13), seg=8))
    for z in (0.33, -0.33):
        M.append(cylinder(W(bar_c + [0, 0, z + 0.06 * np.sign(z)]), W(bar_c + [0, 0, z - 0.06 * np.sign(z)]), 0.022,
                          (0.05, 0.05, 0.05), seg=8))
    # wheels (spin decreasing = rolling forward toward +x when seen from +z)
    for ax in (ra, fa):
        c = W(ax)
        tire = torus((0, 0, 0), WR - 0.032, 0.032, (0.07, 0.07, 0.07), seg=30, tseg=6)
        rim = torus((0, 0, 0), WR - 0.07, 0.012, (0.2, 0.2, 0.22), seg=24, tseg=4)
        for m in (tire, rim):
            m.v = (rot_z(spin) @ m.v.T).T
            if soft and ax is ra and m is tire:  # flatten the contact patch onto the ground
                m.v[:, 1] = np.maximum(m.v[:, 1], -(WR - soft) + 0.004)
            m.v = (R @ m.v.T).T + c
            M.append(m)
        for k in range(6):
            a = spin + k * np.pi / 3
            d = np.array([math.cos(a), math.sin(a), 0])
            p1 = R @ (d * 0.03) + c; p2 = R @ (d * (WR - 0.075)) + c
            M.append(cylinder(p1 + R @ [0, 0, 0.02 * (1 if k % 2 else -1)], p2, 0.004, (0.6, 0.6, 0.62), seg=4))
        M.append(cylinder(c + R @ [0, 0, 0.05], c - R @ [0, 0, 0.05], 0.025, (0.25, 0.25, 0.27), seg=8))
        # rotor
        M.append(cylinder(c + R @ [0, 0, 0.055], c + R @ [0, 0, 0.06], 0.09, (0.55, 0.55, 0.58), seg=12))
        # valve marker (shows the roll direction)
        a = spin + 0.3
        M.append(box((0.035, 0.035, 0.07), (0.85, 0.85, 0.85), center=c + R @ (np.array([math.cos(a), math.sin(a), 0]) * (WR - 0.005))))
    # cranks + pedals (level)
    pedals = []
    for s, z in ((0, 0.09), (np.pi, -0.09)):
        a = crank + s
        d = np.array([math.cos(a), math.sin(a), 0])
        pe = bb + d * 0.17 + [0, 0, z]
        M.append(tube(bb + [0, 0, z * 0.8], pe, 0.014, (0.12, 0.12, 0.13)))
        M.append(box((0.1, 0.02, 0.1), (0.15, 0.15, 0.16), center=W(pe + [0, 0, 0.05 * np.sign(z)]), R=R))
        pedals.append(W(pe + [0, 0.03, 0.05 * np.sign(z)]))
    M.append(cylinder(W(bb + [0, 0, 0.03]), W(bb + [0, 0, 0.04]), 0.08, (0.2, 0.2, 0.22), seg=12))
    # bike local +z is the rider's RIGHT (rider left = cross(up, fwd) = -z)
    pl, pr_ = (pedals[0], pedals[1]) if (R.T @ (pedals[0] - o))[2] < 0 else (pedals[1], pedals[0])
    info = {"R": R, "o": o, "bar": W(bar_c), "rear_axle": W(ra), "WR": WR, "grip_l": W(bar_c + [0, 0, -0.3]), "grip_r": W(bar_c + [0, 0, 0.3]),
            "pedal_l": pl, "pedal_r": pr_,
            "saddle": W(sp_top + [0, 0.05, 0]), "bb": W(bb), "fwd": R @ np.array([1.0, 0, 0]),
            "left": R @ np.array([0, 0, -1.0]), "up": R @ np.array([0, 1.0, 0])}
    if light:
        lm, lq, lens, ldir = build_headlight(W(bar_c + [0.02, 0.045, 0.07]), R, light_on)
        M += lm
        info["light_pos"], info["light_dir"], info["light_q"] = lens, ldir, lq
    return M, info


_LENS = {}


def lens_tex(on):
    if on not in _LENS:
        t = np.zeros((48, 48, 4), np.uint8)
        t[..., 3] = 255
        t[..., :3] = (22, 22, 24)
        cv2.rectangle(t, (4, 4), (43, 43), (60, 60, 64, 255), 3)
        if on:
            cv2.circle(t, (24, 24), 16, (255, 252, 235, 255), -1, cv2.LINE_AA)
            cv2.circle(t, (24, 24), 9, (255, 255, 255, 255), -1, cv2.LINE_AA)
        else:
            cv2.circle(t, (24, 24), 16, (120, 122, 128, 255), -1, cv2.LINE_AA)
            cv2.circle(t, (20, 20), 5, (190, 192, 198, 255), -1, cv2.LINE_AA)
        _LENS[on] = t
    return _LENS[on]


def build_headlight(center, R, on=False, scale=1.0):
    """Fenix BC15R: matte black aluminium body ~100x36x36 mm, square lens face, rubber strap mount."""
    R = np.asarray(R)
    c = np.asarray(center, float)
    s = scale
    M = []
    M.append(box((0.1 * s, 0.036 * s, 0.038 * s), (0.06, 0.06, 0.065), center=c, R=R))
    # ribbed top
    for k in range(4):
        M.append(box((0.045 * s, 0.004 * s, 0.003 * s), (0.11, 0.11, 0.12),
                     center=c + R @ (np.array([-0.025, 0.019, -0.012 + k * 0.008]) * s), R=R))
    # button
    M.append(box((0.018 * s, 0.006 * s, 0.018 * s), (0.18, 0.18, 0.2), center=c + R @ (np.array([0.012, 0.02, 0]) * s), R=R))
    # mount + strap
    M.append(box((0.04 * s, 0.03 * s, 0.03 * s), (0.08, 0.08, 0.08), center=c + R @ (np.array([0.0, -0.03, 0]) * s), R=R))
    lens_c = c + R @ (np.array([0.0505, 0, 0]) * s)
    fwd = R @ np.array([1.0, 0, 0]); up = R @ np.array([0, 1.0, 0]); left = R @ np.array([0, 0, 1.0])
    q = Quad(quad_pts(lens_c, -left, up, 0.034 * s, 0.032 * s), lens_tex(on), bias=-0.02)
    if on:
        M.append(box((0.002 * s, 0.026 * s, 0.026 * s), (1, 1, 0.96), center=lens_c + fwd * 0.001, R=R, emissive=2.0))
    ldir = norm(fwd - up * 0.12)
    return M, q, lens_c + fwd * 0.005, ldir


def rider_on_bike(info, t, expr="neutral", bob=0.02, seed="d", lean=42, head_pitch=12, cap_mode=False):
    R = info["R"]
    fwd, up, left = info["fwd"], info["up"], info["left"]
    pel = info["bb"] + fwd * (-0.1) + up * (0.7 + bob * math.sin(t * 13))
    P = pose(pel, fwd, lean=lean, hands=(info["grip_l"] - up * 0.01, info["grip_r"] - up * 0.01),
             feet=(info["pedal_l"], info["pedal_r"]), head_pitch=head_pitch,
             knee_pole=fwd * 1.0 + up * 0.3, elbow_pole=-fwd * 0.2 + left * 1.0 - up * 0.3)
    return build_human(P, expr, seed=seed, cap_mode=cap_mode)
