"""YouTube Short (1080x1920) cut from the jump-farther footage: "Stop yanking your bars".

  python3 short.py OUT.mp4 [--words short_words.json] [--vo my_vo.wav] [--freezes DIR]

Look: classic Shorts, made by hand rather than by template. A white box hook at the top, bold 2-3 word
captions that pop on, marker circles and arrows drawn on freeze frames, a skull emoji for the punchline,
and natural phone colour (no grade, no vignette). Slow motion blends real frames instead of inventing
new ones, so wheels don't warp.

Everything on screen is anchored to words in short_words.json. Until the voice-over exists the VO
words are estimated from SHORT_VO.md; your on-camera line uses its real timing. After recording:
  python3 align_vo.py my_vo.wav --out vo_words.json      (VO recorded from 0:00 of the Short)
  python3 short.py OUT.mp4 --vo my_vo.wav --words vo_words.json
--freezes DIR writes the annotated freeze frames only, to check marker placement.
"""
import json, math, os, random, re, subprocess, sys, tempfile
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
# colour: phone footage as shot, just a touch of contrast. The on-camera clip gets the red pulled out of
# the skin (cold cheeks + the old warm grade made you look sunburnt).
LOOK = 'eq=contrast=1.04:saturation=1.0'
# STAND is 720p and gets upscaled ~2.7x: denoise first, then CAS sharpen (cleaner than unsharp),
# lift exposure a touch for the overcast light, keep skin neutral (no red push).
LOOK_STAND = ('hqdn3d=1.5:1.5:4:4,huesaturation=hue=8:saturation=-0.12:colors=r+m:strength=2,colorbalance=rm=-0.04:rh=-0.02:gm=0.01:bh=-0.01,'
              'eq=brightness=0.025:gamma=1.06:contrast=0.98:saturation=0.97,cas=0.55')

# ---- picture --------------------------------------------------------------------------------
# z = zoom of the 9:16 window (1 = full source height). freeze = hold that source frame for dur seconds;
# ann = marker drawings on a freeze, each shown from its word on.
SEGS = [
    dict(src='HIP', ss=1.10, out=2.80, z=1.3, cx=0.55, cy=0.30),                     # hook: a jump not used again, real speed
    dict(src='J2', ss=2.30, out=3.00, track=True, z=1.15, nat=0.7),
    dict(src='J2', freeze=3.20, dur=3.0, track=True, z=1.3, ann=[('legs', 'legs'), ('arms', 'arms')]),
    dict(src='STAND', ss=5.70, out=8.45, cx=0.47, nat=5.1, voice=True),               # your line
    dict(src='STAND', ss=8.45, out=10.75, cx=0.50, cy=0.42, z=1.08, nat=5.1, voice=True),  # gentle punch-in: 720p source, more zoom = mush
    dict(src='J1', ss=0.30, out=0.78, track=True, z=1.3, nat=0.7),                    # yank -> front up
    dict(src='J1', freeze=0.78, dur=2.8, track=True, z=1.3, ann=[('frontup', 'goes')]),
    dict(src='VPJ', ss=7.50, out=9.20, nat=0.6),
    dict(src='COMP', ss=2.00, out=4.00, reverse=True),   # the COMP file is itself reversed footage (bike faces left, travels right): reverse = real time
    dict(src='J2', freeze=3.05, dur=2.05, track=True, z=1.3, ann=[('push', 'feet'), ('hipsup', 'hips')]),
    dict(src='J2', ss=3.05, out=4.40, track=True, z=1.3),                            # real speed: 30 fps sources can't do smooth slow-mo
    dict(src='VPJ', ss=4.80, out=6.10, nat=0.6),     # other angle: cutting J2 -> J1 (same camera) looked like a rewind
    dict(src='J1', freeze=1.30, dur=1.6, track=True, z=1.3, ann=[('level', 'bike')]),
    dict(src='J1', ss=1.30, out=2.20, track=True, z=1.3, nat=0.8),
    dict(src='POV', ss=9.50, out=11.90, nat=0.6),                                     # loop line -> hook
]

# ---- text -----------------------------------------------------------------------------------
HOOK = ('why you keep looping out', None, 0.0, 2.4)   # white box at the top, first 2.4 s
KEY = {'yanking', 'legs', 'arms', 'loop', 'feet', 'hips', 'level'}   # few yellow words: busier reads as template
WH, YL, GR, RD = (255, 255, 255, 255), (255, 214, 10, 255), (60, 220, 90, 255), (255, 59, 48, 255)
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
POPS = []   # no emoji pops: they read as AI template                    # emoji pops on the punchline word: (emoji, word, seconds, y)


def mont(sz, wt=800):
    f = ImageFont.truetype(os.path.join(HERE, 'fonts', 'Montserrat-wght.ttf'), sz)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f


def norm(w): return re.sub(r"[^\w]", '', w.lower())


def emoji(ch, size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new('RGBA', (136, 128))
    ImageDraw.Draw(im).text((0, 0), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((size, round(size * im.height / im.width)), Image.LANCZOS)


def caption_img(words, sz=84, stroke=9, pad=24):
    f = mont(sz); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    parts = [(w.upper() + (' ' if i < len(words) - 1 else ''), YL if norm(w) in KEY else WH) for i, w in enumerate(words)]
    w = int(sum(d.textlength(t, font=f) for t, _ in parts))
    im = Image.new('RGBA', (w + 2 * pad, int(sz * 1.25) + 2 * pad)); dr = ImageDraw.Draw(im); x = pad
    for t, c in parts:
        dr.text((x, pad), t, font=f, fill=c, stroke_width=stroke, stroke_fill=(0, 0, 0, 255)); x += d.textlength(t, font=f)
    return im


def hook_img(text, emo):
    """the native white text box (sentence case, black text), like the in-app Shorts text tool"""
    f = mont(58, 700); d = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    tw = d.textlength(text, font=f); e = emoji(emo, 62) if emo else None; padx, pady = 30, 20
    im = Image.new('RGBA', (int(tw + (e.width + 12 if e else 0) + 2 * padx), 58 + 2 * pady + 14))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 20, fill=(255, 255, 255, 255))
    dr.text((padx, pady - 2), text, font=f, fill=(0, 0, 0, 255))
    if e: im.alpha_composite(e, (int(padx + tw + 12), (im.height - e.height) // 2))
    return im


# ---- hand-drawn markers (drawn on the freeze frame, so they zoom with it) ------------------------
def _stroke(d, pts, col, w):
    d.line(pts, fill=(0, 0, 0, 150), width=w + 8, joint='curve')            # soft dark edge
    d.line(pts, fill=col, width=w, joint='curve')
    for p in (pts[0], pts[-1]):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)


def m_circle(d, cx, cy, rx, ry, col, seed=1, w=13):
    rnd = random.Random(seed); pts = []
    a0 = rnd.uniform(0, 6.28)
    for k in range(80):                                   # 1.12 turns, wobbly, like a quick marker loop
        a = a0 + 2 * math.pi * 1.12 * k / 79
        r = 1 + 0.06 * math.sin(3 * a + seed) + rnd.uniform(-0.012, 0.012) + 0.05 * k / 79
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    _stroke(d, pts, col, w)


def m_arrow(d, p0, p1, bend, col, w=13, head=46):
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2 - bend * (y1 - y0), (y0 + y1) / 2 + bend * (x1 - x0)
    pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1)
           for t in [i / 30 for i in range(31)]]
    _stroke(d, pts, col, w)
    ang = math.atan2(y1 - pts[-4][1], x1 - pts[-4][0])
    for s in (-1, 1):
        _stroke(d, [(x1, y1), (x1 - head * math.cos(ang + s * 0.5), y1 - head * math.sin(ang + s * 0.5))], col, w)


def m_text(im, text, x, y, col, sz=74, rot=-5, emo=None):
    f = mont(sz); d = ImageDraw.Draw(Image.new('RGBA', (1, 1))); tw = int(d.textlength(text, font=f))
    e = emoji(emo, int(sz * 1.05)) if emo else None
    t = Image.new('RGBA', (tw + 40 + (e.width + 12 if e else 0), int(sz * 1.5) + 20))
    ImageDraw.Draw(t).text((20, 10), text, font=f, fill=col, stroke_width=9, stroke_fill=(0, 0, 0, 255))
    if e: t.alpha_composite(e, (tw + 32, (t.height - e.height) // 2))
    t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(t, (int(x - t.width / 2), int(y - t.height / 2)))


def m_dashed(d, p0, p1, col, w=10, dash=34, gap=22):
    (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L; s = 0
    while s < L:
        e = min(L, s + dash)
        _stroke(d, [(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)], col, w); s = e + gap


# positions are in the 1080x1920 freeze frame (checked with --freezes)
def ann_layer(name):
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    if name == 'legs':      # J2 @3.20: legs driving the bike up the lip
        m_circle(d, 560, 925, 175, 125, GR, seed=3)
    elif name == 'arms':    # ...arms just along for the ride
        m_circle(d, 545, 705, 150, 80, RD, seed=7)
    elif name == 'frontup':  # J1 @0.78: the front wheel coming up
        m_circle(d, 272, 930, 125, 125, RD, seed=5); m_arrow(d, (470, 1060), (300, 700), 0.35, RD)
    elif name == 'push':    # J2 @3.05: push down through the feet
        m_arrow(d, (395, 880), (470, 1135), -0.12, GR)
    elif name == 'hipsup':
        m_arrow(d, (760, 900), (820, 610), 0.15, GR)
    elif name == 'level':   # J1 @1.30: both wheels on one line
        m_dashed(d, (110, 1088), (960, 1094), WH)
    return im


# ---- rendering --------------------------------------------------------------------------------
def pw(kf, T):
    e = f'{kf[-1][1]:.4f}'
    for (t0, v0), (t1, v1) in reversed(list(zip(kf[:-1], kf[1:]))):
        e = f'if(lt({T},{t1:.4f}),({v0:.4f}+({v1 - v0:.4f})*(({T})-{t0:.4f})/{t1 - t0:.4f}),{e})'
    return f'if(lt({T},{kf[0][0]:.4f}),{kf[0][1]:.4f},{e})'


# The talking clip, AI-upscaled by make_stand_sr.py (region x 390-840 of the 720p frame, source time from 5.6 s).
# If it's there, STAND segments read from it; crop centres are remapped into the region.
STAND_SR = os.path.join(HERE, 'build', 'stand_sr.mp4' if '--sr' in sys.argv else 'stand_plain.mp4')
_CLEAN = os.path.join(HERE, 'build', 'stand_clean.wav')
if '--sr' not in sys.argv and not os.path.exists(STAND_SR) and os.path.exists(_CLEAN):
    # same region and size as the AI version (x 390-840, x4), plain lanczos, with the DPDFNet-cleaned voice
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '5.6', '-t', '5.3', '-i', SRC['STAND'][0], '-i', _CLEAN,
                    '-map', '0:v', '-map', '1:a', '-vf', 'crop=450:720:390:0,scale=1800:2880:flags=lanczos',
                    '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '256k', '-ac', '2', '-shortest', STAND_SR], check=True)
# skin: cold cheeks read pink-red (hue ~10deg, R/G 1.33); shift reds toward peach (~21deg, R/G 1.22)
LOOK_STAND_SR = ('huesaturation=hue=8:saturation=-0.12:colors=r+m:strength=2,colorbalance=rm=-0.04:rh=-0.02:gm=0.01:bh=-0.01,'
                 'eq=brightness=0.025:gamma=1.06:contrast=0.98:saturation=0.97,cas=0.2,noise=alls=3:allf=t')
if os.path.exists(STAND_SR) and '--no-sr' not in sys.argv:
    SRC['STAND_SR'] = (STAND_SR, 'land')
    for _s in SEGS:
        if _s['src'] == 'STAND':
            _s.update(src='STAND_SR', ss=round(_s['ss'] - 5.6, 3), out=round(_s['out'] - 5.6, 3),
                      cx=round((_s.get('cx', .5) * 1280 - 390) / 450, 4))

# On-camera mic: wind rumble is most of the energy and above ~7 kHz it's nearly all hiss (the two mics
# don't agree there), while the consonants at 1-4 kHz are weak. So: steep low cut, light spectral denoise,
# trim the boxy 300 Hz, lift 2.5 kHz for the consonants, cut the hiss. Heavy neural denoise (RNNoise)
# made the gaps silent but ate consonants ("not what you're" became "how we're"), so it's not used.
VOICE = ('highpass=f=120:p=2,highpass=f=120:p=2,afftdn=nf=-25,equalizer=f=300:t=q:w=1.2:g=-2,'
         'equalizer=f=2500:t=q:w=1.2:g=5,lowpass=f=7500:p=2,'
         'acompressor=threshold=-24dB:ratio=3:attack=5:release=120:makeup=3')
# when the voice was already cleaned by clean_voice.py (DPDFNet) only shape it, no more denoise
VOICE_CLEAN = ('highpass=f=90:p=2,equalizer=f=300:t=q:w=1.2:g=-2,equalizer=f=2500:t=q:w=1.2:g=4,'
               'acompressor=threshold=-24dB:ratio=3:attack=5:release=120:makeup=3')
MUSIC_UNDER_VOICE = 0.05     # music almost out while you talk on camera

def seg_dur(s):
    if s.get('freeze') is not None: return s['dur']
    return round((s['out'] - s['ss']) / s.get('speed', 1.0) * FPS) / FPS


def picture(s, head):
    path, orient = SRC[s['src']]; z = s.get('z', 1.0); fz = s.get('freeze')
    ss = fz if fz is not None else s['ss']
    if orient == 'land':
        T = f'(t+{ss:.4f})' if fz is None else f'{ss:.4f}'
        if s.get('track'):
            kf = TRACK[s['src']]
            CX, CY = pw([(a, b) for a, b, c in kf], T), pw([(a, c) for a, b, c in kf], T)
        else:
            CX, CY = f"{s.get('cx', .5)}", f"{s.get('cy', .5)}"
        v = (f"{head},crop=w=trunc(ih/{z}*9/16/2)*2:h=trunc(ih/{z}/2)*2:"
             f"x='max(0,min(iw-ow,({CX})*iw-ow/2))':y='max(0,min(ih-oh,({CY})*ih-oh/2))',scale={W}:{H}:flags=lanczos")
    else:
        zw, zh = round(W * z / 2) * 2, round(H * z / 2) * 2
        v = (f'{head},scale={zw}:{zh}:force_original_aspect_ratio=increase:flags=lanczos,'
             f'crop={W}:{H}:(iw-{W})*{s.get("cx", .5)}:(ih-{H})*{s.get("cy", .5)}')
    v += ',' + {'STAND': LOOK_STAND, 'STAND_SR': LOOK_STAND_SR if '--sr' in sys.argv else LOOK_STAND}.get(s['src'], LOOK)
    return v


def render_seg(i, s, tmp, ann_t=()):
    path, orient = SRC[s['src']]
    D = seg_dur(s); fz = s.get('freeze'); ss = fz if fz is not None else s['ss']
    N = max(1, round((D if fz is not None else s['out'] - s['ss']) * FPS))
    head = f'[0:v]setpts=PTS-STARTPTS,fps={FPS}'
    head += f',trim=end_frame=1,loop=loop={N - 1}:size=1:start=0,setpts=N/{FPS}/TB' if fz is not None else f',trim=end_frame={N}'
    args = ['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.3f}', '-i', path]
    f = [picture(s, head) + '[p0]']; cur = 'p0'
    for k, (png, t0) in enumerate(ann_t, 1):          # markers appear on their word, with a 3-frame pop
        args += ['-loop', '1', '-framerate', str(FPS), '-t', f'{D:.3f}', '-i', png]
        f.append(f"[{k}:v]format=rgba,fade=t=in:st={t0:.3f}:d=0.1:alpha=1[a{k}]")
        f.append(f"[{cur}][a{k}]overlay=0:0:enable='gte(t,{t0:.3f})'[p{k}]"); cur = f'p{k}'
    v = f'[{cur}]'
    if fz is not None:   # slow push-in so the freeze never sits dead; markers ride along with it
        v += f"zoompan=z='1+0.07*on/{N}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS}"
    else:
        v += 'null'
    if s.get('reverse'): v += ',reverse,setpts=PTS-STARTPTS'
    sp = s.get('speed', 1.0)
    if fz is None and sp > 1: v += f',setpts={1 / sp:.5f}*PTS,fps={FPS}'
    elif fz is None and sp < 1:   # frame blend, not optical flow: honest slow-mo, no warping wheels
        v += f',setpts={1 / sp:.5f}*PTS,minterpolate=fps={FPS}:mi_mode=blend'
    v += f',trim=end_frame={round(D * FPS)},setsar=1,format=yuv420p[v]'
    f.append(v)
    nat = s.get('nat') if sp == 1.0 and fz is None and not s.get('reverse') else None
    if nat:
        a = f'[0:a]asetpts=PTS-STARTPTS,atrim=0:{D:.3f}'
        if s.get('voice'): a += ',' + (VOICE_CLEAN if s['src'] == 'STAND_SR' else VOICE)
        a += f',volume={nat}' + (',alimiter=limit=0.89:level=false' if s.get('voice') else '') + f',apad,atrim=0:{D:.3f},aformat=sample_rates=48000:channel_layouts=stereo[a]'
    else:
        a = f'anullsrc=r=48000:cl=stereo,atrim=0:{D:.3f}[a]'
    f.append(a)
    out = f'{tmp}/s{i:02d}.mp4'
    subprocess.run(args + ['-filter_complex', ';'.join(f), '-map', '[v]', '-map', '[a]', '-t', f'{D:.3f}', '-r', str(FPS),
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-c:a', 'pcm_s16le', '-ar', '48000', out], check=True)
    return out


def load_words(p):
    W_ = json.load(open(p))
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


def find_after(words, key, t0):
    for w in words:
        if w['start'] >= t0 - 0.05 and norm(w['word']) == key: return w['start']
    raise SystemExit(f'anchor word "{key}" not found after {t0:.2f}s')


def main():
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    words = load_words(opt('--words', os.path.join(HERE, 'short_words.json')))
    vo = opt('--vo', None)
    tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR_SHORT', '/tmp/claude-0/s/472687603859/scratchpad/short'))
    # segment start times + marker layers resolved from words
    starts, t = [], 0.0
    for s in SEGS: starts.append(t); t += seg_dur(s)
    total = t
    anns = []
    for i, s in enumerate(SEGS):
        L = []
        for name, word in s.get('ann', []):
            p = f'{tmp}/ann_{name}.png'; ann_layer(name).save(p)
            L.append((p, max(0.0, find_after(words, word, starts[i] - 2.5) - starts[i])))   # word may land just before the freeze
        anns.append(L)
    if '--freezes' in a:   # check marker placement on the frozen frames
        d = opt('--freezes', tmp); os.makedirs(d, exist_ok=True)
        for i, s in enumerate(SEGS):
            if s.get('ann'):
                fr = render_seg(i, dict(s, dur=0.5), tmp, [(p, 0) for p, _ in anns[i]])
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', fr, '-frames:v', '1', f'{d}/freeze_{i:02d}.png'], check=True)
        print('freezes ->', d); return
    out = a[0]
    with ThreadPoolExecutor(4) as ex:
        files = list(ex.map(lambda i: render_seg(i, SEGS[i], tmp, anns[i]), range(len(SEGS))))
    open(f'{tmp}/list.txt', 'w').write(''.join(f"file '{f}'\n" for f in files))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{tmp}/list.txt', '-c', 'copy',
                    f'{tmp}/cut.mov'], check=True)
    duck = [(starts[i], starts[i] + seg_dur(s)) for i, s in enumerate(SEGS) if s.get('voice')]

    # text overlays: (image, start, end, y centre)
    ov = [(hook_img(HOOK[0], HOOK[1]), HOOK[2], HOOK[3], 300)]
    for c, s0, s1 in chunks(words):
        ov.append((caption_img([w['word'].strip() for w in c]), s0, s1, 1230))
    for emo, word, dur, yc in POPS:
        t0 = find_after(words, word, 0); ov.append((emoji(emo, 260), t0, t0 + dur, yc))
    inputs, fg, last = ['-i', f'{tmp}/cut.mov'], [], '0:v'
    for i, (im, s0, s1, yc) in enumerate(ov, 1):
        p = f'{tmp}/o{i:03d}.png'; im.save(p)
        inputs += ['-loop', '1', '-framerate', str(FPS), '-t', f'{s1 - s0 + 0.1:.3f}', '-i', p]
        # pop on: 80 % -> 108 % -> 100 % over 0.12 s, the classic caption bounce
        sc = "if(lt(t,0.07),0.8+0.28*t/0.07,if(lt(t,0.12),1.08-0.08*(t-0.07)/0.05,1))"
        fg.append(f"[{i}:v]format=rgba,scale=w='iw*{sc}':h=-1:eval=frame,setpts=PTS-STARTPTS+{s0:.3f}/TB[o{i}]")
        fg.append(f"[{last}][o{i}]overlay=x='{W // 2}-w/2':y='{yc}-h/2':eval=frame:eof_action=pass:"
                  f"enable='gte(t,{s0:.3f})*lt(t,{s1:.3f})'[v{i}]")
        last = f'v{i}'
    fg.append(f'[{last}]format=yuv420p[vout]')
    n = len(ov) + 1
    inputs += ['-ss', f'{MUSIC_IN}', '-i', MUSIC]
    dk = '+'.join(f'between(t,{a0:.2f},{b0:.2f})' for a0, b0 in duck) or '0'
    fg.append(f"[{n}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume='if({dk},{MUSIC_UNDER_VOICE},0.5)':eval=frame,"
              f"afade=t=in:d=0.05,afade=t=out:st={total - 0.25:.3f}:d=0.25[mus]")
    mix = ['[0:a]', '[mus]']
    if vo:
        inputs += ['-i', vo]
        # your VO: light clean-up, then it ducks the music smoothly (sidechain) so the beat dips under every line
        fg.append(f'[{n + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,highpass=f=80,'
                  f'acompressor=threshold=-20dB:ratio=2.5:attack=5:release=150:makeup=1.5,volume=1.45,apad,atrim=0:{total:.3f},'
                  f'asplit[vo][vosc]')
        mix[1] = '[musd]'
        fg.append('[mus][vosc]sidechaincompress=threshold=0.02:ratio=5:attack=15:release=350:makeup=1[musd]')
        mix.append('[vo]')
    fg.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,alimiter=limit=0.8:level=false[aout]")
    script = f'{tmp}/fg.txt'; open(script, 'w').write(';\n'.join(fg))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex_script', script, '-map', '[vout]', '-map', '[aout]',
                    '-t', f'{total:.3f}', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    print('wrote', out, round(total, 2), 's')


if __name__ == '__main__':
    main()
