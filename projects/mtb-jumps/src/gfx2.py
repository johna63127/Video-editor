"""Minimal cinematic overlays: clean tracked type, soft shadow, thin lines. No emojis, no diagrams."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

A = '/tmp/claude-0/s/472687603859/scratchpad/assets/'
G = '/tmp/claude-0/s/472687603859/scratchpad/gfx2/'
os.makedirs(G, exist_ok=True)
W, H = 1920, 1080
WHITE = (255, 255, 255, 255)
SOFT = (255, 255, 255, 200)
AMBER = (242, 193, 78, 255)


def mont(sz, wght=700):
    f = ImageFont.truetype(A + 'Montserrat%5Bwght%5D.ttf', sz)
    f.set_variation_by_axes([wght])
    return f


def canvas(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def tracked(d, xy, s, font, fill=WHITE, track=0.12, anchor='l'):
    """letter-spaced text; returns width"""
    sp = font.size * track
    w = sum(d.textlength(c, font=font) for c in s) + sp * (len(s) - 1)
    x, y = xy
    if anchor == 'm': x -= w / 2
    if anchor == 'r': x -= w
    for c in s:
        d.text((x, y), c, font=font, fill=fill)
        x += d.textlength(c, font=font) + sp
    return w


def tw(s, font, track=0.12):
    d = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    return sum(d.textlength(c, font=font) for c in s) + font.size * track * (len(s) - 1)


def soft_shadow(im, blur=10, alpha=150):
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 3)); out.alpha_composite(im)
    return out


def grad_bottom(im, h=420, a=150):
    g = Image.new('L', (1, h))
    for y in range(h): g.putpixel((0, y), int(a * (y / h) ** 1.6))
    g = g.resize((W, h))
    blk = Image.new('RGBA', (W, h), (0, 0, 0, 255)); blk.putalpha(g)
    im.alpha_composite(blk, (0, H - h))


def center_dim(out, a=120):
    g = Image.new('L', (W, H), 0)
    dd = ImageDraw.Draw(g)
    dd.ellipse([W * 0.12, H * 0.18, W * 0.88, H * 0.82], fill=a)
    g = g.filter(ImageFilter.GaussianBlur(140))
    blk = Image.new('RGBA', (W, H), (0, 0, 0, 255)); blk.putalpha(g)
    out.alpha_composite(blk)


def save(im, name, shadow=True, grad=False, cdim=False):
    out = canvas()
    if grad: grad_bottom(out)
    if cdim: center_dim(out)
    out.alpha_composite(soft_shadow(im) if shadow else im)
    p = G + name + '.png'
    out.save(p)
    return p


# ---------- pieces ----------
def lower(name, text, sub=None):
    """bottom-left lower third: thin rule + tracked caps"""
    im = canvas(); d = ImageDraw.Draw(im)
    f = mont(46, 800); fs = mont(34, 600)
    x, y = 110, 900 if not sub else 860
    w = tracked(d, (x, y), text.upper(), f, track=0.08)
    d.rectangle([x, y - 26, x + 70, y - 22], fill=AMBER)
    if sub: tracked(d, (x, y + 66), sub.upper(), fs, fill=SOFT, track=0.14)
    return save(im, name, grad=True)


def chapter(name, num, title):
    im = canvas(); d = ImageDraw.Draw(im)
    x, y = 110, 770
    fn = mont(40, 400)
    tracked(d, (x, y), num, fn, fill=AMBER, track=0.3)
    rx = x + tw(num, fn, 0.3) + 28
    d.rectangle([rx, y + 24, rx + 100, y + 26], fill=SOFT)
    tracked(d, (x, y + 60), title.upper(), mont(96, 800), track=0.06)
    return save(im, name, grad=True)


def title(name):
    im = canvas(); d = ImageDraw.Draw(im)
    tracked(d, (W / 2, 380), '404.CARVON', mont(34, 500), fill=SOFT, track=0.5, anchor='m')
    tracked(d, (W / 2, 450), 'HOW TO JUMP', mont(150, 800), track=0.06, anchor='m')
    tracked(d, (W / 2, 625), 'SMOOTH · CONSISTENT · CONFIDENT', mont(40, 700), fill=AMBER, track=0.3, anchor='m')
    return save(im, name, cdim=True)


def location(name, s='WESTSIDE BIKE PARK', sub='TRAINING SESSION'):
    im = canvas(); d = ImageDraw.Draw(im)
    x, y = 110, 880
    d.rectangle([x, y - 26, x + 70, y - 22], fill=AMBER)
    tracked(d, (x, y), s, mont(42, 800), track=0.16)
    tracked(d, (x, y + 60), sub, mont(30, 600), fill=SOFT, track=0.3)
    return save(im, name, grad=True)


def tag(name, items):
    """telestrator: small ring at pt, thin leader to tracked label at 'at'.
    items: dict(pt, at, label, anchor 'l'|'r')"""
    im = canvas(); d = ImageDraw.Draw(im)
    f = mont(38, 800)
    for it in items:
        x, y = it['pt']; lx, ly = it['at']
        r = it.get('r', 30)
        d.ellipse([x - r, y - r, x + r, y + r], outline=WHITE, width=4)
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=AMBER)
        anc = it.get('anchor', 'l')
        w = tw(it['label'].upper(), f, 0.1)
        # elbow leader: from ring edge to label baseline
        ex = x + (r if lx > x else -r)
        d.line([(ex, y), (lx, ly)], fill=WHITE, width=3)
        if anc == 'l':
            d.line([(lx, ly), (lx + w, ly)], fill=WHITE, width=3)
            tracked(d, (lx, ly - 54), it['label'].upper(), f, track=0.1)
        else:
            d.line([(lx - w, ly), (lx, ly)], fill=WHITE, width=3)
            tracked(d, (lx - w, ly - 54), it['label'].upper(), f, track=0.1)
    return save(im, name)


def run_tag(name, n, total=3):
    im = canvas(); d = ImageDraw.Draw(im)
    tracked(d, (1810, 90), f'RUN {n:02d} / {total:02d}', mont(34, 700), track=0.3, anchor='r')
    d.rectangle([1810 - 70, 70, 1810, 73], fill=AMBER)
    return save(im, name)


def mistake(name, n, text, fix):
    im = canvas(); d = ImageDraw.Draw(im)
    x, y = 110, 760
    tracked(d, (x, y), f'MISTAKE {n:02d}', mont(36, 600), fill=AMBER, track=0.3)
    tracked(d, (x, y + 56), text.upper(), mont(84, 800), track=0.05)
    tracked(d, (x, y + 170), fix.upper(), mont(30, 500), fill=SOFT, track=0.16)
    return save(im, name, grad=True)


def end(name):
    im = canvas(); d = ImageDraw.Draw(im)
    tracked(d, (W / 2, 430), '404.CARVON', mont(110, 800), track=0.12, anchor='m')
    d.rectangle([W / 2 - 50, 580, W / 2 + 50, 583], fill=AMBER)
    tracked(d, (W / 2, 620), 'SUBSCRIBE FOR THE NEXT BREAKDOWN', mont(36, 700), fill=WHITE, track=0.3, anchor='m')
    tracked(d, (W / 2, 685), 'COMMENT WHAT YOU WANT TO LEARN NEXT', mont(30, 600), fill=SOFT, track=0.3, anchor='m')
    return save(im, name, cdim=True)


def watermark(name):
    im = canvas(); d = ImageDraw.Draw(im)
    tracked(d, (1830, 60), '404.CARVON', mont(24, 700), fill=(255, 255, 255, 150), track=0.3, anchor='r')
    return save(im, name, shadow=False)
