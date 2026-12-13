"""PNG overlays (1920x1080 RGBA) for the 404.carvon MTB jumps video."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os

A = '/tmp/claude-0/s/472687603859/scratchpad/assets/'
G = '/tmp/claude-0/s/472687603859/scratchpad/gfx/'
os.makedirs(G, exist_ok=True)
W, H = 1920, 1080
TEAL = (64, 224, 208, 255)
WHITE = (255, 255, 255, 255)
RED = (255, 72, 72, 255)
ORANGE = (255, 170, 40, 255)
DARK = (10, 14, 18)


def anton(sz): return ImageFont.truetype(A + 'Anton-Regular.ttf', sz)


def mont(sz, wght=800):
    f = ImageFont.truetype(A + 'Montserrat%5Bwght%5D.ttf', sz)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f


def canvas(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def shadow_layer(im, blur=10, alpha=170, off=(0, 4)):
    a = im.split()[3].point(lambda v: min(255, v) * alpha // 255)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, off)
    out.alpha_composite(im)
    return out


def text(d, xy, s, font, fill=WHITE, anchor='la', stroke=0, sfill=(0, 0, 0, 255), spacing=0):
    if spacing:
        x, y = xy
        if anchor[0] == 'm':
            tw = sum(d.textlength(c, font=font) + spacing for c in s) - spacing
            x -= tw / 2
            anchor = 'l' + anchor[1]
        for c in s:
            d.text((x, y), c, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
            x += d.textlength(c, font=font) + spacing
        return
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)


def save(im, name, shadow=True):
    if shadow: im = shadow_layer(im)
    p = G + name + '.png'
    im.save(p)
    return p


# ---------- building blocks ----------
def callout(name, title, sub=None, pos='bl', color=TEAL):
    """lower-third: dark panel, teal bar, Anton title, optional sub."""
    im = canvas(); d = ImageDraw.Draw(im)
    ft = anton(78); fs = mont(34, 700)
    tw = d.textlength(title, font=ft)
    sw = d.textlength(sub, font=fs) if sub else 0
    pw = int(max(tw, sw) + 90)
    ph = 118 + (56 if sub else 0)
    x0 = 90 if pos in ('bl', 'tl') else W - 90 - pw
    y0 = H - 110 - ph if pos in ('bl', 'br') else 90
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], 14, fill=(8, 12, 16, 200))
    d.rounded_rectangle([x0, y0, x0 + 14, y0 + ph], 7, fill=color)
    text(d, (x0 + 46, y0 + 16), title, ft)
    if sub: text(d, (x0 + 48, y0 + 120), sub, fs, fill=color)
    return save(im, name)


def chip(name, s, y=170, color=TEAL, size=64):
    """centered top chip (question hooks)"""
    im = canvas(); d = ImageDraw.Draw(im)
    f = anton(size)
    tw = d.textlength(s, font=f)
    x0 = (W - tw) / 2 - 40
    d.rounded_rectangle([x0, y, x0 + tw + 80, y + size + 50], 16, fill=(8, 12, 16, 205))
    d.rectangle([x0 + 20, y + size + 42, x0 + tw + 60, y + size + 48], fill=color)
    text(d, (W / 2, y + 18), s, f, anchor='ma')
    return save(im, name)


def step_card(name, n, title, sub=None):
    im = canvas(); d = ImageDraw.Draw(im)
    # vignette dim
    dim = Image.new('RGBA', (W, H), (0, 0, 0, 120))
    im.alpha_composite(dim)
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 330), f'STEP {n}', mont(52, 800), fill=TEAL, anchor='ma', spacing=14)
    ft = anton(150)
    lines = title.split('\n')
    y = 410
    for ln in lines:
        text(d, (W / 2, y), ln, ft, anchor='ma')
        y += 170
    d.rectangle([W / 2 - 110, y + 18, W / 2 + 110, y + 30], fill=TEAL)
    if sub: text(d, (W / 2, y + 60), sub, mont(40, 600), anchor='ma')
    return save(im, name, shadow=True)


def title_card(name):
    im = canvas()
    im.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 110)))
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 260), 'HOW TO HIT', mont(60, 800), anchor='ma', spacing=16, fill=TEAL)
    text(d, (W / 2, 330), 'MTB JUMPS', anton(260), anchor='ma')
    d.rectangle([W / 2 - 160, 712, W / 2 + 160, 726], fill=TEAL)
    text(d, (W / 2, 760), 'SMOOTH  •  CONSISTENT  •  CONFIDENT', mont(50, 800), anchor='ma', spacing=4)
    return save(im, name)


def location_tag(name, s='WESTSIDE BIKE PARK'):
    im = canvas(); d = ImageDraw.Draw(im)
    f = anton(70)
    tw = d.textlength(s, font=f)
    x0, y0 = 90, 820
    d.rounded_rectangle([x0, y0, x0 + tw + 150, y0 + 120], 16, fill=(8, 12, 16, 205))
    # pin
    cx, cy = x0 + 62, y0 + 50
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=TEAL)
    d.polygon([(cx - 22, cy + 12), (cx + 22, cy + 12), (cx, cy + 50)], fill=TEAL)
    d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(8, 12, 16, 255))
    text(d, (x0 + 115, y0 + 14), s, f)
    return save(im, name)


def arrow(d, p0, p1, color=TEAL, w=10, head=34):
    d.line([p0, p1], fill=color, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a1 = ang + math.radians(150); a2 = ang - math.radians(150)
    d.polygon([p1, (p1[0] + head * math.cos(a1), p1[1] + head * math.sin(a1)),
               (p1[0] + head * math.cos(a2), p1[1] + head * math.sin(a2))], fill=color)


def label_box(d, xy, s, font, color=TEAL, anchor='l'):
    x, y = xy
    tw = d.textlength(s, font=font)
    h = font.size + 36
    if anchor == 'r': x -= tw + 50
    if anchor == 'm': x -= (tw + 50) / 2
    d.rounded_rectangle([x, y - h / 2, x + tw + 50, y + h / 2], 12, fill=(8, 12, 16, 215))
    d.rounded_rectangle([x, y - h / 2, x + 10, y + h / 2], 5, fill=color)
    d.text((x + 30, y - font.size / 2 - 6), s, font=font, fill=WHITE)
    return (x, x + tw + 50)


def pointer(name, items, header=None):
    """items: list of dict(pt=(x,y), label=..., at=(lx,ly), color, kind='ring'|'arrow', anchor)"""
    im = canvas(); d = ImageDraw.Draw(im)
    f = anton(58)
    for it in items:
        c = it.get('color', TEAL)
        x, y = it['pt']
        lx, ly = it['at']
        kind = it.get('kind', 'ring')
        if kind == 'ring':
            r = it.get('r', 56)
            # leader from label to ring edge
            ang = math.atan2(ly - y, lx - x)
            ex, ey = x + r * math.cos(ang), y + r * math.sin(ang)
            d.line([(lx, ly), (ex, ey)], fill=c, width=6)
            d.ellipse([x - r, y - r, x + r, y + r], outline=c, width=9)
        elif kind == 'arrow':
            arrow(d, (lx, ly), (x, y), c, w=12, head=44)
        elif kind == 'line':
            pass
        if it.get('label'):
            label_box(d, (lx, ly), it['label'], f, c, it.get('anchor', 'l'))
    if header:
        chip_im = Image.open(chip('_tmp', header, y=70))
        im.alpha_composite(chip_im)
    return save(im, name)


def x_mark(d, cx, cy, r, color=RED, w=14):
    d.line([(cx - r, cy - r), (cx + r, cy + r)], fill=color, width=w)
    d.line([(cx - r, cy + r), (cx + r, cy - r)], fill=color, width=w)


def check_mark(d, cx, cy, r, color=TEAL, w=14):
    d.line([(cx - r, cy), (cx - r * 0.3, cy + r * 0.7), (cx + r, cy - r * 0.8)], fill=color, width=w, joint='curve')


def list_card(name, title, items, shown, marks=None, sub=None, panel=True, y0=None):
    """centered panel with numbered/check items; shown = how many visible"""
    im = canvas(); d = ImageDraw.Draw(im)
    ft = anton(96); fi = anton(68); fs = mont(36, 600)
    rows = len(items)
    ph = 170 + rows * 118 + (20)
    pw = 1240
    x0 = (W - pw) / 2
    y0 = y0 if y0 is not None else (H - ph) / 2
    if panel:
        d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], 22, fill=(8, 12, 16, 215))
        d.rectangle([x0, y0, x0 + pw, y0 + 10], fill=TEAL)
    text(d, (W / 2, y0 + 36), title, ft, anchor='ma')
    for i, it in enumerate(items[:shown]):
        y = y0 + 180 + i * 118
        m = marks[i] if marks else str(i + 1)
        cx = x0 + 110
        if m == 'x':
            x_mark(d, cx, y + 36, 26)
        elif m == 'v':
            check_mark(d, cx, y + 36, 30)
        else:
            d.ellipse([cx - 40, y - 4, cx + 40, y + 76], fill=TEAL)
            text(d, (cx, y + 2), m, anton(56), fill=(8, 12, 16, 255), anchor='ma')
        text(d, (x0 + 190, y), it, fi)
    if sub:
        text(d, (W / 2, y0 + ph + 30), sub, fs, anchor='ma')
    return save(im, name)


def mistake_card(name, n, title, fix):
    im = canvas(); d = ImageDraw.Draw(im)
    im.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 70)))
    d = ImageDraw.Draw(im)
    text(d, (150, 250), 'MISTAKE', mont(48, 800), fill=RED, spacing=12)
    text(d, (130, 290), f'#{n}', anton(300), fill=RED)
    ft = anton(120)
    y = 290
    for ln in title.split('\n'):
        text(d, (520, y), ln, ft)
        y += 140
    d.rounded_rectangle([520, y + 30, 520 + d.textlength(fix, font=mont(46, 700)) + 60, y + 120], 14, fill=(8, 12, 16, 215))
    check_mark(d, 560, y + 74, 20, w=10)
    text(d, (600, y + 46), fix, mont(46, 700), fill=TEAL)
    return save(im, name)


def end_card(name):
    im = canvas(); d = ImageDraw.Draw(im)
    im.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 90)))
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 230), 'WHAT SHOULD I BREAK DOWN NEXT?', anton(104), anchor='ma')
    text(d, (W / 2, 370), 'DROP IT IN THE COMMENTS', mont(48, 800), fill=TEAL, anchor='ma', spacing=6)
    # subscribe button
    bw, bh = 560, 130
    x0, y0 = (W - bw) / 2, 520
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 26, fill=(230, 33, 23, 255))
    text(d, (W / 2, y0 + 22), 'SUBSCRIBE', anton(84), anchor='ma')
    text(d, (W / 2, 700), '404.carvon', mont(56, 800), anchor='ma')
    text(d, (W / 2, 780), 'SEE YOU IN THE NEXT ONE', mont(36, 600), fill=(220, 220, 220, 255), anchor='ma', spacing=6)
    return save(im, name)


def rep_tag(name, n, total=3):
    im = canvas(); d = ImageDraw.Draw(im)
    x0, y0 = 1400, 110
    d.rounded_rectangle([x0, y0, x0 + 430, y0 + 150], 18, fill=(8, 12, 16, 215))
    text(d, (x0 + 40, y0 + 22), f'REP {n}', anton(96))
    for i in range(total):
        cx = x0 + 300 + i * 46
        col = TEAL if i < n else (90, 90, 90, 255)
        d.ellipse([cx - 16, y0 + 60, cx + 16, y0 + 92], fill=col)
    return save(im, name)


def watermark(name):
    im = canvas(); d = ImageDraw.Draw(im)
    s = '404.carvon'
    f = mont(34, 800)
    tw = d.textlength(s, font=f)
    text(d, (W - 60 - tw, 50), s, f, fill=(255, 255, 255, 190))
    return save(im, name)


# ---------- diagrams ----------
def panel_bg(im, box, alpha=225):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(box, 26, fill=(10, 16, 22, alpha))
    d.rectangle([box[0], box[1], box[2], box[1] + 10], fill=TEAL)
    return d


def jump_profile(name, state):
    """state 0 profile, 1 + short, 2 + long, 3 + sweet spot"""
    im = canvas()
    d = panel_bg(im, [120, 90, 1800, 990])
    text(d, (W / 2, 120), 'SPEED DECIDES WHERE YOU LAND', anton(78), anchor='ma')
    # ground profile (x from 200 to 1720), baseline y=800
    by = 820
    pts = []
    for i in range(0, 1521, 4):
        x = 200 + i
        if x < 520: y = by
        elif x < 700:   # takeoff curve up to lip at 700 (height 190)
            u = (x - 520) / 180; y = by - 190 * (u ** 1.6)
        elif x < 760: y = by - 190 + (x - 700) * 0.0
        elif x < 1080: y = by - 150  # deck
        elif x < 1380:   # landing downslope
            u = (x - 1080) / 300; y = by - 150 + 150 * (0.5 - 0.5 * math.cos(math.pi * u))
        else: y = by
        if 700 <= x < 760: y = by - 190 + (x - 700) / 60 * 40  # lip -> deck edge drop
        pts.append((x, y))
    poly = pts + [(1720, 900), (200, 900)]
    d.polygon(poly, fill=(60, 66, 72, 255))
    d.line(pts, fill=(200, 200, 200, 255), width=6)
    fl = mont(30, 800)
    lab = [(610, by - 70, 'TAKEOFF'), (650, by - 225, 'LIP'), (1080, by - 205, 'KNUCKLE'), (1240, by - 40, 'LANDING'),
           (1560, by + 40, 'FLAT BOTTOM')]
    for x, y, s in lab:
        text(d, (x, y), s, fl, fill=(210, 210, 210, 255), anchor='ma', spacing=2)
    d.ellipse([1080 - 9, by - 159, 1080 + 9, by - 141], fill=WHITE)

    def arc(x0, y0, x1, y1, peak, color):
        P = []
        for i in range(61):
            u = i / 60
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * u - 4 * peak * u * (1 - u)
            P.append((x, y))
        for a, b in zip(P[:-1], P[1:]):
            d.line([a, b], fill=color, width=9)
        d.ellipse([x1 - 14, y1 - 14, x1 + 14, y1 + 14], fill=color)
    fa = anton(40)
    if state >= 1:
        arc(700, by - 190, 1020, by - 150, 110, RED)
        label_box(d, (180, 300), 'TOO SLOW → CASE THE KNUCKLE', fa, RED)
    if state >= 2:
        arc(700, by - 190, 1560, by, 250, ORANGE)
        label_box(d, (180, 390), 'TOO FAST → OVERSHOOT', fa, ORANGE)
    if state >= 3:
        arc(700, by - 190, 1250, by - 70, 180, TEAL)
        label_box(d, (180, 480), 'JUST RIGHT → SWEET SPOT', fa, TEAL)
    return save(im, name, shadow=False)


def rider_fig(d, ox, oy, s, stiff, color):
    """side-view stick rider on bike, facing right. ox,oy = bottom bracket. s scale"""
    P = lambda x, y: (ox + x * s, oy + y * s)
    wr = 70
    rear, front = P(-105, -10), P(110, -10)
    tire = (230, 230, 230, 255)
    for c in (rear, front):
        d.ellipse([c[0] - wr * s, c[1] - wr * s, c[0] + wr * s, c[1] + wr * s], outline=tire, width=max(4, int(8 * s)))
    bb = P(0, 0)
    head = P(80, -120); seat = P(-30, -110)
    lw = max(4, int(8 * s))
    d.line([rear, bb, head, front], fill=tire, width=lw)
    d.line([rear, seat, bb], fill=tire, width=lw)
    d.line([seat, head], fill=tire, width=lw)
    bars = P(70, -150)
    d.line([head, bars], fill=tire, width=lw)
    foot_f, foot_r = P(28, 4), P(-28, 4)
    rw = max(6, int(13 * s))
    if not stiff:
        hip = P(-50, -118); knee = P(22, -78); knee_r = P(-2, -72)
        shoulder = P(28, -205); elbow = P(18, -150); headc = P(62, -238)
    else:
        hip = P(-4, -190); knee = P(14, -95); knee_r = P(-16, -95)
        shoulder = P(-2, -295); elbow = P(34, -222); headc = P(2, -332)
    d.line([foot_f, knee, hip], fill=color, width=rw, joint='curve')
    d.line([foot_r, knee_r, hip], fill=color, width=rw, joint='curve')
    d.line([hip, shoulder], fill=color, width=rw)
    d.line([shoulder, elbow, bars], fill=color, width=rw, joint='curve')
    r = 34 * s
    d.ellipse([headc[0] - r, headc[1] - r, headc[0] + r, headc[1] + r], fill=color)
    for p in (knee, elbow):
        rr = 9 * s
        d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=WHITE)
    return dict(knee=knee, elbow=elbow, hip=hip, shoulder=shoulder)


def loose_stiff(name, state):
    im = canvas()
    d = panel_bg(im, [120, 90, 1800, 990])
    text(d, (W / 2, 120), 'LOOSE  vs  STIFF', anton(84), anchor='ma')
    d.line([(W / 2, 260), (W / 2, 930)], fill=(80, 90, 100, 255), width=4)
    # left loose
    rider_fig(d, 540, 780, 1.35, False, TEAL)
    check_mark(d, 230, 300, 34)
    text(d, (290, 270), 'LOOSE', anton(70), fill=TEAL)
    text(d, (540, 868), 'KNEES & ELBOWS BENT + ACTIVE', mont(32, 800), anchor='ma')
    text(d, (540, 912), 'ABSORBS THE LIP · STAYS CONNECTED', mont(28, 600), fill=(200, 200, 200, 255), anchor='ma')
    if state >= 1:
        rider_fig(d, 1380, 780, 1.35, True, RED)
        x_mark(d, 1050, 300, 26)
        text(d, (1100, 270), 'STIFF', anton(70), fill=RED)
        text(d, (1380, 868), 'LOCKED LIKE A BOARD', mont(32, 800), anchor='ma')
        text(d, (1380, 912), 'EVERY BUMP PUSHES YOU OFF LINE', mont(28, 600), fill=(200, 200, 200, 255), anchor='ma')
    return save(im, name, shadow=False)


def bike_side(d, cx, cy, ang_deg, s, color):
    """simple bike silhouette centered at cx,cy rotated (positive = nose down, facing left)"""
    a = math.radians(ang_deg)
    def R(x, y):
        return (cx + (x * math.cos(a) - y * math.sin(a)) * s, cy + (x * math.sin(a) + y * math.cos(a)) * s)
    # facing left: front wheel at negative x
    fw, rw = R(-110, 0), R(110, 0)
    bb = R(5, 8); head = R(-80, -110); seat = R(30, -105); bars = R(-70, -145)
    wr = 70 * s
    for c in (fw, rw):
        d.ellipse([c[0] - wr, c[1] - wr, c[0] + wr, c[1] + wr], outline=color, width=9)
    for seg in ([rw, bb, head, fw], [rw, seat, bb], [seat, head], [head, bars]):
        d.line(seg, fill=color, width=9)
    return fw, rw


def landing_angle(name, state):
    im = canvas()
    d = panel_bg(im, [120, 90, 1800, 990])
    text(d, (W / 2, 120), 'MATCH THE LANDING ANGLE', anton(84), anchor='ma')
    slope = 24  # degrees, downslope toward left
    for (bx, good) in ((560, False), (1360, True)):
        if good and state < 1: continue
        # landing slope: from (bx+330, 430) down-left
        x1, y1 = bx + 360, 470
        x0 = bx - 380; y0 = y1 + (x1 - x0) * math.tan(math.radians(slope))
        d.polygon([(x0, y0), (x1, y1), (x1, 930), (x0, 930)], fill=(60, 66, 72, 255))
        d.line([(x0, y0), (x1, y1)], fill=(210, 210, 210, 255), width=6)
        # contact point along slope
        u = 0.48
        px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        ang = slope if good else 0
        col = TEAL if good else RED
        # bike placed so front wheel touches slope
        off = 0.0
        # position bike center a bit above slope
        nx, ny = -math.sin(math.radians(slope)), -math.cos(math.radians(slope))
        if good:
            cx, cy = px + nx * 80, py + ny * 80
        else:
            cx, cy = px + 40, py - 150
        bike_side(d, cx, cy, -slope if good else 0, 1.0, col)
        lab = 'NOSE MATCHES THE SLOPE' if good else 'FLAT = HARSH SLAM'
        text(d, (bx, 950 - 60), lab, mont(38, 800), anchor='ma', fill=WHITE)
        if good: check_mark(d, bx - 300, 300, 34)
        else: x_mark(d, bx - 300, 300, 26)
    return save(im, name, shadow=False)


def ladder(name, state):
    im = canvas()
    d = panel_bg(im, [120, 90, 1800, 990])
    text(d, (W / 2, 120), 'THE PROGRESSION LADDER', anton(84), anchor='ma')
    steps = [('SMALL ROLLERS', 'pump + timing'), ('SMALL TABLETOPS', 'mistakes don\'t punish'),
             ('BIGGER JUMPS', 'style · tricks · gaps')]
    for i, (t, s_) in enumerate(steps):
        if i > state: break
        x0 = 230 + i * 500; y0 = 800 - i * 170
        col = TEAL if i <= state else (80, 80, 80, 255)
        d.rectangle([x0, y0, x0 + 460, 930], fill=(40, 48, 56, 255))
        d.rectangle([x0, y0, x0 + 460, y0 + 14], fill=col)
        text(d, (x0 + 230, y0 + 34), t, anton(58), anchor='ma')
        text(d, (x0 + 230, y0 + 115), s_.upper(), mont(28, 700), fill=(200, 200, 200, 255), anchor='ma')
        if i > 0:
            arrow(d, (x0 - 120, y0 + 140), (x0 - 20, y0 + 40), TEAL, w=10, head=34)
    if state >= 2:
        label_box(d, (230, 320), 'MOVE UP WHEN IT\'S SMOOTH — EVERY TIME', anton(52), TEAL)
    return save(im, name, shadow=False)


if __name__ == '__main__':
    title_card('title')
    for s in range(4): jump_profile(f'profile{s}', s)
    for s in range(2): loose_stiff(f'loose{s}', s)
    for s in range(2): landing_angle(f'land{s}', s)
    for s in range(3): ladder(f'ladder{s}', s)
    end_card('end'); watermark('wm')
    mistake_card('m1', 1, 'PULLING WITH\nYOUR ARMS', 'RIDE THROUGH YOUR FEET & LEGS')
    step_card('step1', 1, 'SPEED CONTROL\n& PUMPING')
    print('ok')
