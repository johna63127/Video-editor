"""APX BIKE — editorial / magazine-style ad with motion graphics. 1080x1920 @ 60fps.
Key content kept in the Meta Reels safe zone (y 270..1250, x 65..1015); masthead/footer are decorative."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

D = "/tmp/claude-0/s/486157436847/scratchpad/"
O = D + "apx3/"
W, H, FPS = 1080, 1920, 60
PAPER = (241, 238, 232); INK = (17, 17, 17); GRAY = (128, 124, 117); RED = (204, 39, 39); RULE = (17, 17, 17)
SERIF = O + "fonts/InstrumentSerif-Regular.ttf"; SERIF_I = O + "fonts/InstrumentSerif-Italic.ttf"
SANS = O + "fonts/Inter%5Bopsz,wght%5D.ttf"
ML, MR = 80, 1000

SUF = os.environ.get("SUF", ""); LOOP = SUF == "_loop"
words = json.load(open(O + f"words{SUF}.json"))
def w(i): return words[i]["s"]
T_END = words[-1]["e"] + 1.4
NF = int(math.ceil(T_END * FPS))
if LOOP:  # loop: video ends exactly where the voice file ends (cut before "six")
    import soundfile as _sf; NF = int(round(_sf.info(O + "voice_raw_loop.wav").duration * FPS)); T_END = NF / FPS
PREVIEW = [float(x) for x in sys.argv[1:]]

# ---------------------------------------------------------------- easing
def clamp(x): return max(0.0, min(1.0, x))
def eo(x): x = clamp(x); return 1 - 2 ** (-10 * x) if x < 1 else 1.0          # ease-out expo
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2  # ease-in-out cubic
def ei(x): x = clamp(x); return x ** 3

# ---------------------------------------------------------------- type
_fc = {}
def sans(sz, wt=600):
    k = ("s", sz, wt)
    if k not in _fc:
        f = ImageFont.truetype(SANS, sz)
        try: f.set_variation_by_axes([min(32, max(14, sz)), wt])
        except Exception: pass
        _fc[k] = f
    return _fc[k]
def serif(sz, italic=False):
    k = ("r", sz, italic)
    if k not in _fc: _fc[k] = ImageFont.truetype(SERIF_I if italic else SERIF, sz)
    return _fc[k]

def line_img(runs, pad=6):
    """runs: list of (text, font, color). Returns RGBA image of one typeset line (tight to ascent/descent)."""
    asc = max(f.getmetrics()[0] for _, f, _ in runs); dsc = max(f.getmetrics()[1] for _, f, _ in runs)
    wsum = sum(int(f.getlength(t)) for t, f, _ in runs)
    im = Image.new("RGBA", (wsum + pad * 2, asc + dsc + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = pad
    for t, f, c in runs:
        d.text((x, pad + asc), t, font=f, fill=c, anchor="ls"); x += int(f.getlength(t))
    return im
def caps(txt, sz=26, wt=600, color=INK, track=0.14):
    f = sans(sz, wt); asc, dsc = f.getmetrics()
    widths = [f.getlength(c) for c in txt]; tr = sz * track
    im = Image.new("RGBA", (int(sum(widths) + tr * len(txt)) + 8, asc + dsc + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 4
    for c, cw in zip(txt, widths): d.text((x, 4 + asc), c, font=f, fill=color, anchor="ls"); x += cw + tr
    return im

def alpha(img, a):
    if a >= 0.999: return img
    im = img.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * a))); return im

def paste_clip(fr, img, x, y, clip):
    """paste img at (x,y) but only inside clip box (x0,y0,x1,y1)"""
    x0, y0, x1, y1 = clip
    ix0, iy0 = max(x, x0), max(y, y0); ix1, iy1 = min(x + img.width, x1), min(y + img.height, y1)
    if ix1 <= ix0 or iy1 <= iy0: return
    fr.alpha_composite(img.crop((ix0 - x, iy0 - y, ix1 - x, iy1 - y)), (int(ix0), int(iy0)))

def reveal(fr, img, x, y, g, t_in, t_out=None, dur=0.7, align="l", out_dur=0.45):
    """masked line reveal: slides up from below its own baseline box; exits upward."""
    if g < t_in: return
    if align == "c": x = (W - img.width) // 2
    if align == "r": x = x - img.width
    h = img.height; dy = (1 - eo((g - t_in) / dur)) * h * 1.05
    if t_out is not None and g >= t_out:
        p = eio((g - t_out) / out_dur)
        if p >= 1: return
        dy = -p * h * 1.05
    paste_clip(fr, img, x, int(y + dy), (0, y, W, y + h))

def hline(fr, x0, x1, y, g, t_in, dur=0.8, width=2, color=RULE, t_out=None, static=False):
    if g < t_in and not static: return
    p = 1.0 if static else eo((g - t_in) / dur); a = 1.0
    if t_out is not None and g >= t_out: a = 1 - clamp((g - t_out) / 0.35)
    if a <= 0: return
    d = ImageDraw.Draw(fr)
    c = color + (int(255 * a),)
    d.line([(x0, y), (x0 + (x1 - x0) * p, y)], fill=c, width=width)

def fade(g, t_in, dur=0.5, t_out=None, out_dur=0.35):
    a = eo((g - t_in) / dur) if g >= t_in else 0
    if t_out is not None and g >= t_out: a *= 1 - clamp((g - t_out) / out_dur)
    return a

# ---------------------------------------------------------------- paper
rng = np.random.default_rng(3)
noise = rng.normal(0, 1, (H, W)).astype(np.float32)
from scipy.ndimage import gaussian_filter
fib = gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), (0.6, 6)) * 3
base = np.array(PAPER, np.float32)[None, None, :] + (noise * 2.2 + fib)[..., None]
yy, xx = np.mgrid[0:H, 0:W]
vig = 1 - 0.05 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
BG = Image.fromarray(np.clip(base * vig[..., None], 0, 255).astype(np.uint8)).convert("RGBA")

# ---------------------------------------------------------------- footage frames
PH_X, PH_Y, PH_W, PH_H = ML, 360, MR - ML, 540
SHOTS = {"ride": ("40886", 0.8, 0.55), "tire": ("40887", 1.0, 0.45), "walk": ("44337", 14.5, 0.45)}
SHOT_FILES = {}
def prep(name, dur):
    clip, tin, cx = SHOTS[name]; out = O + f"shot_{name}.mp4"
    PW, PHh = int(PH_W * 1.18), int(PH_H * 1.18)  # oversize for ken-burns
    ar = PW / PHh
    vf = (f"crop=ih*{ar:.4f}:ih:(iw-ih*{ar:.4f})*{cx}:0,scale={PW}:{PHh}:flags=lanczos,fps={FPS},"
          "eq=contrast=1.06:saturation=0.82:gamma=1.02,colorbalance=rs=0.04:bs=-0.03:rh=0.02,unsharp=5:5:0.5")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(tin), "-i", D + "stock/" + clip + ".mp4", "-t", str(dur + 0.5),
                    "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out], check=True)
    SHOT_FILES[name] = (out, PW, PHh)
class Reader:
    def __init__(self, name):
        p, self.w, self.h = SHOT_FILES[name]
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.n, self.last = 0, None
    def frame(self, idx):
        while self.n <= idx:
            b = self.p.stdout.read(self.w * self.h * 3)
            if len(b) < self.w * self.h * 3: break
            self.last = Image.frombytes("RGB", (self.w, self.h), b); self.n += 1
        return self.last
_readers = {}
def shot_frame(name, t):
    p, pw, ph = SHOT_FILES[name]; idx = max(0, int(t * FPS))
    if PREVIEW:
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{idx / FPS:.3f}", "-i", p, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        return Image.frombytes("RGB", (pw, ph), b) if len(b) == pw * ph * 3 else Image.new("RGB", (pw, ph))
    if name not in _readers: _readers[name] = Reader(name)
    return _readers[name].frame(idx)

def photo(fr, name, g, t_in, t_freeze=None, t_close=None, gray_at=None, from_top=True, t_hide=None):
    if g < t_in or (t_hide is not None and g >= t_hide): return
    t = g - t_in
    if t_freeze is not None and g > t_freeze: t = t_freeze - t_in
    im = shot_frame(name, t)
    if gray_at is not None and g >= gray_at:
        k = eo((g - gray_at) / 0.5); im = Image.blend(im, ImageOps.grayscale(im).convert("RGB"), k)
    # ken burns: 1.18x oversize -> scale down to ~1.0 over time
    z = 1.0 + 0.12 * (1 - eo((g - t_in) / 2.4))
    if t_freeze is not None and g > t_freeze: z -= 0.06 * eo((g - t_freeze) / 1.2)  # push in on freeze
    cw, ch = PH_W * z, PH_H * z
    sx, sy = im.width / (PH_W * 1.18), im.height / (PH_H * 1.18)
    bw, bh = cw * sx, ch * sy
    box = ((im.width - bw) / 2, (im.height - bh) / 2, (im.width + bw) / 2, (im.height + bh) / 2)
    tile = im.resize((PH_W, PH_H), Image.BILINEAR, box=box).convert("RGBA")
    p = eo((g - t_in) / 0.75)
    vis = int(PH_H * p)
    if t_close is not None and g >= t_close:
        vis = int(PH_H * (1 - eio((g - t_close) / 0.5)))
    if vis <= 0: return
    if from_top: paste_clip(fr, tile, PH_X, PH_Y, (PH_X, PH_Y, PH_X + PH_W, PH_Y + vis))
    else: paste_clip(fr, tile, PH_X, PH_Y, (PH_X, PH_Y + PH_H - vis, PH_X + PH_W, PH_Y + PH_H))

# ---------------------------------------------------------------- products
def load(p, w_, h_):
    im = Image.open(p).convert("RGBA"); s = min(w_ / im.width, h_ / im.height)
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
P = {"kom": load(D + "apx/img/komred_cut.png", 420, 420), "tpu": load(D + "apx/img/tpu_cut.png", 400, 340),
     "lev": load(D + "apx/img/levers_cut.png", 520, 240)}
_shc = {}
def soft_shadow(img, key):
    k = (key, img.size)
    if k not in _shc:
        a = img.split()[3].point(lambda v: int(v * 0.28)); pad = 40
        s = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
        m = Image.new("L", s.size, 0); m.paste(a, (pad, pad)); s.putalpha(m.filter(ImageFilter.GaussianBlur(16)))
        _shc[k] = (s, pad)
    return _shc[k]
def put(fr, key, cx, cy, s=1.0, a=1.0, rot=0):
    if a <= 0.01 or s <= 0.01: return
    im = P[key]
    if s != 1.0: im = im.resize((int(im.width * s), int(im.height * s)), Image.BICUBIC)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    sh, pad = soft_shadow(im, key)
    fr.alpha_composite(alpha(sh, a), (int(cx - im.width / 2 - pad + 8), int(cy - im.height / 2 - pad + 22)))
    fr.alpha_composite(alpha(im, a), (int(cx - im.width / 2), int(cy - im.height / 2)))

# ---------------------------------------------------------------- timeline
T1 = 0.0
T2 = w(3) - 0.12                      # One flat.
TF = w(4) + 0.05                      # freeze on "flat"
T3 = w(5) - 0.18                      # Most riders walk it out.
T4 = w(10) - 0.15                     # You don't have to.
T5 = w(14) - 0.3                      # The Trail Flat Fix Kit.
TP, TT, TL = w(19) - 0.06, w(20) - 0.06, w(21) - 0.06   # Plug. Tube. Levers.
T7 = w(22) - 0.18                     # Tubeless or tubes,
T7b = w(25) - 0.1                     # you're covered.
T8 = w(27) - 0.2                      # price
T9 = w(29) - 0.2                      # apxbike.com
TC = words[-3]["e"] - 0.05 if LOOP else None   # loop: end card clears on "before you're"
for name, a, b in [("ride", T1, T2), ("tire", T2, T3), ("walk", T3, T4 + 0.6)]: prep(name, b - a + 0.5)

# pre-typeset lines
HS = 132
L = {}
L["six"] = line_img([("Six miles out.", serif(HS), INK)])
L["one"] = line_img([("One ", serif(HS), INK), ("flat.", serif(HS, True), RED)])
L["most"] = line_img([("Most riders", serif(HS), INK)])
L["walk"] = line_img([("walk it out.", serif(HS, True), INK)])
L["you"] = line_img([("You don’t", serif(210), INK)])
L["have"] = line_img([("have to.", serif(210, True), RED)])
L["kit1"] = line_img([("The Trail", serif(124), INK)])
L["kit2"] = line_img([("Flat Fix ", serif(124), INK), ("Kit.", serif(124, True), RED)])
L["tl1"] = line_img([("Tubeless", serif(190), INK)])
L["tl2"] = line_img([("or tubes,", serif(190, True), INK)])
L["cov"] = line_img([("you’re covered.", serif(110, True), RED)])
L["save"] = line_img([("All three pieces. Save $4.98 vs. buying separately.", sans(30, 450), GRAY)])
L["url"] = line_img([("apxbike.com", serif(120, True), INK)])
L["shop"] = caps("SHOP THE TRAIL FLAT FIX KIT  →", 28, 650, INK)
L["brand"] = caps("APX BIKE", 120, 800, INK, track=0.08)
L["tag"] = line_img([("Fix the flat. Finish the ride.", serif(64), GRAY)])
CAP = {k: caps(v, 24, 600, GRAY) for k, v in {"f1": "FIG. 1 — SINGLETRACK, MILE SIX", "f2": "FIG. 2 — REAR TIRE, 0 PSI",
                                                "f3": "FIG. 3 — THE LONG WAY BACK"}.items()}
SEC = {k: (caps(n, 26, 700, RED), caps(t, 26, 700, INK)) for k, n, t in
       [("s1", "01", "THE PROBLEM"), ("s2", "02", "THE KIT"), ("s3", "03", "THE PRICE"), ("s4", "04", "WHERE")]}
LAB = {k: (caps(n, 22, 700, RED), caps(t, 22, 650, INK)) for k, n, t in
       [("kom", "01", "PLUG TOOL"), ("tpu", "02", "TPU SPARE TUBE"), ("lev", "03", "TIRE LEVERS ×3")]}
SPEC = {"kom": line_img([("Seals tubeless punctures on the trail.", sans(28, 450), GRAY)]),
        "tpu": line_img([("A light backup for any tire.", sans(28, 450), GRAY)]),
        "lev": line_img([("Get the tire off and on, fast.", sans(28, 450), GRAY)])}
ITEM = {"kom": line_img([("Plug.", serif(124), INK)]), "tpu": line_img([("Tube.", serif(124), INK)]),
        "lev": line_img([("Levers.", serif(124, True), RED)])}
MAST_L = caps("APX", 30, 800, INK, 0.2); MAST_R = caps("TRAIL JOURNAL — Nº 01", 22, 600, INK)
FOOT_L = caps("APXBIKE.COM", 20, 600, GRAY);

def section(fr, key, g, t_in, t_out=None):
    n, t = SEC[key]
    reveal(fr, n, ML, 292, g, t_in, t_out, 0.6)
    reveal(fr, t, ML + n.width + 14, 292, g, t_in + 0.05, t_out, 0.6)

def page_num(fr, g):
    k = sum(1 for t in (T1, T5, T8, T9) if g >= t)
    if LOOP and g >= TC + 0.25: k = 1
    im = caps(f"{k:02d} / 04", 20, 600, GRAY); fr.alpha_composite(im, (MR - im.width, 1752))

SW = [(TP, "kom"), (TT, "tpu"), (TL, "lev")]
def active(g):
    a = None
    for t, k in SW:
        if g >= t: a = k
    return a
def hl_at(k, g, lo=0.22):
    if g < TP: return 1.0
    if g >= T7:
        start = 1.0 if k == "lev" else lo
        return start + (1.0 - start) * eo((g - T7) / 0.4)
    i = max(j for j, (t, _) in enumerate(SW) if g >= t)
    ts, act = SW[i]; prev = SW[i - 1][1] if i > 0 else None
    target = 1.0 if k == act else lo
    pv = 1.0 if (prev is None or k == prev) else lo
    return pv + (target - pv) * eo((g - ts) / 0.35)

def kit_state(g):
    """positions/scales/alphas of the 3 products across the kit scenes (interpolated motion)."""
    lay_spread = {"kom": (330, 905, 1.0), "tpu": (770, 880, 1.0), "lev": (560, 1130, 1.0)}
    lay_row = {"kom": (250, 470, 0.5), "tpu": (540, 470, 0.55), "lev": (830, 470, 0.5)}
    lay_price = {"kom": (250, 1090, 0.42), "tpu": (540, 1090, 0.46), "lev": (830, 1100, 0.42)}
    out = {}
    for i, k in enumerate(("kom", "tpu", "lev")):
        tin = T5 + 0.25 + 0.14 * i
        x, y, s = lay_spread[k]
        a = fade(g, tin, 0.6); dy = (1 - eo((g - tin) / 0.9)) * 90
        if g >= T7:
            p = eio((g - T7) / 0.7); x2, y2, s2 = lay_row[k]
            x, y, s = x + (x2 - x) * p, y + (y2 - y) * p, s + (s2 - s) * p
        if g >= T8:
            # fade out up in the top row, then rise into the price row (never cross the price figure)
            po = clamp((g - T8) / 0.25)
            if po < 1:
                x, y, s = lay_row[k]; y -= 30 * eo(po); a *= 1 - po
            else:
                tin2 = T8 + 0.75 + 0.08 * i; pi = eo((g - tin2) / 0.6)
                x, y, s = lay_price[k]; y += 60 * (1 - pi); a *= clamp((g - tin2) / 0.4)
        if g >= T9: a *= 1 - clamp((g - T9) / 0.35)
        hl = hl_at(k, g)
        if TP <= g < T7 and k == active(g): s *= 1.0 + 0.06 * eo((g - {"kom": TP, "tpu": TT, "lev": TL}[k]) / 0.35)
        out[k] = (x, y + dy, s, a * hl)
    return out

def render(g):
    fr = BG.copy()
    # masthead + footer (decorative)
    fr.alpha_composite(MAST_L, (ML, 150)); fr.alpha_composite(MAST_R, (MR - MAST_R.width, 156))
    hline(fr, ML, MR, 205, g, 0.0, 1.0, static=LOOP)
    hline(fr, ML, MR, 1730, g, 0.1, 1.0, static=LOOP)
    fr.alpha_composite(FOOT_L, (ML, 1752)); page_num(fr, g)

    # ---- 01 THE PROBLEM
    section(fr, "s1", g, 0.05, T5 - 0.2)
    photo(fr, "ride", g, T1, t_hide=T2 + 0.8)
    photo(fr, "tire", g, T2, t_freeze=TF, gray_at=TF, t_hide=T3 + 0.8)
    photo(fr, "walk", g, T3, t_close=T4)
    if g < T4 + 0.5:
        cap = CAP["f1"] if g < T2 else (CAP["f2"] if g < T3 else CAP["f3"])
        ct = T1 + 0.4 if g < T2 else (T2 + 0.2 if g < T3 else T3 + 0.2)
        reveal(fr, cap, MR, PH_Y + PH_H + 16, g, ct, T4, 0.5, align="r")
    HY = PH_Y + PH_H + 74
    reveal(fr, L["six"], ML - 6, HY, g, 0.12, T2 - 0.05)
    reveal(fr, L["one"], ML - 6, HY, g, T2 + 0.1, T3 - 0.05)
    reveal(fr, L["most"], ML - 6, HY, g, T3 + 0.08, T4 - 0.1)
    reveal(fr, L["walk"], ML - 6, HY + 140, g, T3 + 0.18, T4 - 0.05)
    # You don't have to.
    reveal(fr, L["you"], 0, 640, g, T4 + 0.25, T5 - 0.15, 0.8, align="c")
    reveal(fr, L["have"], 0, 640 + 220, g, T4 + 0.42, T5 - 0.1, 0.8, align="c")
    hline(fr, 390, 690, 1150, g, T4 + 0.6, 0.6, t_out=T5 - 0.1)

    # ---- 02 THE KIT
    section(fr, "s2", g, T5 + 0.1, T8 - 0.2)
    reveal(fr, L["kit1"], ML - 6, 350, g, T5 + 0.05, TP - 0.42, out_dur=0.35)
    reveal(fr, L["kit2"], ML - 6, 350 + 118, g, T5 + 0.15, TP - 0.38, out_dur=0.35)
    st = kit_state(g)
    for k in ("lev", "kom", "tpu"):
        x, y, s, a = st[k]; put(fr, k, x, y, s, a, rot={"kom": 4, "tpu": -3, "lev": -8}[k])
    # labels with hairline leaders (spread layout only)
    if T5 <= g < T7 + 0.4:
        lab_pos = {"kom": (ML, 650), "tpu": (590, 650), "lev": (ML, 1250 - 40)}
        for i, k in enumerate(("kom", "tpu", "lev")):
            n, t = LAB[k]; x, y = lab_pos[k]; tin = T5 + 0.55 + 0.14 * i
            act_a = hl_at(k, g, 0.3) if g < T7 else 1 - clamp((g - T7) / 0.3)
            tmp = Image.new("RGBA", (W, 60), (0, 0, 0, 0))
            reveal(tmp, n, 0, 8, g, tin, None, 0.6); reveal(tmp, t, n.width + 10, 8, g, tin + 0.04, None, 0.6)
            fr.alpha_composite(alpha(tmp, act_a), (x, y - 8))
            if act_a > 0.5: hline(fr, x, x + 380, y + 46, g, tin + 0.1, 0.7, 2, (17, 17, 17), T7)
    # spec line for the active item
    for k, ts, te in (("kom", TP, TT), ("tpu", TT, TL), ("lev", TL, T7)):
        reveal(fr, ITEM[k], ML - 6, 350, g, ts + 0.02, te - 0.2, 0.5, out_dur=0.2)
        reveal(fr, SPEC[k], ML, 350 + 168, g, ts + 0.08, te - 0.2, 0.5, out_dur=0.2)
    # Tubeless or tubes, you're covered.
    reveal(fr, L["tl1"], 0, 640, g, T7 + 0.35, T8 - 0.1, 0.8, align="c")
    reveal(fr, L["tl2"], 0, 640 + 190, g, T7 + 0.5, T8 - 0.05, 0.8, align="c")
    reveal(fr, L["cov"], 0, 1090, g, T7b, T8, 0.7, align="c")

    # ---- 03 THE PRICE
    section(fr, "s3", g, T8 + 0.1, T9 - 0.2)
    if T8 <= g < T9 + 0.5:
        p = eo((g - T8 - 0.15) / 0.9)
        val = 41.99 * p
        txt = f"${val:0.2f}" if p < 0.999 else "$41.99"
        pr = line_img([(txt, serif(300), INK)])
        reveal(fr, pr, 0, 520, g, T8 + 0.1, T9 - 0.1, 0.6, align="c")
        hline(fr, ML, MR, 900, g, T8 + 0.4, 0.8, t_out=T9 - 0.1)
        reveal(fr, L["save"], 0, 930, g, T8 + 0.55, T9 - 0.1, 0.6, align="c")

    # ---- 04 WHERE
    X = (lambda i: TC + 0.04 * i) if LOOP else (lambda i: None); OD = 0.3
    section(fr, "s4", g, T9 + 0.15, X(0))
    reveal(fr, L["brand"], 0, 520, g, T9 + 0.2, X(0), 0.8, align="c", out_dur=OD)
    reveal(fr, L["url"], 0, 700, g, T9 + 0.4, X(1), 0.8, align="c", out_dur=OD)
    hline(fr, 300, 780, 870, g, T9 + 0.7, 0.8, 3, RED, t_out=X(2))
    reveal(fr, L["shop"], 0, 905, g, T9 + 0.85, X(3), 0.6, align="c", out_dur=OD)
    reveal(fr, L["tag"], 0, 1080, g, T9 + 1.1, X(4), 0.7, align="c", out_dur=OD)
    return fr.convert("RGB")

if PREVIEW:
    for tt in PREVIEW: render(tt).save(O + f"prev_{tt:05.2f}.jpg", quality=90)
    sys.exit(0)
json.dump({"T": [T1, T2, TF, T3, T4, T5, TP, TT, TL, T7, T7b, T8, T9], "T_END": T_END, "TC": TC}, open(O + f"timeline{SUF}.json", "w"))
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", O + f"video_noaudio{SUF}.mp4"], stdin=subprocess.PIPE)
for n in range(NF):
    ff.stdin.write(render(n / FPS).tobytes())
    if n % 120 == 0: print(f"frame {n}/{NF}", flush=True)
ff.stdin.close(); ff.wait(); print("done", NF)
