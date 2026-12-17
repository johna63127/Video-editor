"""Teleprompter guide for recording the Short's voice-over.

Plays the Short with a script panel on top: the current line big, its words turning yellow at the pace to read
them, the next line underneath, "stay quiet" while the on-camera clip plays, and a 3-2-1 count-in.
Play it on a laptop/tablet with headphones and record on your phone.

    python3 make_vo_guide.py SHORT.mp4 OUT.mp4 [--words short_words.json]
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, PRE = 1080, 1920, 30, 3.0          # pre-roll count-in seconds
PW, PH = 1080, 820                            # panel area at the top
YEL, WHITE, GREY, RED = (255, 214, 0), (255, 255, 255), (150, 150, 150), (255, 90, 90)


def font(size, wght=800):
    f = ImageFont.truetype(os.path.join(HERE, 'fonts', 'Montserrat-wght.ttf'), size)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f


F_HEAD, F_LINE, F_NEXT, F_BIG = font(34, 700), font(66, 800), font(40, 600), font(260, 800)


def lines_from(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if w['word'].endswith(('.', ':', '?', '!')):
            out.append(cur); cur = []
    if cur: out.append(cur)
    merged = []                                 # glue very short lines ("Seriously.") onto the one before
    for l in out:
        same = merged and l[0]['src'] == merged[-1][0]['src']
        if same and (l[0]['src'] == 'on-camera' or (l[0]['start'] - merged[-1][-1]['end'] < 0.3 and len(l) <= 4)):
            merged[-1] = merged[-1] + l
        else:
            merged.append(l)
    return [dict(words=l, start=l[0]['start'], end=l[-1]['end'], cam=l[0]['src'] == 'on-camera') for l in merged]


def wrap(d, words, f, maxw):
    rows, row = [], []
    for w in words:
        test = ' '.join(x['word'] for x in row + [w])
        if row and d.textlength(test, font=f) > maxw:
            rows.append(row); row = [w]
        else:
            row.append(w)
    if row: rows.append(row)
    return rows


def panel(t, L):
    """Overlay for Short time t (negative = count-in)."""
    im = Image.new('RGBA', (PW, PH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 30, PW - 30, PH - 30), 36, fill=(0, 0, 0, 238))
    vo = [l for l in L if not l['cam']]
    if t < 0:
        n = int(-t) + 1
        d.text((PW / 2, 120), 'Start recording, then press play', font=F_HEAD, fill=WHITE, anchor='mm')
        d.text((PW / 2, 400), str(n), font=F_BIG, fill=YEL, anchor='mm')
        d.text((PW / 2, 620), 'first line:', font=F_NEXT, fill=GREY, anchor='mm')
        for j, row in enumerate(wrap(d, vo[0]['words'], F_NEXT, PW - 160)):
            d.text((PW / 2, 680 + 52 * j), ' '.join(w['word'] for w in row), font=F_NEXT, fill=WHITE, anchor='mm')
        return im
    cur = next((l for l in L if l['start'] - 0.05 <= t <= l['end'] + 0.35), None)
    nxt = next((l for l in L if l['start'] > t and l is not cur), None)
    k = vo.index(cur) + 1 if cur in vo else (vo.index(nxt) + 1 if nxt in vo else len(vo))
    d.text((70, 75), 'ON CAMERA' if cur and cur['cam'] else f'LINE {k}/{len(vo)}', font=F_HEAD,
           fill=RED if cur and cur['cam'] else GREY, anchor='lm')
    d.text((PW - 70, 75), f'0:{t:04.1f}', font=F_HEAD, fill=GREY, anchor='rm')
    y = 160
    if cur and cur['cam']:
        d.text((PW / 2, 250), "You're on camera:", font=F_LINE, fill=RED, anchor='mm')
        d.text((PW / 2, 340), 'stay quiet', font=F_LINE, fill=RED, anchor='mm')
        y = 430
    elif cur:
        for row in wrap(d, cur['words'], F_LINE, PW - 160):
            x = 80
            for w in row:
                col = YEL if t >= w['start'] else WHITE
                d.text((x, y), w['word'], font=F_LINE, fill=col)
                x += d.textlength(w['word'] + ' ', font=F_LINE)
            y += 88
        frac = min(1, max(0, (t - cur['start']) / max(0.1, cur['end'] - cur['start'])))
        d.rounded_rectangle((80, y + 14, PW - 80, y + 30), 8, fill=(70, 70, 70, 255))
        d.rounded_rectangle((80, y + 14, 80 + (PW - 160) * frac, y + 30), 8, fill=YEL)
        y += 70
    else:
        wait = nxt['start'] - t if nxt else 0
        d.text((PW / 2, 230), 'get ready' + (f'  {wait:.1f}s' if nxt else ''), font=F_LINE, fill=GREY, anchor='mm')
        y = 330
    if nxt and not (cur is None and nxt is None):
        label = 'NEXT:  ' + ("(you on camera, stay quiet)" if nxt['cam'] else '')
        d.text((80, y), label, font=F_NEXT, fill=GREY)
        if not nxt['cam']:
            y += 56
            for row in wrap(d, nxt['words'], F_NEXT, PW - 160)[:3]:
                d.text((80, y), ' '.join(w['word'] for w in row), font=F_NEXT,
                       fill=WHITE if cur is None else GREY)
                y += 52
    elif cur is None and nxt is None:
        d.text((PW / 2, 420), 'done, stop recording', font=F_LINE, fill=YEL, anchor='mm')
    return im


def main():
    a = sys.argv[1:]
    src, out = a[0], a[1]
    words = json.load(open(a[a.index('--words') + 1] if '--words' in a else os.path.join(HERE, 'short_words.json')))
    L = lines_from(words)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                               capture_output=True, text=True).stdout) + 1.0
    N = int((PRE + dur) * FPS)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', src,
           '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{PW}x{PH}', '-r', str(FPS), '-i', '-',
           '-filter_complex',
           f'[0:v]tpad=start_duration={PRE}:start_mode=clone:stop_duration=1:stop_mode=clone,'
           f'eq=brightness=-0.08[b];[b][1:v]overlay=0:0:shortest=1[v];'
           f'[0:a]adelay={int(PRE * 1000)}|{int(PRE * 1000)},apad[a]',
           '-map', '[v]', '-map', '[a]', '-t', f'{N / FPS:.3f}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(N):
        t = i / FPS - PRE
        im = panel(t, L)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    print('wrote', out)


if __name__ == '__main__':
    main()
