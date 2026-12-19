"""Render the HOTO Air Pump Pocket dummy short (story loop): cut list, captions, banners, flashes -> ffmpeg."""
import sys, os, subprocess, time
import numpy as np
from multiprocessing import Pool
import shots_hoto as S
import overlay as O

FPS = 30
DUR = 28.90
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/833245349973/scratchpad/d4/render"
LOOP_IN = 27.95

# (start, end, fn(local_t), banner, caption_y)
CUTS = [
    (0.00, 1.52, lambda t: S.shot_hook(t), None, 864),
    (1.52, 2.72, lambda t: S.face_shot(t, "annoyed" if t < 0.3 else "smirk", "desert"), "NOT ANYMORE", 1010),
    (2.72, 4.30, lambda t: S.shot_ride_desert(t), None, 864),
    (4.30, 5.10, lambda t: S.shot_tire_soft(t), None, 864),
    (5.10, 6.55, lambda t: S.shot_pump_forever(t), None, 864),
    (6.55, 8.05, lambda t: S.shot_shop_front(t), None, 864),
    (8.05, 9.00, lambda t: S.shot_shop_inside(t), None, 864),
    (9.00, 9.98, lambda t: S.shot_shop_inside(t, close=True), None, 864),
    (9.98, 11.40, lambda t: S.shot_reveal(t), None, 864),
    (11.40, 12.60, lambda t: S.shot_price(t), None, 864),
    (12.60, 14.00, lambda t: S.shot_screen(t), None, 864),
    (14.00, 15.10, lambda t: S.shot_pocket(t), None, 864),
    (15.10, 16.40, lambda t: S.shot_psi(t), None, 864),
    (16.40, 17.45, lambda t: S.shot_psi(t, close=True), None, 864),
    (17.45, 18.35, lambda t: S.shot_flick(t), None, 864),
    (18.35, 19.60, lambda t: S.shot_setup(t), None, 864),
    (19.60, 20.85, lambda t: S.shot_presets(t), None, 864),
    (20.85, 22.25, lambda t: S.shot_battery(t), None, 864),
    (22.25, 23.75, lambda t: S.face_shot(t, "hype", "gold"), "TOO EASY", 1010),
    (23.75, 25.40, lambda t: S.shot_topup(t), None, 864),
    (25.40, 26.75, lambda t: S.shot_ride_jump(t), None, 864),
    (26.75, LOOP_IN, lambda t: S.shot_end(t), None, 960),
    # story loop: the pumping picks up 0.95 s before frame 1, so "...or it's" runs into "200 pumps for one tire"
    (LOOP_IN, DUR + 0.01, lambda t: S.shot_hook(t - (DUR - LOOP_IN)), None, 864),
]

# caption tokens (start s) from Whisper on the final voice track
SENT_END = [2.46, 6.38, 9.88, 13.94, 17.28, 20.62, 23.58, 26.56, 28.88]
TOKENS = [
    [("200 pumps", 0.0), ("for one", 0.7), ("tire", 1.16), ("not anymore", 1.84)],
    [("halfway", 2.84), ("down the trail", 3.08), ("my tire", 3.76), ("went soft", 4.24), ("and the", 4.8),
     ("mini pump", 5.22), ("took", 5.64), ("forever", 5.84)],
    [("so i hit", 6.66), ("the bike shop", 7.22), ("and the", 7.72), ("mechanic", 8.1), ("said", 8.34),
     ("one thing", 8.62), ("fixes this", 9.2)],
    [("the hoto", 10.02), ("air pump", 10.42), ("pocket", 10.86), ("$59.99", 11.48), ("on", 12.32),
     ("apxbike.com", 12.66)],
    [("it fits", 14.04), ("in your", 14.36), ("pocket", 14.6), ("and pumps", 14.92), ("up to", 15.36), ("150", 15.64),
     ("psi", 16.46)],
    [("flick", 17.52), ("the arm", 17.62), ("it's set up", 18.16), ("in five", 18.56), ("seconds", 18.98),
     ("and saves", 19.34), ("two", 19.98), ("presets", 20.26)],
    [("and a", 20.92), ("2,000", 21.18), ("milliamp hour", 21.62), ("battery", 22.26), ("is built", 22.62),
     ("right in", 23.06)],
    [("now a", 23.8), ("soft tire", 24.1), ("is a", 24.56), ("quick stop", 24.92), ("not the end", 25.6),
     ("of my ride", 26.06)],
    [("check out", 26.8), ("the link", 27.04), ("in my bio", 27.28), ("or it's", 28.06)],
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
        O.title3d(img, ["200", "PUMPS"], 0, 515, 300, t, size=150, depth=12)
        O.title3d(img, ["FOR ONE", "TIRE?"], 1, 515, 470, t - 0.15, size=150, depth=12)
    if ban:
        O.banner(img, ban, lt)
    for st, en, txt in CAPS:
        if st <= t < en:
            O.caption(img, txt, t - st, y=cy)
    k = int(round(lt * FPS))
    if ci > 0 and ci < len(CUTS) - 1:
        O.flash(img, 0.6 if k < 2 else 0.25 if k < 4 else 0)
    elif ci == len(CUTS) - 1:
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
