"""Word-anchored B-roll / photo / meme / graphic overlays.

  python3 broll.py BASE.mp4 OUT.mp4 [--words words.json] [--overlays overlays.json] [--check]

overlays.json entries:
  {"card": "cards/meme_drake.png" | "html:h_speedarcs",
   "kind": "photo" | "meme" | "chapter" | "gfx"   (html defaults to gfx),
   "start": {"word": "answer"}, "end": {"word": "isnt", "at": "end", "offset": 0.3},
            ("after": "front" picks the first match after that word; "at" defaults to start/end)
   "side": "L" | "R" | "C",              (stills only; html cards carry their own layout)
   "marks": {"slow": {"word": "slow"}}}   (html only: internal beats, also tied to words)

Words are matched lowercase with punctuation stripped, walking forward through words.json with a
cursor, so a repeated word resolves to the next occurrence after the previous card. Re-time from
a new voice-over by regenerating words.json (align_vo.py); overlays.json does not change.
"""
import json, math, os, re, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
SAFE = dict(x0=96, x1=1824, y0=72, y1=740)       # captions live below y=760
WM = (1580, 55, 1840, 100)                        # 404.carvon watermark, top right
T_IN, T_OUT = 0.15, 0.15
MEME_MIN, MEME_MAX = 1.0, 2.2


def norm(w): return re.sub(r"[^\w']", '', w.lower()).replace("'", '')


def load_words(p):
    W = json.load(open(p))
    if W and isinstance(W[0], (list, tuple)): W = [dict(word=a, start=b, end=c) for a, b, c in W]
    return [dict(w=norm(x['word']), raw=x['word'], s=float(x['start']), e=float(x['end'])) for x in W]


class Cursor:
    def __init__(self, words): self.W, self.i = words, 0

    def find(self, a, frm):
        if a.get('after'):                       # disambiguate: first match after another word
            frm = self.find({'word': a['after']}, frm) + 1
        key = norm(a['word'])
        for j in range(frm, len(self.W)):
            if self.W[j]['w'] == key:
                return j
        raise SystemExit(f'anchor word "{a["word"]}" not found after word #{frm} '
                         f'("{" ".join(x["raw"] for x in self.W[frm:frm + 8])} ...")')

    def t(self, j, a, default):
        return (self.W[j]['s'] if a.get('at', default) == 'start' else self.W[j]['e']) + a.get('offset', 0.0)


def resolve(overlays, words):
    c = Cursor(words); out = []
    for o in overlays:
        js = c.find(o['start'], c.i)
        je = c.find(o['end'], js)
        s, e = c.t(js, o['start'], 'start'), c.t(je, o['end'], 'end')
        kind = o.get('kind', 'gfx' if o['card'].startswith('html:') else 'photo')
        if kind == 'meme': e = min(max(e, s + MEME_MIN), s + MEME_MAX)
        marks = {}
        for k, a in o.get('marks', {}).items():
            jm = c.find(a, js)
            marks[k] = max(0.0, c.t(jm, a, 'start') - s)
        text = ' '.join(x['raw'] for x in words[js:je + 1])
        out.append(dict(o, kind=kind, s=round(s, 3), e=round(e, 3), marks=marks, text=text,
                        id=re.sub(r'\W', '_', o['card'].split('/')[-1].replace('html:', '').rsplit('.', 1)[0])))
        c.i = je
    # unique ids
    seen = {}
    for r in out:
        n = seen.get(r['id'], 0); seen[r['id']] = n + 1
        if n: r['id'] += f'_{n + 1}'
    return out


def inter(a, b): return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def alpha_bbox(im):
    return im.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox()


# ---------- per-card animated alpha clips ----------
def ease_back(x, k=1.7):
    x -= 1; return 1 + (k + 1) * x ** 3 + k * x ** 2


def anim(t, dur, kind):
    """scale, dx, dy, alpha at time t (s) into a card of length dur"""
    a, s, dx, dy = 1.0, 1.0, 0.0, 0.0
    if t < T_IN:
        x = t / T_IN; a = x; s = 0.72 + 0.28 * ease_back(x)
    tout = dur - t
    if tout < T_OUT:
        x = max(0.0, tout / T_OUT); a = min(a, x); s *= 0.88 + 0.12 * x
    if kind == 'meme':
        # shake on arrival, then a dramatic punch-in
        if T_IN <= t < T_IN + 0.35:
            d = 1 - (t - T_IN) / 0.35
            dx, dy = 9 * d * math.sin(t * 95), 6 * d * math.cos(t * 81)
        p = min(1.0, max(0.0, (t - 0.45) / 0.12))
        s *= 1 + 0.07 * (p * p * (3 - 2 * p)) + 0.015 * t
    elif kind == 'chapter':
        s *= 1 + 0.015 * t / max(dur, 1)
    else:
        s *= 1 + 0.035 * t / max(dur, 1)          # slow drift so stills never sit dead
    return s, dx, dy, a


def encode(frames_iter, w, h, n, path):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{w}x{h}', '-r', str(FPS),
                          '-i', '-', '-frames:v', str(n), '-c:v', 'qtrle', path], stdin=subprocess.PIPE)
    for fr in frames_iter: p.stdin.write(fr.tobytes())
    p.stdin.close(); assert p.wait() == 0, path


def build_clip(src_frames, dur, kind, cw, ch, path, scale0=1.0):
    """src_frames: list of RGBA images (the last one is held). Output canvas cw x ch, card centered."""
    n = max(2, round(dur * FPS))

    def gen():
        for i in range(n):
            t = i / FPS
            im = src_frames[min(i, len(src_frames) - 1)]
            s, dx, dy, a = anim(t, dur, kind); s *= scale0
            w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
            fr = im.resize((w, h), Image.BICUBIC) if (w, h) != im.size else im.copy()
            if a < 1:
                fr.putalpha(fr.getchannel('A').point(lambda v: int(v * a)))
            cv = Image.new('RGBA', (cw, ch))
            cv.alpha_composite(fr, (round((cw - w) / 2 + dx), round((ch - h) / 2 + dy)))
            yield cv
    encode(gen(), cw, ch, n, path)


def place_still(im, side, kind):
    """fit scale + top-left of the canvas centre so the card (at its max zoom) stays in the safe area"""
    bb = alpha_bbox(im)
    vis_w, vis_h = bb[2] - bb[0], bb[3] - bb[1]
    grow = 1.10 if kind == 'meme' else 1.04
    maxw = 0.46 * (SAFE['x1'] - SAFE['x0']) if side != 'C' else SAFE['x1'] - SAFE['x0']
    sc = min(1.0, (SAFE['y1'] - SAFE['y0'] - 40) / (vis_h * grow), maxw / (vis_w * grow))
    vw, vh = vis_w * sc * grow, vis_h * sc * grow
    # visible-box offset from the image centre (bbox may be off-centre because of the drop shadow)
    ox = ((bb[0] + bb[2]) / 2 - im.width / 2) * sc; oy = ((bb[1] + bb[3]) / 2 - im.height / 2) * sc
    top = WM[3] + 10 if side == 'R' else SAFE['y0'] + 10
    cy = (top + SAFE['y1']) / 2 - 10
    cx = {'L': SAFE['x0'] + 30 + vw / 2, 'R': SAFE['x1'] - 30 - vw / 2, 'C': 960}[side]
    return sc, cx - ox, cy - oy, (cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2)


def main():
    args = sys.argv[1:]
    opt = lambda k, d: args[args.index(k) + 1] if k in args else d
    base, out = args[0], args[1]
    words = load_words(opt('--words', os.path.join(HERE, 'words.json')))
    ovs = json.load(open(opt('--overlays', os.path.join(HERE, 'overlays.json'))))
    reserved = json.load(open(os.path.join(HERE, 'base_overlays.json')))
    work = opt('--work', os.path.join(HERE, 'build'))
    os.makedirs(work + '/clips', exist_ok=True)
    R = resolve(ovs, words)

    # ---- html graphics: render with marks resolved from words
    import html_cards
    jobs = [(r['id'], r['card'][5:], r['marks'], None) for r in R if r['card'].startswith('html:')]
    boxes = html_cards.render(jobs, work + '/html') if '--check' not in args or '--render' in args else \
        {j[0]: json.load(open(f'{work}/html/{j[0]}/box.json')) for j in jobs}

    errs = []
    for r in R:
        if r['card'].startswith('html:'):
            b = boxes[r['id']]; c = b['card']
            r['vis'] = (c[0] - c[2] * .01, c[1] - c[3] * .01, c[0] + c[2] * 1.01, c[1] + c[3] * 1.01)
            r['xy'] = (b['x'] + b['w'] / 2, b['y'] + b['h'] / 2)
        else:
            im = Image.open(os.path.join(HERE, r['card'])).convert('RGBA')
            r['scale'], cx, cy, r['vis'] = place_still(im, r.get('side', 'R'), r['kind'])
            r['xy'] = (cx, cy)
        v = r['vis']
        if v[0] < SAFE['x0'] - 1 or v[2] > SAFE['x1'] + 1 or v[1] < SAFE['y0'] - 1 or v[3] > SAFE['y1'] + 1:
            errs.append(f"{r['id']}: outside safe area {tuple(round(x) for x in v)}")
        if inter(v, WM): errs.append(f"{r['id']}: covers the watermark")
        if r['e'] - r['s'] < 0.8: errs.append(f"{r['id']}: only {r['e'] - r['s']:.2f}s on screen")
    win = sorted([(r['s'], r['e'], r['id']) for r in R] + [(x['start'], x['end'], 'base:' + x['id']) for x in reserved])
    for a, b in zip(win, win[1:]):
        if b[0] < a[1] - 1e-3: errs.append(f'overlap: {a[2]} ({a[0]:.2f}-{a[1]:.2f}) and {b[2]} ({b[0]:.2f}-{b[1]:.2f})')
    gaps = [(a[1], b[0]) for a, b in zip(win, win[1:]) if b[0] - a[1] > 6.0]

    for r in R:
        print(f"{r['s']:7.2f}-{r['e']:6.2f} {r['e'] - r['s']:4.1f}s {r['kind']:7s} {r['id']:16s} | {r['text'][:70]}")
    print('gaps > 6s with nothing on top:', ', '.join(f'{a:.1f}-{b:.1f}' for a, b in gaps) or 'none')
    json.dump([{k: v for k, v in r.items() if k != 'marks' or v} for r in R], open(work + '/resolved.json', 'w'), indent=1)
    if errs:
        print('\n'.join('ERROR ' + e for e in errs)); sys.exit(1)
    if '--check' in args: return

    # ---- build clips
    for r in R:
        dur = r['e'] - r['s']; path = f"{work}/clips/{r['id']}.mov"; r['clip'] = path
        if r['card'].startswith('html:'):
            b = boxes[r['id']]; d = f"{work}/html/{r['id']}"
            frames = [Image.open(f'{d}/f{i:04d}.png').convert('RGBA') for i in range(b['frames'])]
            cw, ch = b['w'] + 60, b['h'] + 60
            build_clip(frames, dur, r['kind'], cw, ch, path)
        else:
            im = Image.open(os.path.join(HERE, r['card'])).convert('RGBA')
            g = 1.16 if r['kind'] == 'meme' else 1.08
            cw, ch = int(im.width * r['scale'] * g) + 40, int(im.height * r['scale'] * g) + 40
            build_clip([im], dur, r['kind'], cw, ch, path, scale0=r['scale'])
        r['pos'] = (round(r['xy'][0] - cw / 2), round(r['xy'][1] - ch / 2))
        print('clip', r['id'], f'{dur:.2f}s', (cw, ch), r['pos'])

    # ---- composite: one input per card, offset to its start word, enabled only between start and end
    cmd = ['ffmpeg', '-v', 'error', '-stats', '-y', '-i', base]
    fg, last = [], '0:v'
    for i, r in enumerate(R, 1):
        cmd += ['-i', r['clip']]
        fg.append(f"[{i}:v]setpts=PTS-STARTPTS+{r['s']:.3f}/TB[c{i}];"
                  f"[{last}][c{i}]overlay={r['pos'][0]}:{r['pos'][1]}:eof_action=pass:enable='between(t,{r['s']:.3f},{r['e']:.3f})'[v{i}]")
        last = f'v{i}'
    fg.append(f'[{last}]format=yuv420p[vout]')
    cmd += ['-filter_complex', ';'.join(fg), '-map', '[vout]', '-map', '0:a', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19',
            '-c:a', 'copy', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
