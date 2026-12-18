#!/usr/bin/env python3
"""8-frame QC contact sheet with TikTok UI zones (top tabs, bottom caption, right rail) shaded magenta."""
import subprocess, sys, tempfile, os
from PIL import Image, ImageDraw, ImageFont
video, out = sys.argv[1], sys.argv[2]
ts = ['0.6', '1.5', '2.5', '4.5', '7.9', '10.4', '12.9', '15.8']
tw, th = 405, 720
sheet = Image.new('RGB', (4 * tw + 50, 2 * th + 110), (20, 20, 24))
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 26)
d = ImageDraw.Draw(sheet)
with tempfile.TemporaryDirectory() as tmp:
    for i, t in enumerate(ts):
        p = os.path.join(tmp, f'{t}.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', t, '-i', video, '-frames:v', '1', p], check=True)
        im = Image.open(p).convert('RGBA')
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
        for box in [(0, 0, 1080, 160), (0, 1440, 1080, 1920), (960, 640, 1080, 1440)]:
            o.rectangle(box, fill=(255, 0, 255, 70), outline=(255, 0, 255, 200), width=4)
        im = Image.alpha_composite(im, ov).convert('RGB').resize((tw, th))
        x = 10 + (i % 4) * (tw + 10); y = 50 + (i // 4) * (th + 50)
        sheet.paste(im, (x, y)); d.text((x + 4, y - 36), f't={t}s', font=f, fill=(255, 255, 255))
sheet.save(out, quality=88)
