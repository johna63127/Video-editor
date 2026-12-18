"""Render the BC15R dummy short: cut list, captions, banners, flashes -> ffmpeg (x264 medium CRF 16)."""
import sys, os, subprocess, time
import numpy as np
from multiprocessing import Pool
import shots as S
import overlay as O

FPS = 30
DUR = 29.70
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/833245349973/scratchpad/d3/render"

# (start, end, fn(local_t), banner, caption_y)
CUTS = [
    (0.00, 1.95, lambda t: S.shot_ride_dusk_chase(t), None, 864),
    (1.95, 2.78, lambda t: S.face_shot(t, "smirk", "dusk"), "NOT ANYMORE", 1010),
    (2.78, 3.90, lambda t: S.shot_ride_dusk_side(t), None, 864),
    (3.90, 5.45, lambda t: S.shot_ride_black(t), None, 864),
    (5.45, 6.84, lambda t: S.face_shot(t, "shock", "dark"), "LIGHTS OUT", 1010),
    (6.84, 8.33, lambda t: S.shot_mystery(t), None, 864),
    (8.33, 10.48, lambda t: S.shot_scale(t), None, 864),
    (10.48, 11.95, lambda t: S.shot_desk(t), None, 864),
    (11.95, 13.35, lambda t: S.shot_screen(t), None, 864),
    (13.35, 14.80, lambda t: S.shot_screen(t, click_t=0.3, zoom=1.45), None, 864),
    (14.80, 16.55, lambda t: S.shot_product_beam(t), None, 864),
    (16.55, 18.45, lambda t: S.shot_slice(t), None, 864),
    (18.45, 19.58, lambda t: S.shot_porch(t * 1.6), None, 864),
    (19.58, 21.62, lambda t: S.shot_install(t + 0.33), None, 864),
    (21.62, 22.85, lambda t: S.shot_usb(t), None, 864),
    (22.85, 24.12, lambda t: S.shot_battery(t), None, 864),
    (24.12, 25.15, lambda t: S.face_shot(t, "smirk", "night"), "ALL SET", 1010),
    (25.15, 26.35, lambda t: S.shot_ride_night(t), None, 864),
    (26.35, 27.05, lambda t: S.face_shot(t, "hype", "night"), "AFTER DARK", 1010),
    (27.05, 28.65, lambda t: S.shot_end(t), None, 1085),
    # story loop: the dusk ride picks up 1.05 s before frame 1, so "...because without it" runs into the hook
    (28.65, DUR + 0.01, lambda t: S.shot_ride_dusk_chase(t - (DUR - 28.65)), None, 864),
]

# caption tokens (start s) from Whisper on the final voice track; each shows until the next one or its sentence end
SENT_END = [2.726, 6.765, 10.405, 14.686, 18.413, 21.563, 25.072, 27.203, 29.62]
TOKENS = [
    [("winter rides", 0.0), ("end at", 0.52), ("5pm", 0.9), ("not anymore", 2.1)],
    [("the sun", 2.8), ("drops", 3.14), ("the trail", 3.96), ("goes black", 4.2), ("and every", 5.0), ("root", 5.56),
     ("becomes", 5.9), ("a guess", 6.22)],
    [("one fix", 6.9), ("brings", 7.3), ("the trail", 7.56), ("back", 7.94), ("it weighs", 8.36), ("just", 8.7),
     ("109 grams", 8.98)],
    [("the fenix", 10.54), ("bc15r", 10.96), ("$36.49", 12.34), ("on", 13.04), ("apxbike.com", 13.42)],
    [("400 lumens", 14.9), ("a cut-off", 15.88), ("beam", 16.16), ("and ip66", 16.64), ("for the", 17.62), ("rain", 18.0)],
    [("showed up", 18.5), ("at my", 18.94), ("door", 19.2), ("clicked", 19.42), ("onto", 19.98), ("the bars", 20.16),
     ("no tools", 20.54)],
    [("usb-c", 21.74), ("charging", 22.28), ("up to", 22.58), ("31.5", 23.18), ("hours", 24.16), ("of runtime", 24.42)],
    [("now my", 25.22), ("ride starts", 25.58), ("when the", 26.06), ("sun", 26.42), ("goes down", 26.62)],
    [("check out", 27.4), ("the link", 27.62), ("in my bio", 27.86), ("because", 28.7), ("without it", 28.96)],
]
CAPS = []
for sent, end in zip(TOKENS, SENT_END):
    for k, (txt, st) in enumerate(sent):
        en = sent[k + 1][1] if k + 1 < len(sent) else end + 0.08
        CAPS.append((st, en, txt))


def frame(i):
    t = i / FPS
    for ci, (a, b, fn, ban, cy) in enumerate(CUTS):
        if a <= t < b:
            break
    lt = t - a
    img = fn(lt)
    if ci == 0:
        O.title3d(img, ["WINTER", "RIDES"], -1, 515, 300, t, size=150, depth=12)
        O.title3d(img, ["END AT", "5PM?"], 1, 515, 470, t - 0.15, size=150, depth=12)
    if ban:
        O.banner(img, ban, lt)
    for st, en, txt in CAPS:
        if st <= t < en:
            O.caption(img, txt, t - st, y=cy)
    k = int(round(lt * FPS))
    if ci > 0:
        O.flash(img, 0.6 if k < 2 else 0.25 if k < 4 else 0)
    return img.tobytes()


def stills(times, path):
    import cv2
    os.makedirs(path, exist_ok=True)
    for tt in times:
        i = int(round(tt * FPS))
        img = np.frombuffer(frame(i), np.uint8).reshape(1920, 1080, 3)
        cv2.imwrite(f"{path}/f_{tt:05.2f}.jpg", img[..., ::-1])


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "stills":
        stills([float(x) for x in sys.argv[3].split(",")], OUT_DIR)
        sys.exit()
    os.makedirs(OUT_DIR, exist_ok=True)
    n = int(round(DUR * FPS))
    out = os.path.join(OUT_DIR, "video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    t0 = time.time()
    with Pool(4) as pool:
        for k, b in enumerate(pool.imap(frame, range(n), chunksize=2)):
            ff.stdin.write(b)
            if k % 60 == 0:
                print(f"{k}/{n} {time.time() - t0:.0f}s", flush=True)
    ff.stdin.close(); ff.wait()
    print("done", out, f"{time.time() - t0:.0f}s")
