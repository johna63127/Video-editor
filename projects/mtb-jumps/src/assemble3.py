import json, subprocess, engine as E, sys
S = '/tmp/claude-0/s/472687603859/scratchpad/'
OUTDIR = '/home/user/Video-editor/output/'
shots = json.load(open(S + 'shots3.json'))
with open(S + 'concat3.txt', 'w') as f:
    for i in range(len(shots)):
        f.write(f"file '{S}segs3/s{i:03d}.mp4'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', S + 'concat3.txt', '-c', 'copy', S + 'full3.mp4'], check=True)
# sync (on-camera talking) windows -> duck music under his voice
t = 0; win = []
for s in shots:
    d = E.shot_dur(s)
    if s.get('sync'): win.append((t, t + d))
    t += d
TOTAL = round(t, 3)
music_db = float(sys.argv[1]) if len(sys.argv) > 1 else -14.0
name = sys.argv[2] if len(sys.argv) > 2 else 'mtb_jumps_404carvon_v3.mp4'
R = 0.5
duck = '+'.join(f"clip((t-{a-R:.2f})/{R},0,1)*clip(({b+R:.2f}-t)/{R},0,1)" for a, b in win) or '0'
gain = f"(1-0.8*({duck}))"
fg = (f"[0:v][2:v]overlay=0:0,fade=t=in:st=0:d=0.3,fade=t=out:st={TOTAL - 1.5}:d=1.5,format=yuv420p[v];"
      f"[0:a]volume=1.0[nat];"
      f"[1:a]atrim=0:{TOTAL},afade=t=out:st={TOTAL - 4}:d=4,volume={music_db}dB,volume='{gain}':eval=frame[mus];"
      f"[nat][mus]amix=inputs=2:normalize=0:duration=first,afade=t=out:st={TOTAL - 1.5}:d=1.5,alimiter=limit=0.89[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', S + 'full3.mp4', '-i', S + 'music/bed.wav',
                '-loop', '1', '-framerate', '30', '-t', str(TOTAL), '-i', S + 'gfx2/wm.png',
                '-filter_complex', fg, '-map', '[v]', '-map', '[a]', '-t', str(TOTAL),
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                '-c:a', 'aac', '-b:a', '192k', OUTDIR + name], check=True)
print('wrote', OUTDIR + name, TOTAL, win)
