"""Tiny low-poly 3D engine: numpy + cv2.

Triangle meshes with per-face colours, look-at camera, outward normals, back-face
culling, flat shading (warm key + cool hemispheric ambient + spot lights),
fog, painter's-algorithm sort, textured quads, vertex wobble, slice-open caps.
Renders at 2x and the caller downsamples with INTER_AREA.
"""
import math
import numpy as np
import cv2


def norm(v):
    v = np.asarray(v, np.float64)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


# --------------------------------------------------------------------------- meshes
class Mesh:
    def __init__(self, v, f, col, double=False, emissive=0.0, bias=0.0, shade=1.0, cap=None,
                 flat=False, sliceable=False):
        self.sliceable = sliceable
        self.v = np.asarray(v, np.float64)
        self.f = np.asarray(f, np.int32)
        col = np.asarray(col, np.float64)
        if col.ndim == 1:
            col = np.tile(col, (len(self.f), 1))
        self.c = col
        self.double = double      # no culling, two-sided lighting
        self.emissive = emissive  # 0..1 added unlit
        self.bias = bias          # painter depth bias (negative = drawn later)
        self.shade = shade
        self.cap = cap            # colour for back faces when sliced open
        self.flat = flat          # ignore lighting entirely (UI-like)

    def copy(self):
        m = Mesh(self.v.copy(), self.f.copy(), self.c.copy(), self.double, self.emissive, self.bias,
                 self.shade, self.cap, self.flat, self.sliceable)
        return m

    def xform(self, R=None, t=None, s=None):
        v = self.v
        if s is not None:
            v = v * s
        if R is not None:
            v = v @ np.asarray(R).T
        if t is not None:
            v = v + np.asarray(t)
        self.v = v
        return self


def orient_outward(v, f, center=None):
    """Flip faces so normals point away from center (per-part, convex-ish parts)."""
    v = np.asarray(v); f = np.asarray(f).copy()
    if center is None:
        center = v.mean(0)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    cen = (a + b + c) / 3
    flip = np.einsum("ij,ij->i", n, cen - center) < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    return f


def merge(meshes):
    vs, fs, cs, off = [], [], [], 0
    for m in meshes:
        vs.append(m.v); fs.append(m.f + off); cs.append(m.c); off += len(m.v)
    return Mesh(np.concatenate(vs), np.concatenate(fs), np.concatenate(cs))


def box(size, col, center=(0, 0, 0), R=None, **kw):
    sx, sy, sz = np.asarray(size) / 2
    v = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)], np.float64)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    f = []
    for q in quads:
        f += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    f = orient_outward(v, f, np.zeros(3))
    m = Mesh(v, f, col, **kw)
    return m.xform(R, center)


def superellipse_ring(n, a, b, p=2.6, jitter=0.0, rng=None, phase=0.0):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False) + phase
    c, s = np.cos(th), np.sin(th)
    x = a * np.sign(c) * np.abs(c) ** (2 / p)
    y = b * np.sign(s) * np.abs(s) ** (2 / p)
    if jitter and rng is not None:
        k = 1 + rng.uniform(-jitter, jitter, n)
        x, y = x * k, y * k
    return x, y


def loft(A, B, profile, col, seg=8, p=2.6, front=(0, 0, 1), jitter=0.0, rng=None, caps=True,
         hem_zigzag=0.0, **kw):
    """Tube from A to B; profile = list of (t, rx, rz) radii along the segment.
    rx across 'side', rz along 'front' direction."""
    A = np.asarray(A, np.float64); B = np.asarray(B, np.float64)
    u = B - A
    L = np.linalg.norm(u)
    u = u / max(L, 1e-9)
    fr = np.asarray(front, np.float64)
    fr = fr - u * np.dot(fr, u)
    if np.linalg.norm(fr) < 1e-6:
        fr = np.array([1.0, 0, 0]) - u * u[0]
    fr = norm(fr)
    side = np.cross(u, fr)
    verts, centers = [], []
    for k, (t, rx, rz) in enumerate(profile):
        x, y = superellipse_ring(seg, rx, rz, p, jitter, rng)
        c = A + u * (L * t)
        if hem_zigzag and k == len(profile) - 1:
            zz = np.where(np.arange(seg) % 2 == 0, hem_zigzag, -hem_zigzag)
            c_ring = c[None, :] + u[None, :] * zz[:, None] * L
        else:
            c_ring = np.tile(c, (seg, 1))
        ring = c_ring + side[None, :] * x[:, None] + fr[None, :] * y[:, None]
        verts.append(ring); centers.append(c)
    v = np.concatenate(verts)
    f, fc = [], []
    nr = len(profile)
    for k in range(nr - 1):
        for j in range(seg):
            a = k * seg + j; b = k * seg + (j + 1) % seg
            c = (k + 1) * seg + (j + 1) % seg; d = (k + 1) * seg + j
            f += [(a, b, c), (a, c, d)]
            mid = (centers[k] + centers[k + 1]) / 2
            fc += [mid, mid]
    if caps:
        for k, cen in ((0, centers[0]), (nr - 1, centers[-1])):
            ci = len(v)
            v = np.vstack([v, cen])
            for j in range(seg):
                f.append((ci, k * seg + j, k * seg + (j + 1) % seg))
                fc.append(cen - u * (0.5 if k == 0 else -0.5))
    f = np.array(f, np.int32)
    # orient each face away from the local axis point
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    cen = (a + b + c) / 3
    flip = np.einsum("ij,ij->i", n, cen - np.array(fc)) < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    return Mesh(v, f, col, **kw)


def cylinder(A, B, r, col, seg=10, **kw):
    return loft(A, B, [(0, r, r), (1, r, r)], col, seg=seg, p=2.0, **kw)


def cone(base, tip, r, col, seg=8, **kw):
    return loft(base, tip, [(0, r, r), (1, 0.001, 0.001)], col, seg=seg, p=2.0, **kw)


def sphere(center, r, col, seg=10, rings=7, squash=(1, 1, 1), jitter=0.0, rng=None, **kw):
    v = []
    for i in range(1, rings):
        ph = np.pi * i / rings
        for j in range(seg):
            th = 2 * np.pi * j / seg
            v.append([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)])
    v = np.array(v + [[0, 1, 0], [0, -1, 0]])
    if jitter and rng is not None:
        v *= (1 + rng.uniform(-jitter, jitter, (len(v), 1)))
    top, bot = len(v) - 2, len(v) - 1
    f = []
    for i in range(rings - 2):
        for j in range(seg):
            a = i * seg + j; b = i * seg + (j + 1) % seg
            c = (i + 1) * seg + (j + 1) % seg; d = (i + 1) * seg + j
            f += [(a, b, c), (a, c, d)]
    for j in range(seg):
        f.append((top, j, (j + 1) % seg))
        last = (rings - 2) * seg
        f.append((bot, last + (j + 1) % seg, last + j))
    f = orient_outward(v, f, np.zeros(3))
    v = v * np.asarray(squash) * r + np.asarray(center)
    return Mesh(v, f, col, **kw)


def torus(center, R, r, col, seg=24, tseg=6, axis="z", arc=2 * np.pi, **kw):
    v, f, cen = [], [], []
    closed = arc >= 2 * np.pi - 1e-6
    nseg = seg if closed else seg + 1
    for i in range(nseg):
        a = arc * i / seg
        ca, sa = np.cos(a), np.sin(a)
        for j in range(tseg):
            b = 2 * np.pi * j / tseg
            v.append([(R + r * np.cos(b)) * ca, (R + r * np.cos(b)) * sa, r * np.sin(b)])
    v = np.array(v)
    for i in range(seg):
        i2 = (i + 1) % nseg if closed else i + 1
        for j in range(tseg):
            a = i * tseg + j; b = i * tseg + (j + 1) % tseg
            c = i2 * tseg + (j + 1) % tseg; d = i2 * tseg + j
            ang = arc * (i + 0.5) / seg
            cc = [R * np.cos(ang), R * np.sin(ang), 0]
            f += [(a, b, c), (a, c, d)]; cen += [cc, cc]
    f = np.array(f, np.int32)
    A, B, C = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(B - A, C - A)
    flip = np.einsum("ij,ij->i", n, (A + B + C) / 3 - np.array(cen)) < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    if axis == "x":
        v = v @ rot_y(np.pi / 2).T
    elif axis == "y":
        v = v @ rot_x(np.pi / 2).T
    return Mesh(v + np.asarray(center), f, col, **kw)


def grid(x0, x1, z0, z1, nx, nz, height_fn, color_fn, **kw):
    """Tiled ground (many small tiles, so painter sort / near-plane never drop big tris)."""
    xs = np.linspace(x0, x1, nx + 1); zs = np.linspace(z0, z1, nz + 1)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    Y = height_fn(X, Z)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    f, cols = [], []
    for i in range(nx):
        for j in range(nz):
            a = i * (nz + 1) + j; b = (i + 1) * (nz + 1) + j
            c = (i + 1) * (nz + 1) + j + 1; d = i * (nz + 1) + j + 1
            col = color_fn(i, j, (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2)
            f += [(a, d, c), (a, c, b)]
            cols += [col, col]
    f = np.array(f, np.int32)
    # face up
    A, B, C = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(B - A, C - A)
    flip = n[:, 1] < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    return Mesh(v, f, np.array(cols), **kw)


# --------------------------------------------------------------------------- textured quad
class Quad:
    def __init__(self, pts, tex, lit=False, bias=0.0, interp=cv2.INTER_LINEAR, double=True):
        self.p = np.asarray(pts, np.float64)  # TL, TR, BR, BL world
        self.tex = tex                        # RGBA uint8
        self.lit = lit
        self.bias = bias
        self.interp = interp
        self.double = double


# --------------------------------------------------------------------------- camera / lights
class Camera:
    def __init__(self, pos, target, fov=50, up=(0, 1, 0), roll=0.0):
        self.pos = np.asarray(pos, np.float64)
        f = norm(np.asarray(target, np.float64) - self.pos)
        r = norm(np.cross(f, up))
        u = np.cross(r, f)
        if roll:
            c, s = math.cos(roll), math.sin(roll)
            r, u = r * c + u * s, -r * s + u * c
        self.f, self.r, self.u = f, r, u
        self.fov = fov


class Spot:
    def __init__(self, pos, direction, inner=14, outer=30, intensity=3.0, color=(1, 0.97, 0.9), rng=9.0,
                 cutoff=True):
        self.pos = np.asarray(pos, np.float64)
        self.dir = norm(direction)
        self.ci, self.co = math.cos(math.radians(inner)), math.cos(math.radians(outer))
        self.I = intensity
        self.col = np.asarray(color)
        self.rng = rng
        self.cutoff = cutoff


class Light:
    def __init__(self, key_dir=(-0.4, 0.8, 0.5), key_col=(1.0, 0.92, 0.8), key=0.9,
                 sky=(0.55, 0.62, 0.8), ground=(0.25, 0.22, 0.2), amb=0.55,
                 fog_col=None, fog_near=20, fog_far=60, spots=()):
        self.key_dir = norm(key_dir)
        self.key_col = np.asarray(key_col) * key
        self.sky = np.asarray(sky) * amb
        self.ground = np.asarray(ground) * amb
        self.fog_col = None if fog_col is None else np.asarray(fog_col)
        self.fog_near, self.fog_far = fog_near, fog_far
        self.spots = list(spots)


# --------------------------------------------------------------------------- render
def render(img, cam, meshes, light, quads=(), slice_plane=None, wobble=3, near=0.08):
    """Draw meshes/quads onto img (uint8 HxWx3, RGB) in place."""
    H, W = img.shape[:2]
    fpx = (H / 2) / math.tan(math.radians(cam.fov) / 2)
    cx, cy = W / 2, H / 2
    items = []   # (depth, kind, payload)

    if meshes:
        V, F, C, EM, DB, CAPS, DBL, FLAT, SL = [], [], [], [], [], [], [], [], []
        off = 0
        for m in meshes:
            V.append(m.v); F.append(m.f + off); off += len(m.v)
            C.append(m.c * m.shade)
            n = len(m.f)
            EM.append(np.full(n, m.emissive)); DB.append(np.full(n, m.bias))
            CAPS.append(np.tile(np.asarray(m.cap if m.cap is not None else (-1, -1, -1), np.float64), (n, 1)))
            DBL.append(np.full(n, m.double)); FLAT.append(np.full(n, m.flat)); SL.append(np.full(n, m.sliceable))
        V = np.concatenate(V); F = np.concatenate(F); C = np.concatenate(C)
        EM = np.concatenate(EM); DB = np.concatenate(DB); CAPS = np.concatenate(CAPS)
        DBL = np.concatenate(DBL); FLAT = np.concatenate(FLAT); SL = np.concatenate(SL)

        A, B, Cc = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        N = norm(np.cross(B - A, Cc - A))
        cen = (A + B + Cc) / 3
        to_cam = cam.pos - cen
        facing = np.einsum("ij,ij->i", N, to_cam) > 0
        keep = facing | DBL
        capped = np.zeros(len(F), bool)
        if slice_plane is not None:
            # slice_plane: (point, normal) - sliceable meshes keep the side where dot(p - point, normal) <= 0
            sp, sn = slice_plane
            sn = np.asarray(sn, float)
            sd = (V - sp) @ sn
            tri_in_scope = SL
            dmax = np.maximum(np.maximum(sd[F[:, 0]], sd[F[:, 1]]), sd[F[:, 2]])
            dmin = np.minimum(np.minimum(sd[F[:, 0]], sd[F[:, 1]]), sd[F[:, 2]])
            drop = tri_in_scope & (dmin > 0)
            keep &= ~drop
            # straddling: flatten verts onto the plane
            strad = tri_in_scope & (dmax > 0) & (dmin <= 0)
            if strad.any():
                vv = V.copy()
                idx = np.unique(F[strad].ravel())
                over = idx[sd[idx] > 0]
                vv[over] -= np.outer(sd[over], sn)
                V = vv
                A, B, Cc = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
                cen = (A + B + Cc) / 3
            # back faces of in-scope meshes become visible: paint them with cap colour
            back = tri_in_scope & ~facing & ~drop
            capped = back & (CAPS[:, 0] >= 0)
            keep |= back
        # lighting (two-sided)
        Nl = np.where(facing[:, None], N, -N)
        hemi = 0.5 + 0.5 * Nl[:, 1:2]
        amb = light.sky * hemi + light.ground * (1 - hemi)
        key = np.clip(Nl @ light.key_dir, 0, None)[:, None] * light.key_col
        lit = amb + key
        for s in light.spots:
            Lv = cen - s.pos
            d = np.linalg.norm(Lv, axis=1)
            Ld = Lv / np.maximum(d, 1e-6)[:, None]
            ca = Ld @ s.dir
            cone_f = np.clip((ca - s.co) / max(s.ci - s.co, 1e-4), 0, 1)
            lam = np.clip(np.einsum("ij,ij->i", Nl, -Ld), 0, None) * 0.8 + 0.2
            fall = s.I / (1 + (d / s.rng) ** 2)
            if s.cutoff:
                cone_f *= np.clip(1 - (cen[:, 1] - s.pos[1] - 0.15) / 0.8, 0, 1)
            lit = lit + (cone_f * lam * fall)[:, None] * s.col
        col = C * lit
        col = np.where(FLAT[:, None], C, col)
        col = col + C * EM[:, None]
        col = np.where(capped[:, None], CAPS, col)
        # camera space
        rel = V - cam.pos
        xc, yc, zc = rel @ cam.r, rel @ cam.u, rel @ cam.f
        zt = np.stack([zc[F[:, 0]], zc[F[:, 1]], zc[F[:, 2]]], 1)
        keep &= (zt.min(1) > near)
        if light.fog_col is not None:
            fz = np.clip((zt.mean(1) - light.fog_near) / (light.fog_far - light.fog_near), 0, 1)[:, None]
            col = col * (1 - fz) + light.fog_col * fz
        sx = cx + fpx * xc / np.maximum(zc, 1e-6)
        sy = cy - fpx * yc / np.maximum(zc, 1e-6)
        if wobble:
            sx = np.round(sx / wobble) * wobble
            sy = np.round(sy / wobble) * wobble
        P = np.stack([sx, sy], 1)
        tri_p = P[F]                                   # (n,3,2)
        on = keep & (tri_p[:, :, 0].max(1) > -50) & (tri_p[:, :, 0].min(1) < W + 50) & \
            (tri_p[:, :, 1].max(1) > -50) & (tri_p[:, :, 1].min(1) < H + 50)
        depth = zt.mean(1) + DB
        col8 = np.clip(col * 255, 0, 255).astype(np.int32)
        for i in np.nonzero(on)[0]:
            items.append((depth[i], 0, (tri_p[i], col8[i])))

    for q in quads:
        rel = q.p - cam.pos
        xc, yc, zc = rel @ cam.r, rel @ cam.u, rel @ cam.f
        if zc.min() <= near:
            continue
        if not q.double:
            n = np.cross(q.p[1] - q.p[0], q.p[3] - q.p[0])
            if np.dot(n, cam.pos - q.p.mean(0)) <= 0:
                continue
        sx = cx + fpx * xc / zc; sy = cy - fpx * yc / zc
        items.append((zc.mean() + q.bias, 1, (np.stack([sx, sy], 1), q)))

    items.sort(key=lambda it: -it[0])
    for _, kind, pl in items:
        if kind == 0:
            pts, c = pl
            cv2.fillConvexPoly(img, np.round(pts * 4).astype(np.int32), (int(c[0]), int(c[1]), int(c[2])),
                               lineType=cv2.LINE_8, shift=2)
        else:
            pts, q = pl
            draw_quad(img, pts, q.tex, q.interp)
    return img


def draw_quad(img, dst, tex, interp=cv2.INTER_LINEAR, alpha_mul=1.0):
    H, W = img.shape[:2]
    x0, y0 = np.floor(dst.min(0)).astype(int)
    x1, y1 = np.ceil(dst.max(0)).astype(int)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x1 + 1), min(H, y1 + 1)
    if xb <= xa or yb <= ya:
        return
    th, tw = tex.shape[:2]
    src = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]])
    M = cv2.getPerspectiveTransform(src, np.float32(dst - [xa, ya]))
    warped = cv2.warpPerspective(tex, M, (xb - xa, yb - ya), flags=interp, borderMode=cv2.BORDER_CONSTANT,
                                 borderValue=(0, 0, 0, 0))
    a = warped[..., 3:4].astype(np.float32) / 255.0 * alpha_mul
    roi = img[ya:yb, xa:xb].astype(np.float32)
    img[ya:yb, xa:xb] = (roi * (1 - a) + warped[..., :3].astype(np.float32) * a).astype(np.uint8)
