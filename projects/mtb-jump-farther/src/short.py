"""YouTube Short (1080x1920) cut from the jump-farther footage: "Stop yanking your bars".

  python3 short.py OUT.mp4 [--words short_words.json] [--vo my_vo.wav]

Picture: SEGS below (source clip, in/out, speed, crop). 4K side cams are cropped to 9:16 and follow
the rider with the same tracks as the long form; vertical clips are used full frame.
Text: captions (2-3 words, keywords in yellow) come from short_words.json, cards from CARDS, both
anchored to words. Until the voice-over exists the VO words are estimated from SHORT_VO.md windows;
your on-camera line uses its real timing. After recording:
  python3 align_vo.py my_vo.wav --out vo_words.json      (VO recorded from t=0 of the Short)
  python3 short.py OUT.mp4 --vo my_vo.wav --words vo_words.json
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
U = '/root/.claude/uploads/a58a7ea5-0052-5e32-a878-1b54e8932e91/'
SRC = {
    'J1': (U + '19fdafcf-IMG_8927.mov', 'land'), 'J2': (U + 'ac4f390d-IMG_8926.mov', 'land'),
    'STAND': (U + '7cd739d0-IMG_8925.mp4', 'land'), 'POV': (U + 'df542a6f-IMG_8921.mp4', 'vert'),
    'VPJ': (U + '3dea985f-PXL_20261210_223156980.mov', 'vert'), 'HIP': (U + '68eaab66-PXL_20261210_224144616.mov', 'vert'),
    'COMP': (U + 'bc780e27-copy_CD6776EA-39E4-4E87-A31E-BDAFAE3C4A85.mov', 'vert'),
}
MUSIC = os.environ.get('MUSIC', '/tmp/claude-0/s/472687603859/scratchpad/music/bed.wav')  # Mixkit, 120 BPM
MUSIC_IN = 18.74            # start on the drop
TRACK = {   # rider position in the 4K side cams: (source s, x, y) as fractions of the frame
    'J1': [(0.0, .90, .60), (0.3, .80, .64), (0.5, .71, .64), (0.7, .64, .60), (0.9, .57, .53),
           (1.1, .49, .49), (1.3, .43, .49), (1.5, .37, .55), (1.7, .25, .66), (1.9, .15, .74), (2.1, .05, .80)],
    'J2': [(2.3, .96, .71), (2.5, .88, .73), (2.7, .78, .74), (2.9, .68, .72), (3.0, .63, .68),
           (3.2, .56, .59), (3.4, .47, .52), (3.6, .40, .53), (3.8, .31, .61), (4.0, .17, .70),
           (4.2, .07, .75), (4.4, 0.0, .80)],
}
W, H, FPS = 1080, 1920, 30
GRADE = ('eq=contrast=1.06:saturation=1.08:gamma=0.98,'
         'colorbalance=rs=-0.03:bs=0.035:bm=-0.01:rh=0.04:gh=0.01:bh=-0.04,'
         "curves=all='0/0.035 0.25/0.23 0.5/0.5 0.78/0.8 1/0.96',vignette=angle=PI/5")

# ---- picture: one row per shot -------------------------------------------------------------
# z = zoom of the 9:16 window (1 = full source height); cx = fixed centre if not tracked
SEGS = [
    dict(src='J1', ss=0.55, out=1.21, speed=0.3, track=True, z=1.15),           # hook: takeoff slow-mo
    dict(src='J2', ss=2.30, out=3.60, track=True, z=1.15, nat=0.7),             # real-speed takeoff
    dict(src='HIP', ss=0.90, out=2.60, speed=0.5),                              # legs, not arms
    dict(src='STAND', ss=5.70, out=8.45, cx=0.47, z=1.0, nat=4.0, voice=True),  # your on-camera line
    dict(src='STAND', ss=8.45, out=10.75, cx=0.48, cy=0.42, z=1.25, nat=4.0, voice=True),  # punch-in
    dict(src='J2', ss=2.30, out=4.40, speed=3.0, reverse=True, track=True, z=1.15),          # rewind
    dict(src='J1', ss=1.25, out=1.85, speed=0.3, track=True, z=1.15),           # yank -> loop out
    dict(src='VPJ', ss=7.50, out=9.25, speed=0.5),
    dict(src='COMP', ss=2.00, out=4.00, nat=0.6),                               # drive through feet
    dict(src='J2', freeze=3.20, dur=2.0, track=True, z=1.3),                    # freeze + callout
    dict(src='J2', ss=3.20, out=3.95, speed=0.3, track=True, z=1.3),
    dict(src='J1', ss=0.00, out=2.20, track=True, z=1.15, nat=0.8),             # both wheels, level
    dict(src='HIP', ss=0.90, out=3.70, nat=0.7),
    dict(src='POV', ss=9.50, out=11.90, nat=0.6),                               # loop line -> hook
]

# ---- text -----------------------------------------------------------------------------------
HOOK = ('WHY YOU', 'LOOP OUT', 0.0, 2.2)          # top text for the first 2 s (not the spoken words)
KEY = {'legs', 'arms', 'yank', 'yanking', 'loop', 'feet', 'hips', 'level', 'bars', 'one', 'thing'}
# cards: (image builder, start word, end word, y centre)   words matched like broll.py, in order
CARDS = [
    ('legs', ('pop', None), ('arms', 'end'), 560),
    ('loop', ('yanking', None), ('out', 'end'), 560),
    ('feet', ('hips', None), ('up', 'end'), 520),
    ('level', ('bike', None), ('level', 'end'), 560),
]


def mont(sz, wt=800):
    f = ImageFont.truetype(os.path.join(HERE, 'fonts', 'Montserrat-wght.ttf'), sz)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f


def norm(w): return re.sub(r"[^\w]", '', w.lower())


def text_img(lines, sz=86, stroke=9, pad=30):
    """lines: [[(text, colour), ...], ...] -> RGBA, centred"""
    f = mont(sz)
    d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    rows = [(sum(d.textlength(t, font=f) for t, _ in ln), ln) for ln in lines]
    lh = int(sz * 1.12)
    im = Image.new('RGBA', (int(max(w for w, _ in rows)) + 2 * pad, lh * len(rows) + 2 * pad))
    dr = ImageDraw.Draw(im)
    for i, (w, ln) in enumerate(rows):
        x = (im.width - w) / 2
        for t, c in ln:
            dr.text((x, pad + i * lh), t, font=f, fill=c, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
            x += d.textlength(t, font=f)
    return im


SYM = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def panel(rows, sz=64, width=860):
    """dark rounded card like the long-form graphics; rows: [[(text, colour)], ...]"""
    f = mont(sz); fs = ImageFont.truetype(SYM, sz); lh = int(sz * 1.3); pad = 44
    im = Image.new('RGBA', (width, lh * len(rows) + 2 * pad))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([0, 0, width - 1, im.height - 1], 34, fill=(14, 14, 14, 215))
    for i, ln in enumerate(rows):
        x = pad
        for t, c in ln:
            ff = fs if t.strip() in ('✓', '✗') else f
            dr.text((x, pad + i * lh), t, font=ff, fill=c); x += dr.textlength(t, font=ff)
    return im


WH, YL, GR, RD = (255, 255, 255, 255), (242, 193, 78, 255), (124, 217, 146, 255), (255, 107, 94, 255)
CARD_IMG = {
    'legs': lambda: panel([[('✓ ', GR), ('LEGS', WH)], [('✗ ', RD), ('ARMS', WH)]], sz=96, width=520),
    'loop': lambda: panel([[('YANK THE BARS', WH)], [('→ WEIGHT BACK', YL)], [('→ LOOP OUT', RD)]], sz=62, width=640),
    'feet': lambda: panel([[('DRIVE THROUGH', WH)], [('YOUR FEET', GR)], [('ARMS JUST FOLLOW', YL)]], sz=62, width=700),
    'level': lambda: panel([[('✓ ', GR), ('SAME ARC', WH)], [('✓ ', GR), ('BIKE STAYS LEVEL', WH)]], sz=58, width=760),
}


# ---- rendering --------------------------------------------------------------------------------
def pw(kf, T):
    e = f'{kf[-1][1]:.4f}'
    for (t0, v0), (t1, v1) in reversed(list(zip(kf[:-1], kf[1:]))):
        e = f'if(lt({T},{t1:.4f}),({v0:.4f}+({v1 - v0:.4f})*(({T})-{t0:.4f})/{t1 - t0:.4f}),{e})'
    return f'if(lt({T},{kf[0][0]:.4f}),{kf[0][1]:.4f},{e})'


def seg_dur(s):
    if s.get('freeze') is not None: return s['dur']
    return round((s['out'] - s['ss']) / s.get('speed', 1.0) * FPS) / FPS


def render_seg(i, s, tmp):
    path, orient = SRC[s['src']]
    D = seg_dur(s); fz = s.get('freeze'); ss = fz if fz is not None else s['ss']
    N = max(1, round((D if fz is not None else s['out'] - s['ss']) * FPS))
    head = f'[0:v]setpts=PTS-STARTPTS,fps={FPS}'
    head += f',trim=end_frame=1,loop=loop={N - 1}:size=1:start=0,setpts=N/{FPS}/TB' if fz is not None else f',trim=end_frame={N}'
    z = s.get('z', 1.0)
    if orient == 'land':
        T = f'(t+{ss:.4f})' if fz is None else f'{ss:.4f}'
        if s.get('track'):
            kf = TRACK[s['src']]
            CX, CY = pw([(a, b) for a, b, c in kf], T), pw([(a, c) for a, b, c in kf], T)
        else:
            CX, CY = f"{s.get('cx', .5)}", f"{s.get('cy', .5)}"
        crop = (f"crop=w=trunc(ih/{z}*9/16/2)*2:h=trunc(ih/{z}/2)*2:"
                f"x='max(0,min(iw-ow,({CX})*iw-ow/2))':y='max(0,min(ih-oh,({CY})*ih-oh/2))'")
        v = f'{head},{crop},scale={W}:{H}:flags=lanczos'
        if 'STAND' in s['src']: v += ',unsharp=5:5:0.6'
    else:
        v = f'{head},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}:(iw-{W})*{s.get("cx", .5)}:(ih-{H})/2'
        if z != 1.0: v += f',scale={int(W * z)}:{int(H * z)},crop={W}:{H}'
    if s.get('reverse'): v += ',reverse,setpts=PTS-STARTPTS'
    sp = s.get('speed', 1.0)
    if fz is None and sp > 1: v += f',setpts={1 / sp:.5f}*PTS,fps={FPS}'
    elif fz is None and sp < 1:
        k = 1 / sp
        v += f',minterpolate=fps={FPS * k:.4f}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts={k:.5f}*PTS,fps={FPS}'
    v += f',{GRADE},trim=end_frame={round(D * FPS)},setsar=1,format=yuv420p[v]'
    nat = s.get('nat') if sp == 1.0 and fz is None and not s.get('reverse') else None
    if nat:
        a = f'[0:a]asetpts=PTS-STARTPTS,atrim=0:{D:.3f}'
        if s.get('voice'): a += ',highpass=f=110,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:makeup=2'
        a += f',volume={nat},apad,atrim=0:{D:.3f},aformat=sample_rates=48000:channel_layouts=stereo[a]'
    else:
        a = f'anullsrc=r=48000:cl=stereo,atrim=0:{D:.3f}[a]'
    out = f'{tmp}/s{i:02d}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.3f}', '-i', path, '-filter_complex', v + ';' + a,
                    '-map', '[v]', '-map', '[a]', '-t', f'{D:.3f}', '-r', str(FPS), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '16', '-c:a', 'pcm_s16le', '-ar', '48000', out], check=True)
    return out


def words_for(segs, wpath):
    W_ = json.load(open(wpath))
    if W_ and isinstance(W_[0], list): W_ = [dict(word=a, start=b, end=c) for a, b, c in W_]
    return W_


def chunks(words, maxw=3):
    """2-3 word captions, breaking after punctuation"""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or re.search(r'[.,:?!]$', w['word']) or (len(cur) == 2 and len(w['word']) > 7):
            out.append(cur); cur = []
    if cur: out.append(cur)
    res = []
    for i, c in enumerate(out):
        nxt = out[i + 1][0]['start'] if i + 1 < len(out) else c[-1]['end'] + 0.4
        res.append((c, c[0]['start'], min(nxt, c[-1]['end'] + 0.6)))
    return res


def find(words, key, frm):
    for j in range(frm, len(words)):
        if norm(words[j]['word']) == key: return j
    raise SystemExit(f'card anchor "{key}" not found')


def main():
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    out = a[0]
    words = words_for(SEGS, opt('--words', os.path.join(HERE, 'short_words.json')))
    vo = opt('--vo', None)
    tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR_SHORT', '/tmp/claude-0/s/472687603859/scratchpad/short'))
    with ThreadPoolExecutor(4) as ex:
        files = list(ex.map(lambda p: render_seg(*p, tmp), enumerate(SEGS)))
    open(f'{tmp}/list.txt', 'w').write(''.join(f"file '{f}'\n" for f in files))
    total = sum(seg_dur(s) for s in SEGS)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list.txt', '-c', 'copy',
                    f'{tmp}/cut.mov'], check=True)
    # voice windows (your on-camera line) -> duck the music under them
    t, duck = 0.0, []
    for s in SEGS:
        if s.get('voice'): duck.append((t, t + seg_dur(s)))
        t += seg_dur(s)

    # overlays: hook text, cards, captions -> PNGs with time windows
    ov = []
    hk = text_img([[(HOOK[0], WH)], [(HOOK[1], YL)]], sz=118, stroke=11)
    ov.append((hk, HOOK[2], HOOK[3], 'pop', 330))
    cur = 0
    for name, (sw, _), (ew, _), y in CARDS:
        js = find(words, sw, cur); je = find(words, ew, js); cur = je
        ov.append((CARD_IMG[name](), words[js]['start'], words[je]['end'] + 0.35, 'pop', y))
    for c, s0, s1 in chunks(words):
        ln = []
        for k, w in enumerate(c):
            txt = w['word'].upper().strip() + (' ' if k < len(c) - 1 else '')
            ln.append((txt, YL if norm(w['word']) in KEY else WH))
        ov.append((text_img([ln], sz=84), s0, s1, 'cap', 1230))
    inputs, fg, last = ['-i', f'{tmp}/cut.mov'], [], '0:v'
    for i, (im, s0, s1, kind, yc) in enumerate(ov, 1):
        p = f'{tmp}/o{i:03d}.png'; im.save(p)
        x, y = (W - im.width) // 2, int(yc - im.height / 2)
        inputs += ['-loop', '1', '-framerate', str(FPS), '-t', f'{s1 - s0 + 0.1:.3f}', '-i', p]
        if kind == 'pop':   # 0.15 s pop in (scale up from 75 %), 0.12 s fade out
            fg.append(f"[{i}:v]format=rgba,scale=w='iw*min(1,0.75+0.25*t/0.15)':h=-1:eval=frame,"
                      f"fade=t=out:st={max(0, s1 - s0 - 0.12):.3f}:d=0.12:alpha=1,setpts=PTS-STARTPTS+{s0:.3f}/TB[o{i}]")
            fg.append(f"[{last}][o{i}]overlay=x='{W // 2}-w/2':y='{yc}-h/2':eval=frame:eof_action=pass:enable='gte(t,{s0:.3f})*lt(t,{s1:.3f})'[v{i}]")
        else:
            fg.append(f'[{i}:v]format=rgba,setpts=PTS-STARTPTS+{s0:.3f}/TB[o{i}]')
            fg.append(f"[{last}][o{i}]overlay=x={x}:y={y}:eof_action=pass:enable='gte(t,{s0:.3f})*lt(t,{s1:.3f})'[v{i}]")
        last = f'v{i}'
    fg.append(f'[{last}]format=yuv420p[vout]')
    n = len(ov) + 1
    inputs += ['-ss', f'{MUSIC_IN}', '-i', MUSIC]
    dk = '+'.join(f'between(t,{a0:.2f},{b0:.2f})' for a0, b0 in duck) or '0'
    fg.append(f"[{n}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume='if({dk},0.12,0.55)':eval=frame,"
              f"afade=t=in:d=0.05,afade=t=out:st={total - 0.25:.3f}:d=0.25[mus]")
    mix = ['[0:a]', '[mus]']
    if vo:
        inputs += ['-i', vo]
        fg.append(f'[{n + 1}:a]volume=1.0,apad,atrim=0:{total:.3f}[vo]'); mix.append('[vo]')
    fg.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,alimiter=limit=0.9[aout]")
    script = f'{tmp}/fg.txt'; open(script, 'w').write(';\n'.join(fg))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex_script', script, '-map', '[vout]', '-map', '[aout]',
                    '-t', f'{total:.3f}', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    print('wrote', out, round(total, 2), 's')


if __name__ == '__main__':
    main()
