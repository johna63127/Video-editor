"""Shot-based renderer: each shot -> one 1920x1080@30 segment, then concat."""
import subprocess, os, json, math, shlex
from concurrent.futures import ThreadPoolExecutor

U = '/root/.claude/uploads/a58a7ea5-0052-5e32-a878-1b54e8932e91/'
SRC = {
    'J1':   (U + '19fdafcf-IMG_8927.mov', 'land'),   # 4K side jump (clean)
    'J2':   (U + 'ac4f390d-IMG_8926.mov', 'land'),   # 4K side roll-in + jump
    'PAN':  (U + '9f93fe4e-IMG_8928.mov', 'land'),   # 4K park pan
    'LIP':  (U + '1cfc0cdd-IMG_8920.mov', 'land'),   # 4K standing at lip w/ bike
    'STAND':(U + '7cd739d0-IMG_8925.mp4', 'land'),   # 720p standing w/ bike + helmet
    'LOW':  (U + '863ed926-IMG_8924.mp4', 'land'),   # 720p low angle static
    'POV':  (U + 'df542a6f-IMG_8921.mp4', 'vert'),   # bar-cam POV
    'VPJ':  (U + '3dea985f-PXL_20261210_223156980.mov', 'vert'),
    'FOL':  (U + '6e9ff151-PXL_20261210_223920471.mov', 'vert'),
    'HIP':  (U + '68eaab66-PXL_20261210_224144616.mov', 'vert'),
    'ROLL': (U + '074ba6fb-PXL_20261210_223358739.mov', 'vert'),
    'APPR': (U + '017bb2b2-PXL_20261210_223257412.mov', 'vert'),
    'GRASS':(U + '2253eefa-IMG_8922.mp4', 'vert'),   # grass-level ride-by
    'COMP': (U + 'bc780e27-copy_CD6776EA-39E4-4E87-A31E-BDAFAE3C4A85.mov', 'vert'),
}
# rider tracks (abs source seconds, cx, cy) for the static 4K jump cams
TRACK = {
    'J1': [(0.0, .90, .60), (0.3, .80, .64), (0.5, .71, .64), (0.7, .64, .60), (0.9, .57, .53),
           (1.1, .49, .49), (1.3, .43, .49), (1.5, .37, .55), (1.7, .25, .66), (1.9, .15, .74), (2.1, .05, .80)],
    'J2': [(2.3, .96, .71), (2.5, .88, .73), (2.7, .78, .74), (2.9, .68, .72), (3.0, .63, .68),
           (3.2, .56, .59), (3.4, .47, .52), (3.6, .40, .53), (3.8, .31, .61), (4.0, .17, .70),
           (4.2, .07, .75), (4.4, 0.0, .80)],
}
FPS = 30
GRADE = ('eq=contrast=1.06:saturation=1.06:gamma=0.98,'
         'colorbalance=rs=-0.03:gs=0.0:bs=0.035:rm=0.0:bm=-0.01:rh=0.04:gh=0.01:bh=-0.04,'
         "curves=all='0/0.035 0.25/0.23 0.5/0.5 0.78/0.8 1/0.96',"
         'vignette=angle=PI/5,noise=alls=5:allf=t')
W, H = 1920, 1080
OUT = os.environ.get('SEGS', '/tmp/claude-0/s/472687603859/scratchpad/segs6')
os.makedirs(OUT, exist_ok=True)


def fr(d):
    return round(d * FPS) / FPS


def pw(kf, T):
    """piecewise-linear ffmpeg expression of T from [(t,v)]"""
    kf = sorted(kf)
    if len(kf) == 1:
        return f'{kf[0][1]:.4f}'
    e = f'{kf[-1][1]:.4f}'
    for (t0, v0), (t1, v1) in reversed(list(zip(kf[:-1], kf[1:]))):
        seg = f'({v0:.4f}+({v1 - v0:.4f})*(({T})-{t0:.4f})/{t1 - t0:.4f})'
        e = f'if(lt({T},{t1:.4f}),{seg},{e})'
    e = f'if(lt({T},{kf[0][0]:.4f}),{kf[0][1]:.4f},{e})'
    return e


def track_at(key, t):
    kf = TRACK[key]
    xs = [(a, b) for a, b, c in kf]
    ys = [(a, c) for a, b, c in kf]
    def lin(k):
        if t <= k[0][0]: return k[0][1]
        for (t0, v0), (t1, v1) in zip(k[:-1], k[1:]):
            if t < t1: return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
        return k[-1][1]
    return lin(xs), lin(ys)


def shot_dur(s):
    if s.get('panels'):
        return fr(s['dur'])
    if s.get('freeze') is not None:
        return fr(s['dur'])
    return fr((s['out'] - s['ss']) / s.get('speed', 1.0))


def overlay_chain(f, ovs, D, cur, base):
    spans = [(max(0.0, a), min(D, b if b is not None else D)) for (_, a, b) in ovs]
    for i, (png, a0, b0) in enumerate(ovs):
        a, b = spans[i]
        cont_in = any(abs(bb - a) < 0.02 for j, (aa, bb) in enumerate(spans) if j != i)
        cont_out = any(abs(aa - b) < 0.02 for j, (aa, bb) in enumerate(spans) if j != i)
        fin = '' if a <= 0.01 or cont_in else f',fade=t=in:st={a:.3f}:d=0.3:alpha=1'
        fout = '' if b >= D - 0.01 or cont_out else f',fade=t=out:st={b - 0.3:.3f}:d=0.3:alpha=1'
        f.append(f'[{base + i}:v]format=rgba{fin}{fout}[o{i}]')
        f.append(f"[{cur}][o{i}]overlay=x=0:y=0:eval=frame:enable='between(t,{a:.3f},{b:.3f})'[c{i}]")
        cur = f'c{i}'
    return cur


def build_panels(s, idx):
    """side-by-side split screen of n clips, all running for the shot duration"""
    P = s['panels']; n = len(P); gap = 8
    PW = ((W - gap * (n - 1)) // n) // 2 * 2
    D = shot_dur(s)
    args = ['ffmpeg', '-v', 'error', '-y']
    for p in P:
        args += ['-ss', f"{p['ss']:.3f}", '-i', SRC[p['src']][0]]
    ovs = s.get('ov', [])
    for (png, a, b) in ovs:
        args += ['-loop', '1', '-framerate', str(FPS), '-t', f'{D:.3f}', '-i', png]
    f = [f'color=black:s={W}x{H}:r={FPS}:d={D:.3f}[bg0]']
    for i, p in enumerate(P):
        sp = p.get('speed', 1.0); z = p.get('z', 1.0)
        cx, cy = p.get('cx', 0.5), p.get('cy', 0.5)
        Ns = max(int(round(D * sp * FPS)), 1)
        c = (f'[{i}:v]setpts=PTS-STARTPTS,fps={FPS},trim=end_frame={Ns},'
             f'scale=w={int(PW * z)}:h={int(H * z)}:force_original_aspect_ratio=increase:flags=lanczos,'
             f'crop={PW}:{H}:(iw-{PW})*{cx}:(ih-{H})*{cy},setsar=1')
        if sp != 1.0:
            k = 1.0 / sp
            c += f',minterpolate=fps={FPS * k:.4f}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,setpts={k:.5f}*PTS,fps={FPS}'
        f.append(c + f',trim=end_frame={int(round(D * FPS))}[p{i}]')
    cur = 'bg0'
    for i in range(n):
        f.append(f'[{cur}][p{i}]overlay=x={i * (PW + gap)}:y=0:eof_action=pass[bg{i + 1}]')
        cur = f'bg{i + 1}'
    f.append(f'[{cur}]' + GRADE + '[gr]')
    cur = overlay_chain(f, ovs, D, 'gr', n)
    f.append(f'[{cur}]format=yuv420p[v]')
    ap = s.get('natpanel')
    if ap is not None and P[ap].get('speed', 1.0) == 1.0:
        f.append(f'[{ap}:a]asetpts=PTS-STARTPTS,atrim=0:{D:.3f},volume={s.get("natvol", 0.6)},afade=t=in:d=0.06,'
                 f'afade=t=out:st={max(0, D - 0.1):.3f}:d=0.1,apad,atrim=0:{D:.3f},aformat=sample_rates=48000:channel_layouts=stereo[a]')
    else:
        f.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{D:.3f}[a]')
    script = f'{OUT}/s{idx:03d}.fg'
    open(script, 'w').write(';'.join(f))
    out = f'{OUT}/s{idx:03d}.mp4'
    args += ['-filter_complex_script', script, '-map', '[v]', '-map', '[a]', '-t', f'{D:.3f}', '-r', str(FPS),
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60',
             '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-video_track_timescale', '15360', out]
    return args, out


def build(s, idx, preview_t=None):
    """return ffmpeg argv for shot s"""
    if s.get('panels'):
        return build_panels(s, idx)
    key = s['src']
    path, orient = SRC[key]
    D = shot_dur(s)
    speed = s.get('speed', 1.0)
    freeze = s.get('freeze')
    ss = freeze if freeze is not None else s['ss']
    Dsrc = D if freeze is not None else fr(s['out'] - s['ss'])
    N = max(int(round(Dsrc * FPS)), 1)
    z0, z1 = s.get('zoom', (1.0, 1.0))
    layout = s.get('layout', 'land' if orient == 'land' else 'blur')
    T = f'(on/{FPS}+{ss:.4f})'  # absolute source time inside zoompan
    if s.get('reverse'):
        T = f'({ss + Dsrc - 1.0 / FPS:.4f}-on/{FPS})'
    Z = f'({z0}+({z1 - z0})*min(on/{max(N - 1, 1)},1))'
    if s.get('track'):
        kf = TRACK[key]
        ox, oy = s.get('toff', (0, 0))
        CX = pw([(a, b + ox) for a, b, c in kf], T)
        CY = pw([(a, c + oy) for a, b, c in kf], T)
        if freeze is not None:
            cx, cy = track_at(key, freeze)
            CX, CY = f'{cx + ox:.4f}', f'{cy + oy:.4f}'
    else:
        cx, cy = s.get('center', (0.5, 0.5))
        CX, CY = f'{cx}', f'{cy}'

    args = ['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.3f}', '-i', path]
    ovs = s.get('ov', [])
    for (png, a, b) in ovs:
        args += ['-loop', '1', '-framerate', str(FPS), '-t', f'{D:.3f}', '-i', png]
    f = []
    head = '[0:v]setpts=PTS-STARTPTS,fps=30'
    if freeze is not None:
        head += f',trim=end_frame=1,loop=loop={N - 1}:size=1:start=0,setpts=N/{FPS}/TB'
    else:
        head += f',trim=end_frame={N}'
        if s.get('reverse'):
            head += ',reverse,setpts=PTS-STARTPTS'

    zp = lambda sz: (f"zoompan=z='{Z}':x='max(0,min(iw-iw/zoom,({CX})*iw-iw/zoom/2))'"
                     f":y='max(0,min(ih-ih/zoom,({CY})*ih-ih/zoom/2))':d=1:s={sz}:fps={FPS}")
    if layout == 'land':
        pre = s.get('prescale', 'scale=3840:2160:flags=lanczos' if 'mp4' in path else 'scale=3840:2160')
        f.append(f'{head},{pre},{zp("1920x1080")},setsar=1[lay]')
    elif layout == 'blur':
        f.append(f'{head},split[a][b]')
        f.append('[a]scale=480:-2,crop=480:270,boxblur=12:3,scale=1920:1080,eq=brightness=-0.12:saturation=0.75[bg]')
        f.append(f'[b]scale=-2:2160:flags=lanczos,crop=trunc(ih*9/16/2)*2:ih,{zp("608x1080")},setsar=1[fg]')
        f.append('[bg][fg]overlay=656:0,setsar=1[lay]')
    elif layout == 'vcrop':
        band = s.get('band', 0.5)
        f.append(f"{head},crop=iw:trunc(iw*9/16/2)*2:0:(ih-iw*9/16)*{band},scale=2880:1620:flags=lanczos,{zp('1920x1080')},setsar=1[lay]")
    cur = 'lay'
    if speed > 1.0 and freeze is None:
        f.append(f'[{cur}]setpts={1.0 / speed:.5f}*PTS,fps={FPS}[fast]')
        cur = 'fast'
    elif speed != 1.0 and freeze is None:
        k = 1.0 / speed
        mode = s.get('interp', 'mci')
        f.append(f'[{cur}]minterpolate=fps={FPS * k:.4f}:mi_mode={mode}' + (':mc_mode=aobmc:vsbmc=1' if mode == 'mci' else '') +
                 f',setpts={k:.5f}*PTS,fps={FPS}[slow]')
        cur = 'slow'
    f.append(f"[{cur}]" + GRADE + "[gr]")
    cur = 'gr'
    FADE_ONLY = ('profile', 'loose', 'land', 'ladder', 'harsh', 'step', 'title', 'end', 'm1', 'm2', 'm3')
    spans = [(max(0.0, a), min(D, b if b is not None else D)) for (_, a, b) in ovs]
    for i, (png, a0, b0) in enumerate(ovs):
        a, b = spans[i]
        nm = os.path.basename(png)[:-4]
        cont_in = any(abs(bb - a) < 0.02 for j, (aa, bb) in enumerate(spans) if j != i)
        cont_out = any(abs(aa - b) < 0.02 for j, (aa, bb) in enumerate(spans) if j != i)
        pop = False
        fdur = 0.3
        fin = '' if (a <= 0.01 and not pop) or cont_in else f',fade=t=in:st={a:.3f}:d={fdur}:alpha=1'
        fout = '' if b >= D - 0.01 or cont_out else f',fade=t=out:st={b - 0.3:.3f}:d=0.3:alpha=1'
        f.append(f'[{i + 1}:v]format=rgba{fin}{fout}[o{i}]')
        ypos = f"if(lt(t,{a + 0.16:.3f}),46*({a + 0.16:.3f}-t)/0.16,0)" if pop and not cont_in else '0'
        f.append(f"[{cur}][o{i}]overlay=x=0:y='{ypos}':eval=frame:enable='between(t,{a:.3f},{b:.3f})'[c{i}]")
        cur = f'c{i}'
    f.append(f'[{cur}]format=yuv420p[v]')
    # audio
    nat = s.get('nat', False) and speed == 1.0 and freeze is None
    if nat:
        vol = s.get('natvol', 0.35)
        afx = s.get('afx', '')
        f.append(f'[0:a]asetpts=PTS-STARTPTS,atrim=0:{Dsrc:.3f},{afx}volume={vol},afade=t=in:d={s.get("fin", 0.06)},'
                 f'afade=t=out:st={max(0, D - s.get("fout", 0.1)):.3f}:d={s.get("fout", 0.1)},apad,atrim=0:{D:.3f},aformat=sample_rates=48000:channel_layouts=stereo[a]')
    else:
        f.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{D:.3f}[a]')
    if preview_t is not None:
        f = f[:-1]
    fg = ';'.join(f)
    script = f'{OUT}/s{idx:03d}.fg'
    open(script, 'w').write(fg)
    if preview_t is not None:
        out = f'{OUT}/p{idx:03d}.jpg'
        args += ['-filter_complex_script', script, '-map', '[v]', '-ss', f'{preview_t:.3f}', '-frames:v', '1', out]
    else:
        out = f'{OUT}/s{idx:03d}.mp4'
        args += ['-filter_complex_script', script, '-map', '[v]', '-map', '[a]', '-t', f'{D:.3f}', '-r', str(FPS),
                 '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-g', '60',
                 '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-video_track_timescale', '15360', out]
    return args, out


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(' '.join(args[-3:]) + '\n' + r.stderr[-2000:])
    return args[-1]


def render(shots, jobs=4, only=None, preview=False):
    tasks = []
    for i, s in enumerate(shots):
        if only is not None and i not in only:
            continue
        pt = None
        if preview:
            pt = s.get('pt', shot_dur(s) / 2)
        tasks.append(build(s, i, pt))
    # heavy (slow-mo) first
    with ThreadPoolExecutor(jobs) as ex:
        outs = list(ex.map(lambda a: run(a[0]), tasks))
    return outs
