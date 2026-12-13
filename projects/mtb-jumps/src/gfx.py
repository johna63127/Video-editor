"""PNG overlays (1920x1080 RGBA), vlog / YouTuber style (big stroked text, yellow keywords, emojis,
red circles + arrows). Same API as the first version so timeline.py is unchanged."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os, re

A = '/tmp/claude-0/s/472687603859/scratchpad/assets/'
G = '/tmp/claude-0/s/472687603859/scratchpad/gfx/'
os.makedirs(G, exist_ok=True)
W, H = 1920, 1080
YEL = (255, 221, 0, 255)
TEAL = YEL                      # accent (kept name for timeline compatibility)
WHITE = (255, 255, 255, 255)
RED = (255, 52, 52, 255)
ORANGE = (255, 150, 30, 255)
GREEN = (60, 220, 90, 255)
BLACK = (0, 0, 0, 255)
EMOJI_FONT = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
_em_cache = {}


def anton(sz): return ImageFont.truetype(A + 'Anton-Regular.ttf', sz)


def mont(sz, wght=900):
    f = ImageFont.truetype(A + 'Montserrat%5Bwght%5D.ttf', sz)
    f.set_variation_by_axes([wght])
    return f


def canvas(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def emoji_img(ch, size):
    k = (ch, size)
    if k not in _em_cache:
        f = ImageFont.truetype(EMOJI_FONT, 109)
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
        im = im.crop(im.getbbox())
        r = size / im.height
        _em_cache[k] = im.resize((max(1, int(im.width * r)), size), Image.LANCZOS)
    return _em_cache[k]


def is_emoji(c):
    o = ord(c)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0x2B50, 0x2757, 0x203C)


def tokens(s):
    """split into (text, color) runs and emoji tokens; *word* = yellow, ~word~ = red"""
    out, col, buf = [], None, ''
    for c in s.replace('️', ''):
        if c in '*~':
            if buf: out.append(('t', buf, col)); buf = ''
            mark = YEL if c == '*' else RED
            col = None if col == mark else mark
        elif is_emoji(c):
            if buf: out.append(('t', buf, col)); buf = ''
            out.append(('e', c, None))
        else:
            buf += c
    if buf: out.append(('t', buf, col))
    return out


def measure(s, size):
    font = mont(size)
    d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    return sum(d0.textlength(v, font=font) if k == 't' else emoji_img(v, size).width + size * 0.12 for k, v, c in tokens(s))


def rich(im, x, y, s, size=96, anchor='m', base=WHITE, stroke=None, font=None, rot=0, maxw=None):
    """one line of stroked text with emojis. x = center (m) / left (l) / right (r); y = top"""
    if maxw is None:
        maxw = 1760 if anchor == 'm' else (W - 50 - x if anchor == 'l' else x - 50)
    if font is None:
        while size > 20 and measure(s, size) > maxw:
            size = int(size * 0.94)
    font = font or mont(size)
    stroke = stroke if stroke is not None else max(4, size // 9)
    toks = tokens(s)
    d0 = ImageDraw.Draw(im)
    widths = []
    for kind, v, c in toks:
        if kind == 't': widths.append(d0.textlength(v, font=font))
        else: widths.append(emoji_img(v, size).width + size * 0.12)
    tw = sum(widths)
    asc, desc = font.getmetrics()
    lh = asc + desc
    pad = stroke * 2 + 10
    layer = Image.new('RGBA', (int(tw + pad * 2), int(lh + pad * 2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx = pad
    for (kind, v, c), w in zip(toks, widths):
        if kind == 't':
            d.text((cx, pad), v, font=font, fill=c or base, stroke_width=stroke, stroke_fill=BLACK)
        else:
            e = emoji_img(v, size)
            layer.alpha_composite(e, (int(cx + size * 0.06), int(pad + (lh - e.height) / 2 - size * 0.04)))
        cx += w
    if rot:
        layer = layer.rotate(rot, resample=Image.BICUBIC, expand=True)
    lx = x - layer.width / 2 if anchor == 'm' else (x - pad if anchor == 'l' else x - layer.width + pad)
    im.alpha_composite(layer, (int(lx), int(y - pad)))
    return tw, lh


def shadow_layer(im, blur=8, alpha=200, off=(0, 7)):
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, off)
    out.alpha_composite(im)
    return out


def save(im, name, shadow=True):
    if shadow: im = shadow_layer(im)
    p = G + name + '.png'
    im.save(p)
    return p


def dim(im, a=90):
    im.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, a)))


def hl_box(im, x, y, s, size, fg=BLACK, bg=YEL, rot=-3, anchor='m'):
    f = mont(size)
    tw = ImageDraw.Draw(im).textlength(s, font=f)
    asc, desc = f.getmetrics()
    pad = size * 0.35
    layer = Image.new('RGBA', (int(tw + pad * 2), int(asc + desc * 0.4 + pad * 1.2)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, layer.width - 1, layer.height - 1], int(size * 0.18), fill=bg, outline=BLACK, width=6)
    d.text((pad, pad * 0.5), s, font=f, fill=fg)
    layer = layer.rotate(rot, resample=Image.BICUBIC, expand=True)
    lx = x - layer.width / 2 if anchor == 'm' else x
    im.alpha_composite(layer, (int(lx), int(y)))


# ---------- building blocks ----------
def _auto_kw(s, color):
    mark = '~' if color == RED else '*'
    words = s.split(' ')
    if len(words) <= 2: return f'{mark}{s}{mark}'
    k = max(1, len(words) // 3)
    return ' '.join(words[:-k]) + f' {mark}' + ' '.join(words[-k:]) + mark


def callout(name, title, sub=None, pos='bl', color=YEL):
    im = canvas()
    t = title if ('*' in title or '~' in title) else _auto_kw(title, color)
    y = 760 if sub else 830
    if pos in ('tl', 'tr'): y = 60
    rich(im, W / 2, y, t, size=80)
    if sub: rich(im, W / 2, y + 112, sub.upper(), size=50)
    return save(im, name)


def chip(name, s, y=170, color=YEL, size=100):
    im = canvas()
    mark = '~' if color == RED else '*'
    rich(im, W / 2, y, s if ('*' in s or '~' in s) else f'{mark}{s}{mark}', size=size, rot=-2)
    return save(im, name)


def step_card(name, n, title, sub=None):
    im = canvas(); dim(im, 70)
    hl_box(im, W / 2, 250, f'STEP {n}', 70)
    y = 420
    for ln in title.split('\n'):
        rich(im, W / 2, y, ln, size=124)
        y += 160
    return save(im, name)


def title_card(name):
    im = canvas(); dim(im, 60)
    hl_box(im, W / 2, 190, 'HOW TO HIT', 66, rot=-3)
    rich(im, W / 2, 350, 'MTB JUMPS 🔥', size=200, stroke=18)
    rich(im, W / 2, 650, 'SMOOTH • CONSISTENT • *CONFIDENT*', size=64)
    return save(im, name)


def location_tag(name, s='WESTSIDE BIKE PARK'):
    im = canvas()
    rich(im, 110, 860, f'📍 {s}', size=78, anchor='l')
    return save(im, name)


def arrow(d, p0, p1, color=RED, w=16, head=46, outline=True):
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a1 = ang + math.radians(150); a2 = ang - math.radians(150)
    tri = [p1, (p1[0] + head * math.cos(a1), p1[1] + head * math.sin(a1)),
           (p1[0] + head * math.cos(a2), p1[1] + head * math.sin(a2))]
    if outline:
        d.line([p0, p1], fill=BLACK, width=w + 8)
        cx = sum(p[0] for p in tri) / 3; cy = sum(p[1] for p in tri) / 3
        d.polygon([(cx + (x - cx) * 1.25, cy + (y - cy) * 1.25) for x, y in tri], fill=BLACK)
    d.line([p0, p1], fill=color, width=w)
    d.polygon(tri, fill=color)


def ring(d, x, y, r, color=RED, w=12):
    for dr, ph in ((0, 0.0), (6, 0.6)):
        pts = []
        for i in range(0, 361, 6):
            a = math.radians(i)
            rr = r + dr + 5 * math.sin(3 * a + ph)
            pts.append((x + rr * math.cos(a), y + rr * 0.92 * math.sin(a)))
        d.line(pts, fill=BLACK, width=w + 7)
        d.line(pts, fill=color, width=w)


def pointer(name, items, header=None):
    im = canvas(); d = ImageDraw.Draw(im)
    for it in items:
        c = it.get('color', RED) if it.get('color') != YEL else RED
        x, y = it['pt']; lx, ly = it['at']
        kind = it.get('kind', 'ring')
        if kind == 'ring':
            r = it.get('r', 62)
            ang = math.atan2(ly - y, lx - x)
            ex, ey = x + (r + 14) * math.cos(ang), y + (r + 14) * math.sin(ang)
            sx, sy = lx - 20 * math.cos(ang), ly - 20 * math.sin(ang)
            arrow(d, (sx, sy), (ex, ey), c, w=12, head=38)
            ring(d, x, y, r, c)
        elif kind == 'arrow':
            arrow(d, (lx, ly), (x, y), c)
    for it in items:
        if it.get('label'):
            lx, ly = it['at']
            anc = it.get('anchor', 'l')
            tw = measure(it['label'], 58)
            x = lx + (10 if anc == 'l' else -10)
            if anc == 'l' and x + tw > W - 50: x = max(50, W - 50 - tw)
            if anc == 'r' and x - tw < 50: x = min(W - 50, 50 + tw)
            rich(im, x, ly - 40, it['label'], size=58, anchor=anc)
    if header:
        rich(im, W / 2, 60, f'*{header}*', size=80)
    return save(im, name)


def list_card(name, title, items, shown, marks=None, sub=None, panel=True, y0=None):
    im = canvas(); dim(im, 80)
    rich(im, W / 2, 190, f'{title} 😬', size=110, rot=-2)
    for i, it in enumerate(items[:shown]):
        rich(im, 420, 420 + i * 150, f'✅ {it}', size=76, anchor='l')
    return save(im, name)


def mistake_card(name, n, title, fix):
    im = canvas(); dim(im, 70)
    hl_box(im, 300, 200, 'MISTAKE', 56, fg=WHITE, bg=RED, rot=-4)
    rich(im, 300, 320, f'~#{n}~', size=260, stroke=20)
    lines = title.split('\n')
    y = 320
    for i, ln in enumerate(lines):
        rich(im, 560, y, ln + (' ❌' if i == len(lines) - 1 else ''), size=100, anchor='l')
        y += 135
    rich(im, 560, y + 40, f'✅ *{fix}*', size=50, anchor='l')
    return save(im, name)


def end_card(name):
    im = canvas(); dim(im, 80)
    rich(im, W / 2, 160, 'WHAT SHOULD I BREAK DOWN NEXT? 🤔', size=78)
    rich(im, W / 2, 290, '*COMMENT BELOW* 💬 👇', size=70)
    bw, bh = 640, 150
    x0, y0 = (W - bw) / 2, 470
    lay = Image.new('RGBA', (bw + 40, bh + 40), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lay)
    dl.rounded_rectangle([20, 20, bw + 20, bh + 20], 30, fill=(230, 33, 23, 255), outline=BLACK, width=8)
    dl.text((20 + bw / 2, 20 + bh / 2), 'SUBSCRIBE', font=mont(92), fill=WHITE, anchor='mm')
    lay = lay.rotate(-3, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(lay, (int(x0 - 20), int(y0 - 20)))
    rich(im, W / 2, 710, '404.carvon', size=70)
    rich(im, W / 2, 830, 'SEE YOU IN THE NEXT ONE 🚲', size=50)
    return save(im, name)


def rep_tag(name, n, total=3):
    im = canvas()
    rich(im, 1840, 90, f'REP {n} ' + '✅' * n, size=88, anchor='r')
    return save(im, name)


def watermark(name):
    im = canvas(); d = ImageDraw.Draw(im)
    s = '404.carvon'
    f = mont(34, 800)
    tw = d.textlength(s, font=f)
    d.text((W - 60 - tw, 50), s, font=f, fill=(255, 255, 255, 200), stroke_width=3, stroke_fill=(0, 0, 0, 160))
    return save(im, name, shadow=False)


# ---------- diagrams (drawn straight over dimmed footage) ----------
def jump_profile(name, state):
    im = canvas(); dim(im, 165)
    rich(im, W / 2, 70, 'SPEED DECIDES WHERE YOU *LAND*', size=80)
    d = ImageDraw.Draw(im)
    by = 840
    pts = []
    for i in range(0, 1521, 4):
        x = 200 + i
        if x < 520: y = by
        elif x < 700:
            u = (x - 520) / 180; y = by - 190 * (u ** 1.6)
        elif x < 1080: y = by - 150
        elif x < 1380:
            u = (x - 1080) / 300; y = by - 150 + 150 * (0.5 - 0.5 * math.cos(math.pi * u))
        else: y = by
        if 700 <= x < 760: y = by - 190 + (x - 700) / 60 * 40
        pts.append((x, y))
    d.polygon(pts + [(1720, 950), (200, 950)], fill=(120, 84, 52, 235))
    d.line(pts, fill=WHITE, width=8)
    fl = mont(30, 800)
    for x, y, s in [(610, by - 75, 'TAKEOFF'), (650, by - 235, 'LIP'), (1080, by - 210, 'KNUCKLE'),
                    (1250, by - 30, 'LANDING'), (1560, by + 40, 'FLAT BOTTOM')]:
        d.text((x, y), s, font=fl, fill=WHITE, anchor='ma', stroke_width=4, stroke_fill=BLACK)
    d.ellipse([1071, by - 159, 1089, by - 141], fill=WHITE)

    def arc(x0, y0, x1, y1, peak, color):
        P = [(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - 4 * peak * u * (1 - u)) for u in [i / 60 for i in range(61)]]
        d.line(P, fill=BLACK, width=17, joint='curve')
        d.line(P, fill=color, width=10, joint='curve')
        d.ellipse([x1 - 16, y1 - 16, x1 + 16, y1 + 16], fill=color, outline=BLACK, width=4)
    if state >= 1:
        arc(700, by - 190, 1020, by - 150, 110, RED)
    if state >= 2:
        arc(700, by - 190, 1560, by, 250, ORANGE)
    if state >= 3:
        arc(700, by - 190, 1250, by - 70, 180, GREEN)
    if state >= 1: rich(im, 170, 215, '~TOO SLOW~ → CASE THE KNUCKLE 💀', size=48, anchor='l')
    if state >= 2: rich(im, 170, 300, 'TOO FAST → OVERSHOOT 😬', size=48, anchor='l')
    if state >= 3: rich(im, 170, 385, '*JUST RIGHT* → SWEET SPOT ✅', size=48, anchor='l')
    return save(im, name, shadow=False)


def rider_fig(d, ox, oy, s, stiff, color):
    P = lambda x, y: (ox + x * s, oy + y * s)
    wr = 70
    rear, front = P(-105, -10), P(110, -10)
    for c in (rear, front):
        d.ellipse([c[0] - wr * s, c[1] - wr * s, c[0] + wr * s, c[1] + wr * s], outline=WHITE, width=max(4, int(8 * s)))
    bb = P(0, 0); head = P(80, -120); seat = P(-30, -110); bars = P(70, -150)
    lw = max(4, int(8 * s))
    for seg in ([rear, bb, head, front], [rear, seat, bb], [seat, head], [head, bars]):
        d.line(seg, fill=WHITE, width=lw)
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


def loose_stiff(name, state):
    im = canvas(); dim(im, 165)
    rich(im, W / 2, 70, '*LOOSE* vs ~STIFF~', size=96)
    d = ImageDraw.Draw(im)
    d.line([(W / 2, 260), (W / 2, 960)], fill=(255, 255, 255, 120), width=4)
    rider_fig(d, 540, 790, 1.35, False, GREEN)
    rich(im, 540, 240, 'LOOSE ✅', size=72)
    rich(im, 540, 860, 'KNEES & ELBOWS *BENT*', size=40)
    rich(im, 540, 925, 'ABSORBS THE LIP · STAYS CONNECTED', size=28)
    if state >= 1:
        d = ImageDraw.Draw(im)
        rider_fig(d, 1380, 790, 1.35, True, RED)
        rich(im, 1380, 240, 'STIFF ❌', size=72)
        rich(im, 1380, 860, '~LOCKED~ LIKE A BOARD', size=40)
        rich(im, 1380, 925, 'EVERY BUMP PUSHES YOU OFF LINE', size=28)
    return save(im, name, shadow=False)


def bike_side(d, cx, cy, ang_deg, s, color):
    a = math.radians(ang_deg)
    R = lambda x, y: (cx + (x * math.cos(a) - y * math.sin(a)) * s, cy + (x * math.sin(a) + y * math.cos(a)) * s)
    fw, rw = R(-110, 0), R(110, 0)
    bb = R(5, 8); head = R(-80, -110); seat = R(30, -105); bars = R(-70, -145)
    wr = 70 * s
    for c in (fw, rw):
        d.ellipse([c[0] - wr, c[1] - wr, c[0] + wr, c[1] + wr], outline=color, width=10)
    for seg in ([rw, bb, head, fw], [rw, seat, bb], [seat, head], [head, bars]):
        d.line(seg, fill=color, width=10)


def landing_angle(name, state):
    im = canvas(); dim(im, 165)
    rich(im, W / 2, 70, 'MATCH THE *LANDING ANGLE*', size=88)
    slope = 24
    for (bx, good) in ((540, False), (1380, True)):
        if good and state < 1: continue
        d = ImageDraw.Draw(im)
        x1, y1 = bx + 360, 470
        x0 = bx - 380; y0 = y1 + (x1 - x0) * math.tan(math.radians(slope))
        d.polygon([(x0, y0), (x1, y1), (x1, 950), (x0, 950)], fill=(120, 84, 52, 235))
        d.line([(x0, y0), (x1, y1)], fill=WHITE, width=8)
        u = 0.48
        px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        col = GREEN if good else RED
        nx, ny = -math.sin(math.radians(slope)), -math.cos(math.radians(slope))
        cx, cy = (px + nx * 80, py + ny * 80) if good else (px + 40, py - 150)
        bike_side(d, cx, cy, -slope if good else 0, 1.0, col)
        rich(im, bx, 260, 'NOSE MATCHES SLOPE ✅' if good else 'FLAT = HARSH SLAM ❌', size=50)
    return save(im, name, shadow=False)


def ladder(name, state):
    im = canvas(); dim(im, 165)
    rich(im, W / 2, 70, 'THE *PROGRESSION LADDER*', size=88)
    steps = [('SMALL ROLLERS', 'PUMP + TIMING'), ('SMALL TABLETOPS', "MISTAKES DON'T PUNISH"),
             ('BIGGER JUMPS', 'STYLE · TRICKS · GAPS')]
    for i, (t, s_) in enumerate(steps):
        if i > state: break
        d = ImageDraw.Draw(im)
        x0 = 230 + i * 500; y0 = 800 - i * 170
        d.rectangle([x0, y0, x0 + 460, 960], fill=(120, 84, 52, 235), outline=BLACK, width=6)
        d.rectangle([x0, y0, x0 + 460, y0 + 16], fill=YEL)
        if i > 0:
            arrow(d, (x0 - 120, y0 + 140), (x0 - 20, y0 + 40), YEL, w=12, head=38)
        rich(im, x0 + 230, y0 + 34, t, size=48)
        rich(im, x0 + 230, y0 + 110, s_, size=28)
    if state >= 2:
        rich(im, 200, 250, "MOVE UP WHEN IT'S *SMOOTH* — EVERY TIME 💪", size=50, anchor='l')
    return save(im, name, shadow=False)
