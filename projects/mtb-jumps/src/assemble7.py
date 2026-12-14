import json, subprocess, sys, numpy as np, engine as E
S = '/tmp/claude-0/s/472687603859/scratchpad/'
OUTDIR = '/home/user/Video-editor/output/'
D = json.load(open(S + 'shots7.json')); shots = D['shots']; T0 = D['T0']
name = sys.argv[1] if len(sys.argv) > 1 else 'jump_farther_404carvon.mp4'
with open(S + 'concat7.txt', 'w') as f:
    for i in range(len(shots)): f.write(f"file '{S}segs7/s{i:03d}.mp4'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', S + 'concat7.txt', '-c', 'copy', S + 'full7.mp4'], check=True)

SR = 48000
DROP = 18.74          # bed: the drop (bar downbeat), 120 BPM
TEASE_AT = 56.74      # bed: strong bar for the tease
db = lambda x: 10 ** (x / 20)
LVL = dict(tease=db(-6), up=db(-9), vo=db(-21), sync=db(-34), rw=db(-13))
t, segs, stop_t, rw = 0.0, [], None, None
for i, s in enumerate(shots):
    d = E.shot_dur(s)
    m = s.get('mus', 'vo')
    if s.get('sync'): m = 'sync'
    if m == 'stop': stop_t = t + s['stop_at']; m = 'tease'
    if m == 'off': m = 'up'                       # silent anyway (gated), keeps glides clean
    if s.get('reverse'): rw = (t, t + d); m = 'rw'
    segs.append((t, t + d, LVL[m])); t += d
TOTAL = t
N = int(TOTAL * SR)
env = np.zeros(N, np.float32)
for a, b, v in segs: env[int(a * SR):int(b * SR)] = v
k = int(0.5 * SR); env = np.convolve(env, np.ones(k, np.float32) / k, mode='same')

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', S + 'music/bed.wav', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                     capture_output=True, check=True).stdout
bed = np.frombuffer(raw, np.float32).reshape(-1, 2)
mus = np.zeros((N, 2), np.float32)
# tease: hard stop on the landing (40 ms release)
a, n = int(TEASE_AT * SR), int(stop_t * SR)
mus[:n] = bed[a:a + n]
r = int(0.04 * SR); mus[n - r:n] *= np.linspace(1, 0, r)[:, None]
# main: from the drop, landing exactly on the location shot
i0, a = int(T0 * SR), int(DROP * SR)
L = min(N - i0, len(bed) - a)
mus[i0:i0 + L] = bed[a:a + L]
mus[i0:i0 + int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]
# rewind gag: the music literally rewinds (previous 2 s reversed at 3x)
if rw:
    r0, r1 = int(rw[0] * SR), int(rw[1] * SR)
    back = mus[max(0, r0 - 3 * (r1 - r0)):r0][::-1][::3]
    back = back[:r1 - r0]
    mus[r0:r0 + len(back)] = back
mus *= env[:, None]
fo = int(4 * SR); mus[-fo:] *= np.linspace(1, 0, fo)[:, None]
mus.astype(np.float32).tofile(S + 'mus7.f32')
print('stop', round(stop_t, 3), 'T0', round(T0, 3), 'rewind', rw)

fg = (f"[0:v][2:v]overlay=0:0,fade=t=in:st=0:d=0.15,fade=t=out:st={TOTAL - 1.5:.2f}:d=1.5,format=yuv420p[v];"
      f"[0:a]volume=1.0[nat];[1:a]volume=1.0[mus];"
      f"[nat][mus]amix=inputs=2:normalize=0:duration=first,afade=t=out:st={TOTAL - 1.5:.2f}:d=1.5,alimiter=limit=0.89[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', S + 'full7.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', S + 'mus7.f32',
                '-loop', '1', '-framerate', '30', '-t', f'{TOTAL:.3f}', '-i', S + 'gfx2/wm.png',
                '-filter_complex', fg, '-map', '[v]', '-map', '[a]', '-t', f'{TOTAL:.3f}',
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                '-c:a', 'aac', '-b:a', '192k', OUTDIR + name], check=True)
# stems for the voice-over session: music bed (already automated) and on-camera/natural sound
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', S + 'mus7.f32',
                '-c:a', 'pcm_s16le', OUTDIR + 'jump_farther_stem_music.wav'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', S + 'full7.mp4', '-vn', '-c:a', 'pcm_s16le', OUTDIR + 'jump_farther_stem_natural_sound.wav'], check=True)
print('wrote', OUTDIR + name, round(TOTAL, 2))
