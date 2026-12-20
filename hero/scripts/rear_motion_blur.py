import sys, math, numpy as np
from PIL import Image, ImageFilter, ImageDraw
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGB")
W, H = im.size
a = np.asarray(im).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def ramp(v, lo, hi): return np.clip((v - lo) / (hi - lo), 0, 1)
def soften(m, rad):
    return np.asarray(Image.fromarray((np.clip(m,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad))).astype(np.float32)/255

# elliptical wheel: hub (cx,cy), horizontal semi-axis 155, vertical 330
cx, cy, ax, by = 1290.0, 1160.0, 155.0, 330.0
k = by / ax
acc = np.zeros_like(a); angles = np.linspace(-1.6, 1.6, 17)
for deg in angles:
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    coeffs = (c, -s / k, cx - cx * c + cy * s / k,
              k * s, c, cy - cx * k * s - cy * c)
    acc += np.asarray(im.transform((W, H), Image.AFFINE, coeffs, resample=Image.BICUBIC)).astype(np.float32)
spin = acc / len(angles)

rho = np.hypot((xx - cx) * k, yy - cy)
wheel = ramp(rho, 235, 260) * (1 - ramp(rho, 340, 365))

# things in front of the wheel that must stay sharp
ex = Image.new("L", (W, H), 0); d = ImageDraw.Draw(ex)
d.polygon([(1100,760),(1345,760),(1372,880),(1392,1010),(1400,1140),(1405,1180),(1290,1190),(1245,1160),(1210,1110),(1185,1060),(1160,1000),(1135,930),(1108,850)], fill=255)  # rear leg
d.polygon([(1240,1165),(1410,1165),(1415,1250),(1405,1340),(1250,1345),(1235,1260)], fill=255)  # shoe + pedal
d.line([(1000,970),(1325,1162)], fill=255, width=54)   # seat stay
d.line([(1120,1310),(1320,1170)], fill=255, width=46) # chain stay
d.ellipse([cx-95, cy-110, cx+95, cy+110], fill=255)   # hub / cassette / derailleur
exm = soften(np.asarray(ex).astype(np.float32)/255, 6)
wheel = soften(wheel, 6) * (1 - exm)

res = a * (1 - wheel[..., None]) + spin * wheel[..., None]
Image.fromarray(res.clip(0,255).astype(np.uint8)).save(out)
