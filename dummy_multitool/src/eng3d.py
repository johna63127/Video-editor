"""Tiny flat-shaded low-poly 3D engine (numpy + cv2 painter's algorithm).

Coordinates: X forward (direction of travel), Y up, Z = rider's right.
Colors are BGR tuples 0..255.
"""
import math
import numpy as np
import cv2


def nrm(v):
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


def rot_axis(axis, ang):
    a = nrm(axis)
    x, y, z = a
    c, s = math.cos(ang), math.sin(ang)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def rx(a): return rot_axis((1, 0, 0), a)
def ry(a): return rot_axis((0, 1, 0), a)
def rz(a): return rot_axis((0, 0, 1), a)


class Mesh:
    """Triangle soup. V: (n,3,3); C: (n,3) BGR; cull/unlit/bias per tri."""

    def __init__(self, V=None, C=None, cull=None, unlit=None, bias=None, cap=None):
        if V is None:
            V = np.zeros((0, 3, 3))
        self.V = np.asarray(V, dtype=np.float64).reshape(-1, 3, 3)
        n = len(self.V)
        self.C = np.zeros((n, 3)) if C is None else np.broadcast_to(np.asarray(C, dtype=np.float64), (n, 3)).copy()
        self.cull = np.ones(n, bool) if cull is None else np.broadcast_to(np.asarray(cull, bool), (n,)).copy()
        self.unlit = np.zeros(n, bool) if unlit is None else np.broadcast_to(np.asarray(unlit, bool), (n,)).copy()
        self.bias = np.zeros(n) if bias is None else np.broadcast_to(np.asarray(bias, np.float64), (n,)).copy()
        # cap color used for back faces in slice mode (-1 = none)
        self.cap = -np.ones((n, 3)) if cap is None else np.broadcast_to(np.asarray(cap, np.float64), (n, 3)).copy()

    def __len__(self):
        return len(self.V)

    def copy(self):
        return Mesh(self.V.copy(), self.C.copy(), self.cull.copy(), self.unlit.copy(), self.bias.copy(), self.cap.copy())

    def tf(self, R=None, t=None, s=None):
        V = self.V
        if s is not None:
            V = V * np.asarray(s, dtype=np.float64)
        if R is not None:
            V = V @ np.asarray(R).T
        if t is not None:
            V = V + np.asarray(t, dtype=np.float64)
        m = self.copy()
        m.V = V
        return m

    def set(self, **kw):
        m = self.copy()
        n = len(m)
        for k, v in kw.items():
            cur = getattr(m, k)
            setattr(m, k, np.broadcast_to(np.asarray(v, dtype=cur.dtype), cur.shape).copy())
        return m


def cat(meshes):
    meshes = [m for m in meshes if m is not None and len(m)]
    if not meshes:
        return Mesh()
    out = Mesh()
    out.V = np.concatenate([m.V for m in meshes])
    out.C = np.concatenate([m.C for m in meshes])
    out.cull = np.concatenate([m.cull for m in meshes])
    out.unlit = np.concatenate([m.unlit for m in meshes])
    out.bias = np.concatenate([m.bias for m in meshes])
    out.cap = np.concatenate([m.cap for m in meshes])
    return out


def orient_out(V, inside):
    """Flip triangles so normals point away from the given inside points (n,3)."""
    V = np.array(V, dtype=np.float64)
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    cen = V.mean(axis=1)
    flip = np.einsum('ij,ij->i', n, cen - inside) < 0
    V[flip] = V[flip][:, [0, 2, 1]]
    return V


# ---------------------------------------------------------------- builders

def loft(rings, centers, color, caps=True, cull=True):
    """rings: list of (k,3) arrays with equal k. centers: list of ring centers."""
    rings = [np.asarray(r, dtype=np.float64) for r in rings]
    k = len(rings[0])
    tris, ins = [], []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        cmid = (np.asarray(centers[i]) + np.asarray(centers[i + 1])) / 2
        for j in range(k):
            j2 = (j + 1) % k
            tris.append([a[j], a[j2], b[j2]]); ins.append(cmid)
            tris.append([a[j], b[j2], b[j]]); ins.append(cmid)
    if caps:
        for idx, d in ((0, 1), (len(rings) - 1, -1)):
            r = rings[idx]
            c = np.asarray(centers[idx], dtype=np.float64)
            # inside point slightly into the loft
            other = np.asarray(centers[idx + d], dtype=np.float64)
            insp = c + (other - c) * 0.05
            for j in range(k):
                tris.append([c, r[j], r[(j + 1) % k]]); ins.append(insp)
    V = orient_out(np.array(tris), np.array(ins))
    return Mesh(V, color, cull=cull)


def superellipse(n, a, b, p=2.5, phase=0.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False) + phase
    c, s = np.cos(t), np.sin(t)
    x = a * np.sign(c) * np.abs(c) ** (2 / p)
    y = b * np.sign(s) * np.abs(s) ** (2 / p)
    return x, y


def frame_from(axis, ref):
    ax = nrm(axis)
    u = np.asarray(ref, dtype=np.float64)
    u = u - ax * np.dot(u, ax)
    if np.linalg.norm(u) < 1e-6:
        u = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 1.0, 0])
        u = u - ax * np.dot(u, ax)
    u = nrm(u)
    v = np.cross(ax, u)
    return ax, u, v


def bone_loft(A, B, ref, profile, color, n=12, caps=True, jitter=0.0, seed=0, p_default=2.4, hem=0.0):
    """Loft along A->B. profile: list of (t, a, b[, p]) with a along `ref`-ish axis
    (side) and b along the other (fwd). ref defines the 'a' axis direction."""
    A = np.asarray(A, float); B = np.asarray(B, float)
    ax, u, v = frame_from(B - A, ref)
    L = np.linalg.norm(B - A)
    rng = np.random.RandomState(seed)
    rings, cents = [], []
    for idx, pr in enumerate(profile):
        t, a, b = pr[:3]
        p = pr[3] if len(pr) > 3 else p_default
        x, y = superellipse(n, a, b, p)
        if jitter > 0:
            jj = 1 + jitter * (rng.rand(n) * 2 - 1)
            x, y = x * jj, y * jj
        c = A + ax * (t * L)
        ring = c + np.outer(x, u) + np.outer(y, v)
        if hem and idx == len(profile) - 1:
            zig = np.where(np.arange(n) % 2 == 0, hem, -hem * 0.4)
            ring = ring + np.outer(zig, ax)
        rings.append(ring); cents.append(c)
    return loft(rings, cents, color, caps=caps)


def box(center, size, color, R=None, cull=True):
    sx, sy, sz = np.asarray(size, float) / 2
    P = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)])
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    tris = []
    for a, b, c, d in faces:
        tris.append([P[a], P[b], P[c]]); tris.append([P[a], P[c], P[d]])
    V = np.array(tris)
    V = orient_out(V, np.zeros((len(V), 3)))
    m = Mesh(V, color, cull=cull)
    return m.tf(R=R, t=center)


def cyl(A, B, r, color, n=12, caps=True, r2=None, ref=(0, 1, 0)):
    r2 = r if r2 is None else r2
    return bone_loft(A, B, ref, [(0, r, r, 2), (1, r2, r2, 2)], color, n=n, caps=caps)


def sphere(c, r, color, nu=12, nv=8, scale=(1, 1, 1)):
    c = np.asarray(c, float)
    tris = []
    for i in range(nv):
        t0, t1 = math.pi * i / nv, math.pi * (i + 1) / nv
        for j in range(nu):
            p0, p1 = 2 * math.pi * j / nu, 2 * math.pi * (j + 1) / nu
            def P(t, p):
                return np.array([math.sin(t) * math.cos(p), math.cos(t), math.sin(t) * math.sin(p)]) * r * np.asarray(scale)
            a, b, cc, d = P(t0, p0), P(t0, p1), P(t1, p1), P(t1, p0)
            if i > 0:
                tris.append([a, b, cc])
            if i < nv - 1:
                tris.append([a, cc, d])
    V = orient_out(np.array(tris), np.zeros((len(tris), 3)))
    return Mesh(V + c, color)


def torus(c, axis, R, r, color, nu=32, nv=8, ref=(0, 1, 0)):
    ax, u, v = frame_from(axis, ref)
    tris, ins = [], []
    for i in range(nu):
        a0, a1 = 2 * math.pi * i / nu, 2 * math.pi * (i + 1) / nu
        for j in range(nv):
            b0, b1 = 2 * math.pi * j / nv, 2 * math.pi * (j + 1) / nv
            def P(a, b):
                d = u * math.cos(a) + v * math.sin(a)
                return (R + r * math.cos(b)) * d + r * math.sin(b) * ax
            p00, p10, p11, p01 = P(a0, b0), P(a1, b0), P(a1, b1), P(a0, b1)
            am = (a0 + a1) / 2
            cin = R * (u * math.cos(am) + v * math.sin(am))
            tris += [[p00, p10, p11], [p00, p11, p01]]
            ins += [cin, cin]
    V = orient_out(np.array(tris), np.array(ins))
    return Mesh(V + np.asarray(c, float), color)


def quad(p0, p1, p2, p3, color, nx=1, ny=1, cull=False, jitter=0.0, seed=0, colfn=None):
    """Bilinear patch subdivided into nx*ny cells (tiling fixes painter's issues)."""
    P = [np.asarray(p, float) for p in (p0, p1, p2, p3)]
    rng = np.random.RandomState(seed)
    tris, cols = [], []
    def at(i, j):
        s, t = i / nx, j / ny
        return (P[0] * (1 - s) * (1 - t) + P[1] * s * (1 - t) + P[2] * s * t + P[3] * (1 - s) * t)
    grid = np.array([[at(i, j) for j in range(ny + 1)] for i in range(nx + 1)])
    if jitter:
        nn = np.cross(P[1] - P[0], P[3] - P[0]); nn = nn / (np.linalg.norm(nn) + 1e-9)
        grid = grid + rng.randn(nx + 1, ny + 1, 1) * jitter * nn
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]
            col = color if colfn is None else colfn(i, j, (a + c) / 2)
            tris += [[a, b, c], [a, c, d]]
            cols += [col, col]
    return Mesh(np.array(tris), np.array(cols, float), cull=cull)


def cone(base, apex, r, color, n=10, ref=(1, 0, 0)):
    base = np.asarray(base, float); apex = np.asarray(apex, float)
    ax, u, v = frame_from(apex - base, ref)
    tris, ins = [], []
    cen = base + (apex - base) * 0.3
    for j in range(n):
        a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
        p0 = base + r * (u * math.cos(a0) + v * math.sin(a0))
        p1 = base + r * (u * math.cos(a1) + v * math.sin(a1))
        tris += [[p0, p1, apex], [base, p1, p0]]
        ins += [cen, cen]
    return Mesh(orient_out(np.array(tris), np.array(ins)), color)


def rock(c, size, color, seed=0, n=7):
    """Irregular low-poly boulder."""
    rng = np.random.RandomState(seed)
    m = sphere((0, 0, 0), 1.0, color, nu=n, nv=5)
    V = m.V
    # displace each unique vertex consistently
    key = np.round(V * 1000).astype(np.int64)
    flat = key.reshape(-1, 3)
    uniq, inv = np.unique(flat, axis=0, return_inverse=True)
    disp = 0.75 + 0.5 * rng.rand(len(uniq))
    V = (V.reshape(-1, 3) * disp[inv.ravel()][:, None]).reshape(-1, 3, 3)
    V[..., 1] = np.maximum(V[..., 1], -0.25)
    m.V = orient_out(V, np.zeros((len(V), 3)))
    return m.tf(s=size, t=c)


# ---------------------------------------------------------------- camera / render

class Camera:
    def __init__(self, eye, target, fov=50, up=(0, 1, 0), roll=0.0):
        self.eye = np.asarray(eye, float)
        self.target = np.asarray(target, float)
        self.fov = fov
        f = nrm(self.target - self.eye)
        r = nrm(np.cross(f, up))
        u = np.cross(r, f)
        if roll:
            c, s = math.cos(roll), math.sin(roll)
            r, u = r * c + u * s, -r * s + u * c
        self.f, self.r, self.u = f, r, u


class Light:
    def __init__(self, key_dir=(0.5, 0.8, 0.45), key_col=(0.85, 0.95, 1.05), sky=(1.0, 0.92, 0.82),
                 ground=(0.55, 0.6, 0.65), ka=0.68, kd=0.55, fog=None, fog_start=20, fog_end=80, fog_max=0.85):
        # NOTE colors are BGR multipliers: key_col warm = more R
        self.L = nrm(key_dir)
        self.key = np.asarray(key_col)
        self.sky = np.asarray(sky)
        self.ground = np.asarray(ground)
        self.ka, self.kd = ka, kd
        self.fog = None if fog is None else np.asarray(fog, float)
        self.fog_start, self.fog_end, self.fog_max = fog_start, fog_end, fog_max


def project(P, cam, W, H):
    d = P - cam.eye
    x = d @ cam.r; y = d @ cam.u; z = d @ cam.f
    fp = (H / 2) / math.tan(math.radians(cam.fov) / 2)
    zs = np.maximum(z, 1e-6)
    return np.stack([W / 2 + fp * x / zs, H / 2 - fp * y / zs], -1), z


def render(mesh, cam, img, light, near=0.08, slice_mode=False, snap=0):
    H, W = img.shape[:2]
    if len(mesh) == 0:
        return img
    V = mesh.V
    S, Z = project(V.reshape(-1, 3), cam, W, H)
    S = S.reshape(-1, 3, 2); Z = Z.reshape(-1, 3)
    keep = Z.min(axis=1) > near
    # offscreen reject
    mnx, mxx = S[..., 0].min(1), S[..., 0].max(1)
    mny, mxy = S[..., 1].min(1), S[..., 1].max(1)
    keep &= (mxx > -50) & (mnx < W + 50) & (mxy > -50) & (mny < H + 50)
    # degenerate huge tris guard
    keep &= (mxx - mnx < W * 6) & (mxy - mny < H * 6)
    N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    N = nrm(N)
    cen = V.mean(axis=1)
    view = cen - cam.eye
    facing = np.einsum('ij,ij->i', N, view) < 0
    back = ~facing
    hascap = mesh.cap[:, 0] >= 0
    if slice_mode:
        keep &= facing | ~mesh.cull | hascap
    else:
        keep &= facing | ~mesh.cull
    # double-sided: flip normals to face camera for lighting
    Nl = np.where(back[:, None], -N, N)
    ndl = np.clip(Nl @ light.L, 0, 1)
    hemi = 0.5 + 0.5 * Nl[:, 1]
    amb = light.ground[None] * (1 - hemi[:, None]) + light.sky[None] * hemi[:, None]
    shade = amb * light.ka + light.key[None] * ndl[:, None] * light.kd
    col = mesh.C * np.where(mesh.unlit[:, None], 1.0, shade)
    if slice_mode:
        capm = back & hascap
        col[capm] = mesh.cap[capm]
    zc = Z.mean(axis=1)
    if light.fog is not None:
        f = np.clip((zc - light.fog_start) / (light.fog_end - light.fog_start), 0, 1) * light.fog_max
        col = col * (1 - f[:, None]) + light.fog[None] * f[:, None]
    col = np.clip(col, 0, 255)
    idx = np.nonzero(keep)[0]
    order = idx[np.argsort(-(zc[idx] - mesh.bias[idx]))]
    if snap:
        S = np.round(S / snap) * snap
    S = np.nan_to_num(np.clip(S, -1e5, 1e5))
    P = np.round(S * 16).astype(np.int32)
    cols = col.astype(np.int32).tolist()
    fill = cv2.fillConvexPoly
    for i in order.tolist():
        fill(img, P[i], cols[i], cv2.LINE_8, 4)
    return img


def sky_gradient(W, H, stops):
    """stops: list of (y_frac, BGR)."""
    ys = np.linspace(0, 1, H)
    img = np.zeros((H, W, 3), np.float32)
    fr = [s[0] for s in stops]
    for c in range(3):
        img[:, :, c] = np.interp(ys, fr, [s[1][c] for s in stops])[:, None]
    return img.astype(np.uint8)


def slice_mesh(mesh, point, normal):
    """Keep the half with dot(v-point, normal) <= 0; flatten straddlers onto the plane."""
    m = mesh.copy()
    n = nrm(normal)
    d = np.einsum('ijk,k->ij', m.V - np.asarray(point, float), n)
    outside = d > 0
    keep = ~outside.all(axis=1)
    V = m.V.copy()
    V[outside] = V[outside] - (d[outside][:, None] * n[None])
    m.V = V
    for k in ('V', 'C', 'cull', 'unlit', 'bias', 'cap'):
        setattr(m, k, getattr(m, k)[keep])
    return m
