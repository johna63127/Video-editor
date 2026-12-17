"""AI-upscale the on-camera talking clip (STAND, 720p) so it holds up cropped to 9:16.

Real-ESRGAN general x4v3 (ONNX, BSD-3) on the region the Short crops (x 390-840 of 1280),
mixed 75/25 with a plain lanczos upscale so skin keeps some texture instead of looking waxy.
Writes build/stand_sr.mp4 (1800x2880, source time 5.6-10.9 s, original audio).

    python3 make_stand_sr.py MODEL.onnx [--frames DIR]
"""
import os, subprocess, sys, glob, time
import numpy as np, onnxruntime as ort
from PIL import Image

SRC = '/root/.claude/uploads/a58a7ea5-0052-5e32-a878-1b54e8932e91/7cd739d0-IMG_8925.mp4'
T0, DUR, RX, RW = 5.6, 5.3, 390, 450      # source start, length, region x, region width
MIX = 0.75
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'build', 'stand_sr.mp4')

def main():
    model = sys.argv[1]
    fd = sys.argv[sys.argv.index('--frames') + 1] if '--frames' in sys.argv else os.path.join(HERE, 'build', 'sr_frames')
    os.makedirs(f'{fd}/in', exist_ok=True); os.makedirs(f'{fd}/out', exist_ok=True)
    if not glob.glob(f'{fd}/in/*.png'):
        subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(T0), '-t', str(DUR), '-i', SRC,
                        '-vf', f'fps=30000/1001,crop={RW}:720:{RX}:0', f'{fd}/in/%04d.png'], check=True)
    so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count()
    s = ort.InferenceSession(model, so)
    files = sorted(glob.glob(f'{fd}/in/*.png')); t = time.time()
    for i, f in enumerate(files):
        o = f'{fd}/out/' + os.path.basename(f)
        if os.path.exists(o): continue
        im = Image.open(f).convert('RGB')
        a = np.asarray(im, np.float32).transpose(2, 0, 1)[None] / 255.
        sr = np.clip(s.run(None, {'input': a})[0][0], 0, 1).transpose(1, 2, 0)
        lz = np.asarray(im.resize((RW * 4, 2880), Image.LANCZOS), np.float32) / 255.
        Image.fromarray((np.clip(MIX * sr + (1 - MIX) * lz, 0, 1) * 255 + .5).astype(np.uint8)).save(o)
        if i % 20 == 0: print(f'{i}/{len(files)} {time.time() - t:.0f}s', flush=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30000/1001', '-i', f'{fd}/out/%04d.png',
                    '-ss', str(T0), '-t', str(DUR), '-i', SRC, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '256k', '-shortest', OUT], check=True)
    print('wrote', OUT)

if __name__ == '__main__':
    main()
