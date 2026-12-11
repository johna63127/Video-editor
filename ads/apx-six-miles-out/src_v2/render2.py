"""APX BIKE 'Six Miles Out' v2: real trail footage (Mixkit Free License) + product cutouts + captions.
1080x1920 30fps; key content kept inside Meta Reels ad safe zone (14% top / 35% bottom / 6% sides)."""
import json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

D = "/tmp/claude-0/s/486157436847/scratchpad/"
O = D + "apx2/"
STOCK = D + "stock/"
W, H, FPS = 1080, 1920, 30
ANTON = D + "apx/fonts/Anton-Regular.ttf"
RED = (228, 30, 37); WHITE = (255, 255, 255); BLACK = (0, 0, 0)

lines = {l["id"]: l for l in json.load(open(O + "lines.json"))}
LORDER = [l["id"] for l in json.load(open(O + "lines.json"))]
words = json.load(open(O + "words.json"))
T_END = lines["cta"]["end"] + 0.8
NF = int(math.ceil(T_END * FPS))
PREVIEW = [float(x) for x in sys.argv[1:]]

def L(i): return lines[i]["start"]
def wt(lid, w, default=None):
    """time of the first spoken word matching w inside line lid"""
    a, b = lines[lid]["start"] - 0.05, lines[lid]["end"] + 0.05
    for x in words:
        ww = re.sub(r"[^a-z0-9$']", "", x["w"].lower())
        if a <= x["t"] <= b and (ww == w or (w == "$" and ww.startswith("$")) or ww == w + "'t" or ww.replace("'", "") == w):
            return x["t"]
    return default if default is not None else lines[lid]["start"]

def font(sz): return ImageFont.truetype(ANTON, sz)
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def pop(t, d=0.15):
    if t < 0: return None
    if t < 0.08: return 0.75 + 0.32 * ease_out(t / 0.08)
    if t < d: return 1.07 - 0.07 * ease_out((t - 0.08) / (d - 0.08))
    return 1.0

# ---------------------------------------------------------------- footage
# id -> (clip, in-point s, crop center 0..1, speed, blurred background?)
SHOTS = {
    "hook":   ("40886", 0.6, 0.60, 1.0, False),
    "tire":   ("40887", 1.2, 0.42, 0.8, False),
    "lonely": ("44319", 9.6, 0.50, 1.0, False),
    "walk":   ("44337", 14.5, 0.46, 1.0, False),
    "pump":   ("44331", 7.5, 0.58, 1.0, False),
    "hole":   ("44337", 3.2, 0.58, 0.8, False),
    "bg1":    ("40886", 4.0, 0.5, 0.6, True),
    "bg2":    ("44320", 5.5, 0.5, 0.6, True),
    "bg3":    ("44629", 0.5, 0.5, 0.6, True),
    "jump":   ("44330", 0.0, 0.28, 1.0, False),
    "ride":   ("44332", 3.4, 0.52, 1.0, False),
}
def prep_shot(name, dur):
    clip, tin, cx, speed, blur = SHOTS[name]
    out = O + f"shot_{name}.mp4"
    vf = (f"setpts=PTS/{speed},crop=ih*9/16:ih:(iw-ih*9/16)*{cx}:0,scale=1080:1920:flags=lanczos,fps=30,"
          "eq=contrast=1.08:saturation=1.2:brightness=0.005,unsharp=5:5:0.7")
    vf += ",gblur=sigma=26,eq=brightness=-0.08:saturation=1.05:contrast=0.92" if blur else ",vignette=PI/4.5"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(tin), "-i", STOCK + clip + ".mp4", "-t", str(dur * speed + 0.6),
                    "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", out], check=True)
    return out

class Reader:
    def __init__(self, path):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE)
        self.n = 0; self.last = None
    def frame(self, idx):
        while self.n <= idx:
            b = self.p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            self.last = Image.frombytes("RGB", (W, H), b); self.n += 1
        return self.last

def seek_frame(path, idx):  # for stills preview
    t = idx / FPS
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (W, H), b) if len(b) == W * H * 3 else Image.new("RGB", (W, H))

# ---------------------------------------------------------------- graphics helpers
_sh = {}
def shadow_of(img, key, blur=18, op=0.55):
    k = (key, img.size)
    if k not in _sh:
        a = img.split()[3].point(lambda v: int(v * op)); pad = blur * 3
        s = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
        sa = Image.new("L", s.size, 0); sa.paste(a, (pad, pad)); s.putalpha(sa.filter(ImageFilter.GaussianBlur(blur)))
        _sh[k] = (s, pad)
    return _sh[k]
def place(fr, img, cx, cy, scale=1.0, rot=0.0, shadow=True, key=None):
    if scale is None or scale <= 0: return
    im = img
    if scale != 1.0: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if shadow:
        s, pad = shadow_of(im, key or id(img))
        fr.alpha_composite(s, (int(cx - im.width / 2 - pad + 10), int(cy - im.height / 2 - pad + 18)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def text_img(txt, size, fill=WHITE, stroke=BLACK, sw=0, pad=20):
    f = font(size); l, t, r, b = f.getbbox(txt, stroke_width=sw)
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return im
def headline(rows, size=150):
    sw = max(6, size // 15); out_rows = []
    for row in rows:
        parts = []
        for wd, boxed in row:
            ti = text_img(wd, size, WHITE, BLACK, sw, pad=18 + sw)
            if boxed:
                bx = Image.new("RGBA", ti.size, (0, 0, 0, 0))
                ImageDraw.Draw(bx).rounded_rectangle((sw, sw + 6, ti.width - sw, ti.height - sw - 6), radius=14, fill=RED, outline=BLACK, width=sw)
                bx.alpha_composite(ti); ti = bx
            parts.append(ti)
        gap = size // 6; rw = sum(p.width for p in parts) + gap * (len(parts) - 1); rh = max(p.height for p in parts)
        ri = Image.new("RGBA", (rw, rh), (0, 0, 0, 0)); x = 0
        for p in parts: ri.alpha_composite(p, (x, (rh - p.height) // 2)); x += p.width + gap
        out_rows.append(ri)
    tw = max(r.width for r in out_rows); th = sum(r.height for r in out_rows) - 30 * (len(out_rows) - 1)
    out = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); y = 0
    for r in out_rows: out.alpha_composite(r, ((tw - r.width) // 2, y)); y += r.height - 30
    return out
def pixel_reveal(img, p):
    p = min(max(p, 0), 1); blk = int(max(1, 56 * (1 - p) ** 2))
    if blk <= 1: return img
    return img.resize((max(1, img.width // blk), max(1, img.height // blk)), Image.NEAREST).resize(img.size, Image.NEAREST)
def tag(txt, size=62, bg=RED, fg=WHITE, rot=0):
    ti = text_img(txt, size, fg, BLACK, 4 if fg == WHITE else 0, pad=0)
    im = Image.new("RGBA", (ti.width + 70, ti.height + 44), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((3, 3, im.width - 4, im.height - 4), radius=16, fill=bg, outline=BLACK, width=6)
    im.alpha_composite(ti, (35, 22))
    return im.rotate(rot, Image.BICUBIC, expand=True) if rot else im
def fit(img, w=None, h=None):
    s = min((w or 1e9) / img.width, (h or 1e9) / img.height)
    return img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
def price_tag(txt="$41.99"):
    S = 2; ti = text_img(txt, 170 * S, WHITE, BLACK, 8 * S, pad=0)
    w, h = ti.width + 190 * S, ti.height + 90 * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(0, h / 2), (70 * S, 0), (w, 0), (w, h), (70 * S, h)], fill=RED)
    d.line([(0, h / 2), (70 * S, 0), (w - 4, 0), (w - 4, h - 4), (70 * S, h - 4), (0, h / 2)], fill=BLACK, width=9 * S)
    d.ellipse((48 * S, h / 2 - 20 * S, 88 * S, h / 2 + 20 * S), fill=(240, 240, 240), outline=BLACK, width=6 * S)
    im.alpha_composite(ti, (130 * S, 45 * S)); return im.resize((w // S, h // S), Image.LANCZOS)
def glow(sz=900, op=0.33):
    yy, xx = np.mgrid[0:sz, 0:sz]; r = np.sqrt((xx - sz / 2) ** 2 + (yy - sz / 2) ** 2) / (sz / 2)
    a = (np.clip(1 - r, 0, 1) ** 1.8 * 255 * op).astype(np.uint8)
    im = Image.new("RGBA", (sz, sz), (255, 245, 225, 0)); im.putalpha(Image.fromarray(a)); return im

A = {}
A["kom"] = fit(Image.open(D + "apx/img/komred_cut.png"), 600, 600)
A["tpu"] = fit(Image.open(D + "apx/img/tpu_cut.png"), 640, 560)
A["lev"] = fit(Image.open(D + "apx/img/levers_cut.png"), 660, 320)
A["price"] = price_tag()
A["glow"] = glow()
A["h_flat"] = headline([[("FLAT.", True)]], size=230)
A["h_shame"] = headline([[("THE", False), ("WALK", False)], [("OF", False), ("SHAME", True)]], size=118)
A["h_kit"] = headline([[("TRAIL", False), ("FLAT", False)], [("FIX", False), ("KIT", True)]], size=160)
A["logo"] = headline([[("APX", True), ("BIKE", False)]], size=210)
A["t_miles"] = tag("6 MILES FROM THE CAR", 64)
A["t_plug"] = tag("TUBELESS PLUG TOOL", 72)
A["t_tpu"] = tag("LIGHT TPU SPARE TUBE", 72)
A["t_lev"] = tag("TIRE LEVERS  x3", 72)
A["t_both"] = tag("WORKS TUBELESS OR TUBES", 60, bg=WHITE, fg=BLACK)
A["t_save"] = text_img("Save $4.98 vs. buying separately", 54, WHITE, BLACK, 6)
A["url"] = text_img("APXBIKE.COM", 140, WHITE, BLACK, 10)
A["shop"] = tag("SHOP THE KIT  →", 66)
A["stamp"] = tag("DON'T WALK IT OUT", 96, rot=-6)
A["kitline"] = text_img("Trail Flat Fix Kit  •  $41.99", 68, WHITE, BLACK, 7)
A["chip"] = tag("APX BIKE", 40)

# ---------------------------------------------------------------- scenes
VY = 640
# (start, shot or None, overlay fn, flash strength)
def ov_none(fr, t, g): pass
def ov_hook(fr, t, g):
    place(fr, A["t_miles"], 540, 430, pop(t - 0.25), key="miles")
T_FLAT = wt("hook", "flat")
def ov_tire(fr, t, g):
    if g >= T_FLAT - 0.04:
        place(fr, A["h_flat"], 540, 700, (pop(g - T_FLAT + 0.04) or 0) * 1.0, rot=-4, key="hflat")
def ov_walk(fr, t, g):
    place(fr, A["h_shame"], 540, 420, pop(t), key="shame")
def kit(fr, g0, scale, cy, st=(0, 0.22, 0.38)):
    place(fr, A["glow"], 540, cy + 40, 1.25 * scale / 0.8, shadow=False)
    place(fr, A["kom"], 300, cy - 10, (pop(g0 - st[0]) or 0) * scale * 0.85, rot=6, key="kom")
    place(fr, A["tpu"], 800, cy - 40, (pop(g0 - st[1]) or 0) * scale * 0.78, rot=-4, key="tpu")
    place(fr, A["lev"], 560, cy + 260 * scale, (pop(g0 - st[2]) or 0) * scale * 0.8, rot=-10, key="lev")
def ov_reveal(fr, t, g):
    st = (0, wt("reveal", "carry") - L("reveal"), wt("reveal", "this") - L("reveal"))
    kit(fr, t, 1.0, VY - 10, st)
T_KIT = wt("reveal", "the", L("reveal") + 1.0)
def ov_hkit(fr, t, g):
    place(fr, pixel_reveal(A["h_kit"], t / 0.3), 540, 500, 1.0, shadow=t > 0.3, key="hkit")
    kit(fr, 10, 0.62, 860)
def single(fr, t, img, key, tg, rot):
    place(fr, A["glow"], 540, VY + 60, 1.3, shadow=False)
    place(fr, img, 540, VY + 60, (pop(t) or 0) * (1.0 + 0.06 * t) * 1.1, rot=rot, key=key)
    place(fr, A[tg], 540, 360, pop(t - 0.08), key=tg)
def ov_plug(fr, t, g): single(fr, t, A["kom"], "kom", "t_plug", 4)
def ov_tube(fr, t, g): single(fr, t, A["tpu"], "tpu", "t_tpu", -3)
def ov_lev(fr, t, g):
    place(fr, A["glow"], 540, VY + 60, 1.3, shadow=False)
    for i, (dx, dy, r) in enumerate([(-30, -70, 18), (0, 0, 0), (30, 70, -18)]):
        place(fr, A["lev"], 540 + dx, VY + 60 + dy, (pop(t - 0.12 * i) or 0) * 1.05, rot=r, key="lev")
    place(fr, A["t_lev"], 540, 360, pop(t - 0.08), key="t_lev")
T_PRICE = wt("price", "$", wt("price", "forty", L("price") + 0.5))
def ov_price(fr, t, g):
    kit(fr, 10, 0.72, VY - 40)
    place(fr, A["t_both"], 540, 335, pop(t), key="both")
    if g >= T_PRICE - 0.05:
        s = 1.7 - 0.7 * ease_out((g - T_PRICE + 0.05) / 0.13)
        place(fr, A["price"], 690, 830, s * 0.8, rot=-8, key="price")
        place(fr, A["t_save"], 540, 1020, pop(g - T_PRICE - 0.2), key="save", shadow=False)
def ov_logo(fr, t, g):
    place(fr, pixel_reveal(A["logo"], t / 0.3), 540, 560, 1.0, shadow=t > 0.3, key="logo")
    place(fr, A["url"], 540, 790, pop(t - 0.15), key="url")
    place(fr, A["shop"], 540, 980, pop(t - 0.3), key="shop")
T_OUT = wt("cta", "out", L("cta") + 0.6)
def ov_cta(fr, t, g):
    ts = T_OUT + 0.15
    if g >= ts:
        place(fr, A["stamp"], 540, 600, 1.5 - 0.5 * ease_out((g - ts) / 0.12), key="stamp")
        place(fr, A["kitline"], 540, 800, pop(g - ts - 0.15), key="kitline", shadow=False)
        place(fr, A["shop"], 540, 980, pop(g - ts - 0.25), key="shop")

T_TIRE = wt("hook", "your", L("hook") + 0.9)
SC = [
    (0.0, "hook", ov_hook, 0),
    (T_TIRE - 0.05, "tire", ov_tire, 0.35),
    (L("hook2"), "lonely", ov_none, 0.35),
    (L("walk"), "walk", ov_walk, 0.35),
    (L("pump"), "pump", ov_none, 0.35),
    (L("hole"), "hole", ov_none, 0.35),
    (L("reveal"), "bg1", ov_reveal, 0.6),
    (T_KIT - 0.05, "bg1", ov_hkit, 0.5),
    (L("plug"), "bg2", ov_plug, 0.6),
    (L("tube"), "bg3", ov_tube, 0.6),
    (L("levers"), "bg2", ov_lev, 0.6),
    (L("price"), "bg1", ov_price, 0.6),
    (L("url"), "jump", ov_logo, 0.6),
    (L("cta"), "ride", ov_cta, 0.5),
]
STARTS = [s[0] for s in SC]
def scene_dur(i): return (STARTS[i + 1] if i + 1 < len(SC) else T_END) - STARTS[i]

# freeze + punch on "flat", punch-in on "hole"
T_HOLE = wt("hole", "hole", L("hole") + 0.9)
T_CANT = wt("hole", "can", L("hole") + 0.5)
def post_fx(img, g, k):
    name = SC[k][1]
    z, shake = 1.0, (0, 0)
    if name == "hook": z = 1.0 + 0.05 * (g / max(0.1, scene_dur(0)))
    if name == "tire" and g >= T_FLAT - 0.04:
        dt = g - T_FLAT + 0.04
        z = 1.12 + 0.04 * min(dt, 1.0)
        if dt < 0.22: shake = (int(14 * math.sin(dt * 95)), int(10 * math.cos(dt * 83)))
        img = ImageEnhance.Color(img).enhance(0.35)
    if name == "hole":
        z = 1.0 + 0.10 * ease_out((g - STARTS[k]) / 1.5)
        if g >= T_CANT - 0.04: z += 0.12 * ease_out((g - T_CANT + 0.04) / 0.1)
        if T_CANT - 0.04 <= g < T_CANT + 0.18: shake = (int(10 * math.sin(g * 90)), int(8 * math.cos(g * 70)))
    if name in ("walk", "lonely"): z = 1.0 + 0.04 * ((g - STARTS[k]) / max(0.1, scene_dur(k)))
    if z != 1.0 or shake != (0, 0):
        cw, ch = W / z, H / z
        box = ((W - cw) / 2 + shake[0], (H - ch) / 2 + shake[1], (W + cw) / 2 + shake[0], (H + ch) / 2 + shake[1])
        img = img.resize((W, H), Image.BILINEAR, box=box)
    return img

# ---------------------------------------------------------------- captions (auto 1-2 word chunks from ASR words)
def disp(w):
    w2 = w.strip()
    if re.fullmatch(r"\$?[\d.,]+", w2) or w2.lower().startswith("apxbike") or w2.upper() == "TPU": return w2.rstrip(",")
    return w2.lower()
CH = []; i = 0
while i < len(words):
    w = words[i]; grp = [w]
    end_punct = re.search(r"[.,?!]$", w["w"])
    if (not end_punct and i + 1 < len(words) and len(w["w"]) + len(words[i + 1]["w"]) <= 12
            and words[i + 1]["t"] - w["t"] < 0.5 and not words[i + 1]["w"].startswith("$") and "apx" not in words[i + 1]["w"].lower()):
        grp.append(words[i + 1]); i += 1
    i += 1
    CH.append((grp[0]["t"] - 0.04, " ".join(disp(x["w"]) for x in grp), grp[-1]["t"]))
CAPS = []
for j, (st, txt, last) in enumerate(CH):
    nxt = CH[j + 1][0] if j + 1 < len(CH) else T_END
    en = nxt if nxt - last < 0.6 else last + 0.42
    CAPS.append((st, en, txt))
_cap = {}
def cap_img(txt):
    if txt not in _cap:
        f = font(108); sw = 10; l, t_, r, b = f.getbbox(txt, stroke_width=sw)
        im = Image.new("RGBA", (r - l + 40, b - t_ + 40), (0, 0, 0, 0)); sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((20 - l, 20 - t_), txt, font=f, fill=(0, 0, 0, 190), stroke_width=sw, stroke_fill=(0, 0, 0, 190))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)), (0, 6))
        ImageDraw.Draw(im).text((20 - l, 20 - t_), txt, font=f, fill=WHITE, stroke_width=sw, stroke_fill=BLACK)
        _cap[txt] = im
    return _cap[txt]
CAP_Y = 1140

# ---------------------------------------------------------------- render
print("prepping shots...", flush=True)
SHOT_FILES = {}
for i, (st, name, fn, fl) in enumerate(SC):
    need = sum(scene_dur(j) for j in range(len(SC)) if SC[j][1] == name) + 0.5
    if name not in SHOT_FILES: SHOT_FILES[name] = prep_shot(name, need)
readers = {}; shot_clock = {}  # each named shot keeps playing from where it left off

def render(g, n=None):
    k = max(i for i, s in enumerate(STARTS) if s <= g + 1e-6)
    st, name, fn, fl = SC[k]
    # local frame index inside this shot (continuous across reuse)
    prior = sum(scene_dur(j) for j in range(k) if SC[j][1] == name)
    lf = int((prior + g - st) * FPS)
    if name == "tire" and g >= T_FLAT - 0.04:  # freeze frame
        lf = int((prior + T_FLAT - 0.04 - st) * FPS)
    if PREVIEW: base = seek_frame(SHOT_FILES[name], lf)
    else:
        if name not in readers: readers[name] = Reader(SHOT_FILES[name])
        base = readers[name].frame(lf)
    base = post_fx(base, g, k)
    fr = base.convert("RGBA")
    fn(fr, g - st, g)
    if k <= 5: place(fr, A["chip"], 65 + A["chip"].width / 2, 300, 1.0, shadow=False)
    for cst, cen, txt in CAPS:
        if cst <= g < cen:
            place(fr, cap_img(txt), 540, CAP_Y, 0.9 + 0.1 * ease_out((g - cst) / 0.07), shadow=False); break
    fi = int(round((g - st) * FPS))
    if 0 <= fi < 4 and fl > 0:
        fr = Image.blend(fr, Image.new("RGBA", fr.size, (255, 255, 255, 255)), fl if fi < 2 else fl * 0.4)
    return fr.convert("RGB")

if PREVIEW:
    for tt in PREVIEW: render(tt).save(O + f"prev_{tt:05.2f}.jpg", quality=88)
    sys.exit(0)
json.dump({"scenes": STARTS, "names": [s[1] for s in SC], "T_END": T_END, "T_FLAT": T_FLAT, "T_CANT": T_CANT,
           "T_PRICE": T_PRICE, "T_OUT": T_OUT, "caps": CAPS}, open(O + "timeline.json", "w"), indent=1)
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                       "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                       O + "video_noaudio.mp4"], stdin=subprocess.PIPE)
for n in range(NF):
    ff.stdin.write(render(n / FPS).tobytes())
    if n % 60 == 0: print(f"frame {n}/{NF}", flush=True)
ff.stdin.close(); ff.wait(); print("done", NF)
