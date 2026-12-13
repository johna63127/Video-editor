import json, subprocess, engine as E, sys
S = '/tmp/claude-0/s/472687603859/scratchpad/'
OUTDIR = '/home/user/Video-editor/output/'
shots = json.load(open(S + 'shots.json'))
n = len(shots)
with open(S + 'concat.txt', 'w') as f:
    for i in range(n):
        f.write(f"file '{S}segs/s{i:03d}.mp4'\n")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', S + 'concat.txt', '-c', 'copy', S + 'full.mp4'], check=True)
TOTAL = 330.0
music_db = float(sys.argv[1]) if len(sys.argv) > 1 else -14.0
name = sys.argv[2] if len(sys.argv) > 2 else 'mtb_jumps_404carvon_5m30.mp4'
fg = (f"[0:v][2:v]overlay=0:0,fade=t=in:st=0:d=0.3,fade=t=out:st={TOTAL - 1.2}:d=1.2,format=yuv420p[v];"
      f"[0:a]volume=1.0[nat];[1:a]volume={music_db}dB[mus];[3:a]volume=0.8[sfx];"
      f"[nat][mus][sfx]amix=inputs=3:normalize=0:duration=first,afade=t=out:st={TOTAL - 1.5}:d=1.5,alimiter=limit=0.89[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', S + 'full.mp4', '-i', S + 'music/bed.wav',
                '-loop', '1', '-framerate', '30', '-t', str(TOTAL), '-i', S + 'gfx/wm.png', '-i', S + 'sfx_track.wav',
                '-filter_complex', fg, '-map', '[v]', '-map', '[a]', '-t', str(TOTAL),
                '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                '-c:a', 'aac', '-b:a', '192k', OUTDIR + name], check=True)
print('wrote', OUTDIR + name)
