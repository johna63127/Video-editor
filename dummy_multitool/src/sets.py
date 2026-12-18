"""Five distinct low-poly locations. Each builder returns (static_mesh, light, sky_stops, extras)."""
import math
import numpy as np
from eng3d import Mesh, cat, box, cyl, sphere, quad, cone, rock, Light, rz, ry, rx, nrm, loft
import actors as A


def _vary(col, rng, amt=0.07):
    f = 1 + (rng.rand() * 2 - 1) * amt
    return tuple(np.clip(np.asarray(col) * f, 0, 255))


def tree_juniper(p, s, rng):
    p = np.asarray(p, float)
    parts = [cyl(p, p + (0, 0.5 * s, 0), 0.06 * s, (40, 60, 90), n=6)]
    for k in range(3):
        y = 0.35 * s + k * 0.38 * s
        parts.append(cone(p + (0, y, 0), p + (0, y + 0.75 * s, 0), (0.55 - k * 0.12) * s, _vary((58, 104, 78), rng), n=7))
    return cat(parts)


def tree_pine(p, s, rng, col=(50, 92, 40)):
    p = np.asarray(p, float)
    parts = [cyl(p, p + (0, 0.9 * s, 0), 0.08 * s, (40, 60, 90), n=6)]
    for k in range(4):
        y = 0.6 * s + k * 0.7 * s
        parts.append(cone(p + (0, y, 0), p + (0, y + 1.3 * s, 0), (1.0 - k * 0.2) * s, _vary(col, rng), n=8))
    return cat(parts)


def tree_birch(p, s, rng):
    p = np.asarray(p, float)
    parts = [cyl(p, p + (0, 2.6 * s, 0), 0.07 * s, (225, 228, 230), n=6)]
    for k in range(3):
        parts.append(box(p + (0, 0.5 * s + k * 0.7 * s, 0), (0.15 * s, 0.05 * s, 0.15 * s), (40, 40, 40)).set(bias=0.01))
    parts.append(sphere(p + (0, 2.9 * s, 0), 0.9 * s, _vary((60, 170, 120), rng), nu=8, nv=5, scale=(1, 1.3, 1)))
    return cat(parts)


# ---------------------------------------------------------------- 1. desert red-rock trail (golden hour)

SLOPE_D = 0.17


def desert_h(x, z):
    return -SLOPE_D * x + 0.025 * z * z + 0.12 * math.sin(x * 0.35) * (abs(z) > 1.2)


def build_desert(seed=3):
    rng = np.random.RandomState(seed)
    parts = []
    dx, dz = 1.0, 0.9
    xs = np.arange(-8, 70, dx)
    zs = np.arange(-14, 14, dz)
    V, C = [], []
    for x in xs:
        for z in zs:
            p = [(x, z), (x + dx, z), (x + dx, z + dz), (x, z + dz)]
            P = [np.array([a, desert_h(a, b), b]) for a, b in p]
            zc = z + dz / 2
            if abs(zc) < 0.8:
                col = _vary((112, 168, 214), rng, 0.05)
            elif abs(zc) < 1.5:
                col = _vary((80, 132, 200), rng, 0.06)
            else:
                col = _vary((58, 96, 178), rng, 0.09)
            V += [[P[0], P[1], P[2]], [P[0], P[2], P[3]]]
            C += [col, col]
    parts.append(Mesh(np.array(V), np.array(C), cull=False))
    # rocks & junipers off-trail
    for k in range(90):
        x = rng.uniform(-6, 68)
        z = rng.choice([-1, 1]) * rng.uniform(1.8, 13)
        y = desert_h(x, z)
        if rng.rand() < 0.55:
            s = rng.uniform(0.3, 1.1)
            parts.append(rock((x, y, z), (s * 1.3, s, s * 1.1), _vary((52, 82, 168), rng), seed=k))
        else:
            parts.append(tree_juniper((x, y - 0.05, z), rng.uniform(0.8, 1.5), rng))
    # trail-side small rocks
    for k in range(40):
        x = rng.uniform(-6, 68)
        z = rng.choice([-1, 1]) * rng.uniform(0.9, 1.6)
        parts.append(rock((x, desert_h(x, z), z), (0.18, 0.12, 0.16), _vary((70, 105, 185), rng), seed=200 + k))
    # distant mesas
    for k in range(9):
        x = rng.uniform(40, 120)
        z = rng.uniform(-70, 70)
        if abs(z) < 12:
            z = 25 * np.sign(z + 0.01)
        w = rng.uniform(10, 30)
        h = rng.uniform(8, 20)
        y0 = desert_h(x, 0) - 6
        parts.append(box((x, y0 + h / 2, z), (w, h, w * 0.7), _vary((60, 90, 175), rng)))
        parts.append(box((x, y0 + h + 0.6, z), (w * 1.05, 1.2, w * 0.74), _vary((70, 110, 190), rng)))
    light = Light(key_dir=(-0.3, 0.45, -0.5), key_col=(0.55, 0.85, 1.25), sky=(1.0, 0.85, 0.85), ground=(0.45, 0.55, 0.75),
                  ka=0.65, kd=0.65, fog=(140, 170, 235), fog_start=25, fog_end=110, fog_max=0.8)
    sky = [(0.0, (110, 60, 70)), (0.25, (120, 110, 190)), (0.42, (110, 170, 250)), (0.6, (150, 200, 255)), (1.0, (150, 200, 255))]
    return cat(parts), light, sky


# ---------------------------------------------------------------- 2. trailhead parking lot (blue-hour dusk)

def car_mesh(p, col=(140, 96, 34)):
    p = np.asarray(p, float)
    parts = [box(p + (0, 0.55, 0), (4.0, 0.7, 1.75), col),
             box(p + (-0.3, 1.15, 0), (2.4, 0.55, 1.6), col),
             box(p + (0.92, 1.15, 0), (0.08, 0.46, 1.5), (90, 60, 40), R=rz(-0.6)).set(bias=0.01),
             box(p + (-0.3, 1.17, 0.81), (2.1, 0.38, 0.02), (90, 60, 40)).set(bias=0.01),
             box(p + (-0.3, 1.17, -0.81), (2.1, 0.38, 0.02), (90, 60, 40)).set(bias=0.01),
             box(p + (2.0, 0.6, 0.6), (0.04, 0.12, 0.3), (200, 240, 255), R=None).set(unlit=True),
             box(p + (2.0, 0.6, -0.6), (0.04, 0.12, 0.3), (200, 240, 255)).set(unlit=True),
             box(p + (-2.0, 0.65, 0.6), (0.04, 0.12, 0.3), (40, 40, 230)).set(unlit=True),
             box(p + (-2.0, 0.65, -0.6), (0.04, 0.12, 0.3), (40, 40, 230)).set(unlit=True),
             box(p + (-0.3, 1.47, 0), (2.0, 0.08, 1.2), (40, 40, 40))]
    for x in (-1.3, 1.3):
        for z in (-0.82, 0.82):
            parts.append(cyl(p + (x, 0.34, z - 0.12), p + (x, 0.34, z + 0.12), 0.34, (30, 30, 34), n=14))
            parts.append(cyl(p + (x, 0.34, z + 0.121 * np.sign(z)), p + (x, 0.34, z + 0.13 * np.sign(z)), 0.2, (150, 150, 155), n=10))
    return cat(parts)


def build_trailhead(seed=5):
    rng = np.random.RandomState(seed)
    parts = []
    parts.append(quad((-20, 0, -14), (20, 0, -14), (20, 0, 6), (-20, 0, 6), (70, 66, 64), nx=26, ny=14,
                      colfn=lambda i, j, c: _vary((72, 68, 66), rng, 0.05)))
    # gravel strip + forest floor behind
    parts.append(quad((-20, 0.01, -20), (20, 0.01, -20), (20, 0.01, -14), (-20, 0.01, -14), (60, 90, 80), nx=20, ny=4,
                      colfn=lambda i, j, c: _vary((58, 86, 74), rng, 0.08)))
    # parking lines
    for x in np.arange(-12, 14, 3.0):
        parts.append(quad((x, 0.012, -9), (x + 0.12, 0.012, -9), (x + 0.12, 0.012, -4.5), (x, 0.012, -4.5), (225, 225, 225), nx=1, ny=3).set(bias=0.05))
    parts.append(box((0, 0.08, 1.6), (40, 0.16, 0.25), (150, 150, 150)))
    # car parked to the right
    parts.append(car_mesh((5.0, 0, -6.6)))
    # trailhead sign
    parts.append(cyl((-1.5, 0, -3.5), (-1.5, 2.0, -3.5), 0.07, (40, 70, 110), n=6))
    parts.append(cyl((0.5, 0, -3.5), (0.5, 2.0, -3.5), 0.07, (40, 70, 110), n=6))
    parts.append(box((-0.5, 1.65, -3.5), (2.5, 0.75, 0.08), (40, 90, 50)))
    parts.append(box((-0.5, 1.65, -3.45), (2.35, 0.62, 0.04), (60, 120, 70)).set(bias=0.01))
    # street lamp
    parts.append(cyl((-6, 0, -4.2), (-6, 4.5, -4.2), 0.08, (60, 60, 64), n=6))
    parts.append(box((-5.6, 4.5, -4.2), (0.9, 0.12, 0.3), (60, 60, 64)))
    parts.append(box((-5.3, 4.4, -4.2), (0.4, 0.06, 0.25), (190, 245, 255)).set(unlit=True))
    # pines behind
    for k in range(45):
        x = rng.uniform(-22, 22)
        z = rng.uniform(-30, -12)
        parts.append(tree_pine((x, 0, z), rng.uniform(1.3, 2.4), rng, col=(70, 80, 40)))
    # mountains silhouette
    for k in range(6):
        x = rng.uniform(-60, 60)
        parts.append(cone((x, -1, -80), (x + rng.uniform(-5, 5), rng.uniform(18, 30), -80), rng.uniform(20, 32), (110, 80, 70), n=6))
    light = Light(key_dir=(-0.6, 0.35, 0.5), key_col=(0.75, 0.8, 1.05), sky=(1.15, 0.8, 0.75), ground=(0.6, 0.55, 0.6),
                  ka=0.72, kd=0.45, fog=(150, 110, 150), fog_start=15, fog_end=90, fog_max=0.75)
    sky = [(0.0, (90, 40, 45)), (0.35, (140, 80, 110)), (0.55, (150, 130, 225)), (1.0, (150, 130, 225))]
    return cat(parts), light, sky


# ---------------------------------------------------------------- 3. living room (night)

def build_living(seed=7):
    rng = np.random.RandomState(seed)
    parts = []
    # floor planks
    parts.append(quad((-4, 0, -2.5), (4, 0, -2.5), (4, 0, 4), (-4, 0, 4), (70, 110, 160), nx=16, ny=12,
                      colfn=lambda i, j, c: _vary((66, 108, 158), rng, 0.08)))
    # back wall (with window hole built from 4 panels)
    wc = (150, 178, 196)
    z0 = -2.5
    parts.append(quad((-4, 0, z0), (4, 0, z0), (4, 1.0, z0), (-4, 1.0, z0), wc, nx=8, ny=2))
    parts.append(quad((-4, 2.2, z0), (4, 2.2, z0), (4, 3.2, z0), (-4, 3.2, z0), wc, nx=8, ny=2))
    parts.append(quad((-4, 1.0, z0), (0.6, 1.0, z0), (0.6, 2.2, z0), (-4, 2.2, z0), wc, nx=5, ny=2))
    parts.append(quad((2.4, 1.0, z0), (4, 1.0, z0), (4, 2.2, z0), (2.4, 2.2, z0), wc, nx=2, ny=2))
    # night through window
    parts.append(quad((0.6, 1.0, z0 - 0.3), (2.4, 1.0, z0 - 0.3), (2.4, 2.2, z0 - 0.3), (0.6, 2.2, z0 - 0.3), (90, 45, 30), nx=2, ny=2).set(unlit=True))
    parts.append(sphere((2.0, 1.95, z0 - 0.25), 0.09, (210, 240, 250), nu=8, nv=5).set(unlit=True))
    for x0, x1, y0, y1 in ((0.55, 2.45, 0.95, 1.0), (0.55, 2.45, 2.2, 2.25), (0.55, 0.6, 1.0, 2.2), (2.4, 2.45, 1.0, 2.2), (1.47, 1.53, 1.0, 2.2)):
        parts.append(box(((x0 + x1) / 2, (y0 + y1) / 2, z0 + 0.02), (x1 - x0, y1 - y0, 0.06), (240, 240, 240)))
    # skirting
    parts.append(box((0, 0.06, z0 + 0.02), (8, 0.12, 0.04), (230, 230, 230)))
    # poster: a bike-park print
    parts.append(box((-2.3, 1.7, z0 + 0.03), (1.2, 0.8, 0.03), (30, 30, 30)))
    parts.append(box((-2.3, 1.7, z0 + 0.05), (1.1, 0.7, 0.02), (40, 110, 250)).set(bias=0.01))
    parts.append(box((-2.3, 1.55, z0 + 0.065), (1.1, 0.25, 0.02), (60, 120, 70)).set(bias=0.02))
    # couch (red), seat height ~0.45
    red = (60, 55, 175)
    parts.append(box((0, 0.22, -1.6), (2.6, 0.44, 0.95), red))
    parts.append(box((0, 0.75, -2.0), (2.6, 0.75, 0.25), red))
    parts.append(box((-1.4, 0.38, -1.6), (0.25, 0.75, 0.95), red))
    parts.append(box((1.4, 0.38, -1.6), (0.25, 0.75, 0.95), red))
    for x in (-0.65, 0.65):
        parts.append(box((x, 0.49, -1.55), (1.25, 0.12, 0.85), (70, 65, 190)))
    # lamp
    parts.append(cyl((2.2, 0, -1.9), (2.2, 1.4, -1.9), 0.03, (60, 60, 60), n=6))
    parts.append(cyl((2.2, 1.35, -1.9), (2.2, 1.7, -1.9), 0.25, (150, 220, 250), r2=0.16, n=10).set(unlit=True))
    # plant
    parts.append(cyl((-2.0, 0, -1.8), (-2.0, 0.45, -1.8), 0.2, (60, 90, 160), r2=0.25, n=8))
    for k in range(6):
        a = k * 1.05
        parts.append(cone((-2.0, 0.45, -1.8), (-2.0 + 0.4 * math.cos(a), 1.2, -1.8 + 0.4 * math.sin(a)), 0.09, (60, 140, 60), n=5))
    # rug
    parts.append(quad((-1.6, 0.01, -0.9), (1.6, 0.01, -0.9), (1.6, 0.01, 1.2), (-1.6, 0.01, 1.2), (110, 120, 140), nx=4, ny=3).set(bias=0.05))
    light = Light(key_dir=(0.6, 0.7, 0.6), key_col=(0.7, 0.88, 1.05), sky=(0.95, 0.92, 0.9), ground=(0.6, 0.6, 0.65), ka=0.7, kd=0.5)
    sky = [(0, (40, 30, 30)), (1, (40, 30, 30))]
    return cat(parts), light, sky


# ---------------------------------------------------------------- 4. garage workbench (daylight)

def build_garage(seed=9):
    rng = np.random.RandomState(seed)
    parts = []
    parts.append(quad((-5, 0, -3), (5, 0, -3), (5, 0, 4), (-5, 0, 4), (150, 150, 148), nx=14, ny=10,
                      colfn=lambda i, j, c: _vary((150, 150, 148), rng, 0.04)))
    z0 = -1.6
    parts.append(quad((-5, 0, z0), (5, 0, z0), (5, 3.0, z0), (-5, 3.0, z0), (200, 205, 210), nx=10, ny=4))
    # pegboard
    parts.append(box((-1.8, 1.7, z0 + 0.03), (2.6, 1.2, 0.03), (90, 140, 180)))
    for k in range(9):
        x = -2.9 + k * 0.28
        L = rng.uniform(0.25, 0.5)
        parts.append(box((x, 1.85 - L / 2, z0 + 0.06), (0.05, L, 0.03), _vary((60, 60, 65), rng)).set(bias=0.01))
    parts.append(box((-1.0, 1.55, z0 + 0.06), (0.5, 0.06, 0.03), (40, 40, 210)).set(bias=0.01))
    # workbench
    parts.append(box((-1.8, 0.9, z0 + 0.4), (2.6, 0.08, 0.7), (70, 120, 170)))
    for x in (-3.0, -0.6):
        for z in (z0 + 0.1, z0 + 0.7):
            parts.append(box((x, 0.45, z), (0.07, 0.9, 0.07), (50, 80, 120)))
    parts.append(box((-2.4, 1.0, z0 + 0.3), (0.45, 0.14, 0.25), (40, 40, 200)))  # toolbox
    parts.append(box((-2.4, 1.09, z0 + 0.3), (0.42, 0.04, 0.22), (40, 40, 40)))
    # garage door on the right wall area (panels)
    for k in range(4):
        parts.append(box((3.2, 0.35 + k * 0.62, z0 + 0.02), (2.6, 0.55, 0.04), (225, 225, 228)))
    # window strip
    parts.append(box((3.2, 2.6, z0 + 0.05), (2.4, 0.25, 0.02), (240, 220, 170)).set(unlit=True))
    # repair stand (post + clamp arm)
    parts.append(cyl((0.3, 0, -0.6), (0.3, 1.25, -0.6), 0.03, (60, 60, 64), n=8))
    for a in (0, 2.1, 4.2):
        parts.append(cyl((0.3, 0.02, -0.6), (0.3 + 0.5 * math.cos(a), 0.02, -0.6 + 0.5 * math.sin(a)), 0.02, (60, 60, 64), n=6))
    light = Light(key_dir=(0.3, 0.9, 0.5), key_col=(1.0, 0.98, 0.95), sky=(1.0, 0.98, 0.95), ground=(0.65, 0.65, 0.65), ka=0.72, kd=0.45)
    sky = [(0, (200, 205, 210)), (1, (200, 205, 210))]
    return cat(parts), light, sky


# ---------------------------------------------------------------- 5. alpine bike park (sunny noon)

SLOPE_P = 0.10
KICK_X = 3.0


def park_h(x, z):
    return -SLOPE_P * x + 0.03 * max(0, -z - 2) ** 1.5 * 0.6 + 0.02 * max(0, z - 2) ** 1.2


def build_park(seed=11):
    rng = np.random.RandomState(seed)
    parts = []
    dx, dz = 1.0, 1.0
    V, C = [], []
    for x in np.arange(-12, 30, dx):
        for z in np.arange(-26, 8, dz):
            p = [(x, z), (x + dx, z), (x + dx, z + dz), (x, z + dz)]
            P = [np.array([a, park_h(a, b), b]) for a, b in p]
            zc = z + dz / 2
            col = _vary((60, 105, 150), rng, 0.06) if abs(zc) < 0.9 else _vary((70, 168, 96), rng, 0.08)
            V += [[P[0], P[1], P[2]], [P[0], P[2], P[3]]]
            C += [col, col]
    parts.append(Mesh(np.array(V), np.array(C), cull=False))
    # kicker (wooden wedge) at KICK_X
    y0 = park_h(KICK_X, 0)
    k0 = np.array([KICK_X - 1.4, park_h(KICK_X - 1.4, 0), 0])
    lip = np.array([KICK_X, y0 + 0.55, 0])
    for z in (-0.6, 0.6):
        pass
    ramp = quad(k0 + (0, 0.01, -0.6), lip + (0, 0, -0.6), lip + (0, 0, 0.6), k0 + (0, 0.01, 0.6), (60, 140, 200), nx=4, ny=2)
    parts.append(ramp)
    parts.append(quad(lip + (0, 0, -0.6), lip + (0, 0, 0.6), (KICK_X, y0, 0.6), (KICK_X, y0, -0.6), (40, 90, 140), nx=1, ny=2))
    for z in (-0.6, 0.6):
        tri = Mesh(np.array([[k0 + (0, 0, z), lip + (0, 0, z), np.array([KICK_X, y0, z])]]), (45, 105, 160), cull=False)
        parts.append(tri)
    for k in range(6):
        t = k / 5
        p = k0 + (lip - k0) * t
        parts.append(box(p + (0, 0.012, 0), (0.05, 0.01, 1.2), (40, 100, 150), R=rz(math.atan2(0.55, 1.4))).set(bias=0.02))
    # landing berm on the far side + wooden skinny in background
    for k in range(10):
        x = 9 + k * 1.2
        parts.append(box((x, park_h(x, -3.5) + 0.7, -3.5), (1.2, 0.08, 0.3), (70, 140, 190)))
        parts.append(cyl((x, park_h(x, -3.5), -3.5), (x, park_h(x, -3.5) + 0.7, -3.5), 0.05, (50, 100, 140), n=5))
    # berm wall
    for k in range(12):
        x = -10 + k * 1.0
        parts.append(quad((x, park_h(x, -1.2), -1.2), (x + 1, park_h(x + 1, -1.2), -1.2),
                          (x + 1, park_h(x + 1, -1.2) + 0.7, -1.9), (x, park_h(x, -1.2) + 0.7, -1.9), (55, 100, 145), nx=1, ny=1))
    # lift line towers & cable
    tw = []
    for k in range(4):
        x = -15 + k * 14
        z = -14
        b = np.array([x, park_h(x, z), z])
        parts.append(cyl(b, b + (0, 9, 0), 0.25, (110, 110, 115), n=8))
        parts.append(box(b + (0, 9, 0), (0.3, 0.3, 3.0), (90, 90, 95)))
        tw.append(b + (0, 9, 0))
    for i in range(len(tw) - 1):
        for s in (-1.4, 1.4):
            parts.append(cyl(tw[i] + (0, -0.1, s), tw[i + 1] + (0, -0.1, s), 0.025, (40, 40, 40), n=4, caps=False))
    for k in range(4):
        x = -10 + k * 9
        c = np.array([x, park_h(x, -14) + 7.5, -15.4])
        parts.append(box(c, (0.8, 0.6, 0.6), (40, 60, 220)))
        parts.append(cyl(c + (0, 0.3, 0), c + (0, 1.4, 0), 0.03, (40, 40, 40), n=4))
    # sign
    parts.append(cyl((7, park_h(7, 1.6), 1.6), (7, park_h(7, 1.6) + 1.6, 1.6), 0.05, (50, 80, 110), n=6))
    parts.append(box((7, park_h(7, 1.6) + 1.4, 1.6), (0.8, 0.45, 0.04), (30, 30, 30)))
    parts.append(box((7, park_h(7, 1.6) + 1.4, 1.63), (0.7, 0.35, 0.02), (40, 180, 250)).set(bias=0.01))
    # trees: pines + birches
    for k in range(80):
        x = rng.uniform(-14, 34)
        z = rng.uniform(-26, -4.5)
        if rng.rand() < 0.6:
            parts.append(tree_pine((x, park_h(x, z) - 0.05, z), rng.uniform(1.0, 2.0), rng, col=(60, 120, 40)))
        else:
            parts.append(tree_birch((x, park_h(x, z) - 0.05, z), rng.uniform(0.8, 1.3), rng))
    # snowy mountains far away
    for k in range(7):
        x = rng.uniform(-80, 100)
        h = rng.uniform(30, 55)
        base = np.array([x, -12, -120])
        apex = base + (rng.uniform(-6, 6), h, 0)
        parts.append(cone(base, apex, rng.uniform(30, 45), (130, 110, 100), n=7))
        parts.append(cone(base + (apex - base) * 0.68, apex + (0, 0.5, 0), 12, (250, 248, 245), n=7))
    light = Light(key_dir=(0.3, 0.9, 0.4), key_col=(0.95, 1.0, 1.05), sky=(1.1, 1.0, 0.9), ground=(0.55, 0.65, 0.6),
                  ka=0.62, kd=0.55, fog=(240, 215, 185), fog_start=35, fog_end=160, fog_max=0.7)
    sky = [(0.0, (225, 150, 70)), (0.45, (245, 200, 140)), (0.6, (250, 225, 190)), (1.0, (250, 225, 190))]
    return cat(parts), light, sky
