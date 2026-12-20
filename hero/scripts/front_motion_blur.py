import sys, numpy as np
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert("RGB")
W, H = im.size
a = np.asarray(im).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def ramp(v, lo, hi): return np.clip((v - lo) / (hi - lo), 0, 1)
def soften(m, rad):
    return np.asarray(Image.fromarray((np.clip(m,0,1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad))).astype(np.float32) / 255

# fork region (crown down to bottom), used to keep spin blur off the fork
fork_box = ((xx >= 548) & (xx <= 812) & (yy >= 930)).astype(np.float32)
fork_box_soft = soften(fork_box, 10)

# --- wheel spin blur ---
cx, cy = 640, 1650
acc = np.zeros_like(a)
angles = np.linspace(-2.4, 2.4, 21)
for ang in angles:
    acc += np.asarray(im.rotate(ang, resample=Image.BICUBIC, center=(cx, cy))).astype(np.float32)
spin = acc / len(angles)
r = np.hypot(xx - cx, yy - cy)
wheel = ramp(r, 410, 440) * (1 - ramp(r, 585, 615))
# keep it left of the down tube: line through (775,1070)-(965,1440)
side = (xx - 775) * (1440 - 1070) - (yy - 1070) * (965 - 775)   # >0 => right of line
wheel *= (side < 0)
wheel = soften(wheel, 8) * (1 - fork_box_soft)
a1 = a * (1 - wheel[..., None]) + spin * wheel[..., None]

# --- fork up/down blur on lowers + arch, from the clean original ---
vacc = np.zeros_like(a)
shifts = range(-8, 9)
for s in shifts:
    vacc += np.roll(a, s, axis=0)
vblur = vacc / len(shifts)
fork_m = soften(fork_box, 14) * ramp(yy, 1010, 1100)
a2 = a1 * (1 - fork_m[..., None]) + vblur * fork_m[..., None]
Image.fromarray(a2.clip(0, 255).astype(np.uint8)).save(out)
