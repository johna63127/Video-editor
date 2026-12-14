"""Still cards (photos, cutouts, memes) -> src/cards/<id>.png with alpha.
Cutouts get a white sticker outline + shadow; photos a white frame; memes the modern white-header format.
Animation (pop in, drift zoom, shake, out) is added later by broll.py."""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'assets') + '/'
OUT = os.path.join(HERE, 'cards') + '/'
os.makedirs(OUT, exist_ok=True)
MONT = os.path.join(HERE, 'fonts', 'Montserrat-wght.ttf')
INTER = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
AMBER = (242, 193, 78, 255)


def mont(sz, w=800):
    f = ImageFont.truetype(MONT, sz); f.set_variation_by_axes([w]); return f


def inter(sz): return ImageFont.truetype(INTER, sz)


def shadow(im, blur=18, off=(0, 10), a=150, pad=40):
    W, H = im.size
    c = Image.new('RGBA', (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
    al = im.split()[3].point(lambda v: v * a // 255)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 255)); sh.putalpha(al)
    c.alpha_composite(sh, (pad + off[0], pad + off[1]))
    c = c.filter(ImageFilter.GaussianBlur(blur))
    c.alpha_composite(im, (pad, pad))
    return c


def fit(im, box):
    im = im.copy(); im.thumbnail(box, Image.LANCZOS); return im


def label_pill(text, sz=34):
    f = mont(sz, 800)
    d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    tw = d0.textlength(text, font=f) + len(text) * sz * 0.06
    W, H = int(tw + 56), int(sz * 1.75)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=10, fill=(12, 12, 12, 225))
    d.rectangle([0, 10, 6, H - 10], fill=AMBER)
    x = 30
    for ch in text:
        d.text((x, H / 2), ch, font=f, fill='white', anchor='lm'); x += d.textlength(ch, font=f) + sz * 0.06
    return im


def stack(card, pill, gap=-14):
    """pill centered under the card, slightly overlapping"""
    W = max(card.width, pill.width); H = card.height + pill.height + gap
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    im.alpha_composite(card, ((W - card.width) // 2, 0))
    im.alpha_composite(pill, ((W - pill.width) // 2, card.height + gap))
    return im


def sticker(src, box, label=None, stroke=10):
    im = fit(Image.open(A + src).convert('RGBA'), box)
    al = im.split()[3]
    pad = stroke + 4
    big = Image.new('L', (im.width + 2 * pad, im.height + 2 * pad), 0); big.paste(al, (pad, pad))
    ring = big.filter(ImageFilter.MaxFilter(2 * stroke + 1)).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 90 else 0)
    out = Image.new('RGBA', big.size, (255, 255, 255, 0)); white = Image.new('RGBA', big.size, (255, 255, 255, 255))
    out = Image.composite(white, out, ring); out.alpha_composite(im, (pad, pad))
    out = shadow(out)
    return stack(out, label_pill(label)) if label else out


def framed(src, box, label=None, crop=None, border=10, radius=16):
    im = Image.open(A + src).convert('RGB')
    if crop:  # crop as fractions (x0,y0,x1,y1)
        W, H = im.size; im = im.crop((int(W * crop[0]), int(H * crop[1]), int(W * crop[2]), int(H * crop[3])))
    im = fit(im, (box[0] - 2 * border, box[1] - 2 * border))
    W, H = im.width + 2 * border, im.height + 2 * border
    card = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=radius, fill=(255, 255, 255, 255))
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=radius - 6, fill=255)
    card.paste(im, (border, border), m)
    card = shadow(card)
    return stack(card, label_pill(label)) if label else card


def wrap(d, text, f, maxw):
    lines = []
    for para in text.split('\n'):
        cur = ''
        for w in para.split():
            t = (cur + ' ' + w).strip()
            if d.textlength(t, font=f) <= maxw: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
    return lines


def meme(src, box, header=None, crop=None, texts=(), hsz=44):
    """modern meme: optional white header with black text; texts=[(x%,y%,text,size,style)] drawn on the image"""
    im = Image.open(A + src).convert('RGB')
    if crop:
        W, H = im.size; im = im.crop((int(W * crop[0]), int(H * crop[1]), int(W * crop[2]), int(H * crop[3])))
    d = ImageDraw.Draw(im)
    for (xp, yp, t, sz, style) in texts:
        f = inter(sz); lines = wrap(d, t, f, im.width * 0.42 if style != 'wide' else im.width * 0.9)
        lh = sz * 1.15; y = im.height * yp - lh * len(lines) / 2
        for ln in lines:
            if style == 'outline':
                d.text((im.width * xp, y), ln, font=f, fill='white', anchor='mt', stroke_width=max(3, sz // 12), stroke_fill='black')
            else:
                d.text((im.width * xp, y), ln, font=f, fill='black', anchor='mt')
            y += lh
    if header:
        W = im.width; f = inter(int(hsz * W / 700)); dd = ImageDraw.Draw(Image.new('RGB', (4, 4)))
        lines = wrap(dd, header, f, W * 0.9); lh = f.size * 1.2
        hh = int(lh * len(lines) + f.size * 0.9)
        canv = Image.new('RGB', (W, im.height + hh), 'white'); canv.paste(im, (0, hh))
        d2 = ImageDraw.Draw(canv); y = f.size * 0.45
        for ln in lines: d2.text((W * 0.05, y), ln, font=f, fill='black'); y += lh
        im = canv
    im = fit(im.convert('RGBA'), box)
    W, H = im.size
    card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, W - 1, H - 1], radius=14, fill=255)
    card.paste(im, (0, 0), m)
    return shadow(card)


CARDS = {
    'own_bike': lambda: sticker('own_cutout_rider-with-bike-at-lip.png', (560, 520)),
    'pumptrack': lambda: framed('photo_pump-track-rollers.jpg', (600, 420), 'Pump the rollers'),
    'brakes': lambda: framed('photo_mtb-handlebar-brake-levers.jpg', (580, 420), 'Brake before the run-in'),
    'fork': lambda: framed('photo_suspension-fork-marzocchi-bomber.jpg', (420, 520), 'Fork dives', crop=(0.05, 0.05, 0.95, 0.80)),
    'pedals': lambda: sticker('cutout_flat-platform-pedals.png', (520, 400), 'Heels down'),
    'muybridge': lambda: framed('photo_muybridge-standing-broad-jump-1887.jpg', (900, 260), 'Crouch first, then extend'),
    'tire': lambda: framed('photo_mtb-tire-tread.jpg', (520, 380), 'Tires + suspension compress'),
    'soak': lambda: framed('photo_rear-shock-coil.jpg', (520, 380), 'Soak it up like suspension'),
    'level': lambda: sticker('cutout_spirit-level.png', (600, 260), 'Bike stays level'),
    'newton': lambda: sticker('cutout_isaac-newton.png', (420, 520), 'Sir Isaac Newton approves'),
    'disc': lambda: sticker('cutout_disc-brake-rotor.png', (400, 400), 'Off the brakes'),
    'meme_drake': lambda: meme('meme_drake-hotline-bling.jpg', (560, 560), texts=[(0.75, 0.25, 'MORE SPEED', 92, 'plain'), (0.75, 0.75, 'PRELOAD + POP', 92, 'plain')]),
    'meme_same': lambda: meme('meme_theyre-the-same-picture.jpg', (520, 580), texts=[(0.25, 0.19, 'SPEED ON RUN 1', 50, 'plain'), (0.72, 0.19, 'SPEED ON RUN 5', 50, 'plain')]),
    'meme_pikachu': lambda: meme('meme_surprised-pikachu.jpg', (560, 560), crop=(0, 0.33, 1, 1), header='me: *yanks the bars*\nthe bike: *loops out*\nme:'),
    'meme_cinema': lambda: meme('meme_absolute-cinema.jpg', (600, 520), texts=[(0.5, 0.86, 'ABSOLUTE CINEMA', 64, 'outline')]),
    'meme_seagull': lambda: meme('meme_inhaling-seagull.jpg', (560, 520), crop=(0, 0.755, 1, 1), header='my wrists after landing in the flat:'),
    'meme_hannibal': lambda: meme('meme_who-killed-hannibal.jpg', (500, 580), texts=[(0.72, 0.05, 'me skipping preload', 62, 'outline'), (0.5, 0.86, 'why do I keep casing??', 62, 'outline')]),
    'meme_monkey': lambda: meme('meme_monkey-puppet.jpg', (580, 520), crop=(0, 0.36, 1, 1), header='me after "just a little more speed" landed me in the flat'),
    'meme_doge': lambda: meme('meme_buff-doge-vs-cheems.jpg', (620, 500), texts=[(0.27, 0.90, 'SOFT KNEES + ELBOWS', 50, 'plain'), (0.76, 0.90, 'LOCKED ARMS', 50, 'plain')]),
}

if __name__ == '__main__':
    import sys
    only = sys.argv[1:] or list(CARDS)
    for k in only:
        im = CARDS[k](); im.save(OUT + k + '.png'); print(k, im.size)
