import json, subprocess, sys, numpy as np, engine as E
S = '/tmp/claude-0/s/472687603859/scratchpad/'
OUTDIR = '/home/user/Video-editor/output/'
shots = json.load(open(S + 'shots5.json'))
name = sys.argv[1] if len(sys.argv) > 1 else 'mtb_jumps_404carvon_v5.mp4'
with open(S + 'concat5.txt', 'w') as f:
    for i in range(len(shots)): f.write(f"file '{S}segs5/s{i:03d}.mp4'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', S + 'concat5.txt', '-c', 'copy', S + 'full5.mp4'], check=True)

# music automation: silent cold open, low bed under VO, up on breathers/cards, almost out under on-camera talk
SR = 48000
LVL = dict(up=10 ** (-9 / 20), vo=10 ** (-21 / 20), sync=10 ** (-34 / 20), off=0.0)
first_sync = next(i for i, s in enumerate(shots) if s.get('sync'))
t, segs = 0.0, []
for i, s in enumerate(shots):
    d = E.shot_dur(s)
    lv = 'sync' if s.get('sync') else s.get('mus', 'vo')
    if i < first_sync: lv = 'off'
    segs.append((t, t + d, LVL[lv])); t += d
TOTAL = t
N = int(TOTAL * SR)
env = np.zeros(N, np.float32)
for a, b, v in segs: env[int(a * SR):int(b * SR)] = v
k = int(0.6 * SR); env = np.convolve(env, np.ones(k, np.float32) / k, mode='same')   # 0.6 s glides
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', S + 'music/bed.wav', '-t', str(TOTAL), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                     capture_output=True, check=True).stdout
m = np.frombuffer(raw, np.float32).reshape(-1, 2)[:N].copy()
if len(m) < N: m = np.vstack([m, np.zeros((N - len(m), 2), np.float32)])
m *= env[:, None]
fo = int(4 * SR); m[-fo:] *= np.linspace(1, 0, fo)[:, None]
m.astype(np.float32).tofile(S + 'mus5.f32')

fg = (f"[0:v][2:v]overlay=0:0,fade=t=in:st=0:d=0.2,fade=t=out:st={TOTAL - 1.5:.2f}:d=1.5,format=yuv420p[v];"
      f"[0:a]volume=1.0[nat];[1:a]volume=1.0[mus];"
      f"[nat][mus]amix=inputs=2:normalize=0:duration=first,afade=t=out:st={TOTAL - 1.5:.2f}:d=1.5,alimiter=limit=0.89[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', S + 'full5.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', S + 'mus5.f32',
                '-loop', '1', '-framerate', '30', '-t', f'{TOTAL:.3f}', '-i', S + 'gfx2/wm.png',
                '-filter_complex', fg, '-map', '[v]', '-map', '[a]', '-t', f'{TOTAL:.3f}',
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                '-c:a', 'aac', '-b:a', '192k', OUTDIR + name], check=True)
print('wrote', OUTDIR + name, round(TOTAL, 2))
