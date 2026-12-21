#!/usr/bin/env python3
"""Build a vertical "2026 recap" video.

Style: big serif kinetic text that builds word by word in time with the
voiceover ("And with that the 2026 season... comes to an end. Good night"),
then a montage cut on the beat to the end of the soundtrack.

Usage:
  python3 recap/recap.py MEDIA_DIR [-o out.mp4] [--order date|name] [--intro a.mp4,b.jpg,...]
  python3 recap/recap.py --demo            # placeholder cards, to check timing

MEDIA_DIR holds the photos (jpg/png/heic/webp) and clips (mp4/mov) to use.
By default they are sorted by capture date; the first four become the intro
shots unless --intro names them.
"""
import argparse, json, math, os, shutil, subprocess, sys, tempfile, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
PHOTO = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
FEAT = ["lnum"]  # lining (full-height) numerals, so "2026" sits like the reference


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"command failed: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout


def probe_duration(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", str(p)]).strip() or 0)


# ---------------------------------------------------------------- media order
def capture_time(p):
    """Seconds-since-epoch-ish sort key from EXIF / container metadata."""
    try:
        if p.suffix.lower() in PHOTO:
            ex = Image.open(p).getexif()
            dt = ex.get_ifd(0x8769).get(36867) or ex.get(306)
            if dt:
                return dt.replace(":", "").replace(" ", "")
        else:
            out = run(["ffprobe", "-v", "error", "-show_entries", "format_tags=creation_time",
                       "-of", "csv=p=0", str(p)]).strip()
            if out:
                return out.replace("-", "").replace(":", "").replace("T", "")[:14]
    except Exception:
        pass
    return "99999999999999"


def collect_media(folder, order, intro):
    items = [p for p in Path(folder).iterdir() if p.suffix.lower() in PHOTO | VIDEO]
    if not items:
        sys.exit(f"no photos or videos found in {folder}")
    items.sort(key=(lambda p: p.name.lower()) if order == "name"
               else (lambda p: (capture_time(p), p.name.lower())))
    if intro:
        named = [Path(folder) / n if not os.path.isabs(n) else Path(n) for n in intro]
        rest = [p for p in items if p not in named]
        return named, rest
    return items[:4], items[4:]


# ---------------------------------------------------------------- beat cuts
def onsets(audio, start, end):
    """Spectral-flux onset times (s) between start and end, strongest first."""
    tmp = tempfile.mktemp(suffix=".wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-ac", "1", "-ar", "22050", tmp])
    w = wave.open(tmp); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    os.remove(tmp)
    hop, win = 512, 2048
    frames = np.array([x[i:i + win] * np.hanning(win) for i in range(0, len(x) - win, hop)])
    spec = np.log1p(10 * np.abs(np.fft.rfft(frames, axis=1)))
    flux = np.maximum(0, np.diff(spec, axis=0)).sum(1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    t = (np.arange(len(flux)) + 1) * hop / sr
    pk = [i for i in range(2, len(flux) - 2)
          if flux[i] == flux[i - 2:i + 3].max() and flux[i] > 0.5 and start < t[i] < end]
    return sorted(((t[i], flux[i]) for i in pk), key=lambda a: -a[1])


def montage_cuts(audio, start, end, n_shots, min_shot):
    """Pick n_shots-1 cut points on strong onsets, at least min_shot apart."""
    want = n_shots - 1
    chosen = []
    for tm, _ in onsets(audio, start + min_shot, end - min_shot):
        if all(abs(tm - c) >= min_shot for c in chosen):
            chosen.append(tm)
        if len(chosen) == want:
            break
    if len(chosen) < want:  # not enough onsets: fill the longest gaps evenly
        while len(chosen) < want:
            pts = sorted([start] + chosen + [end])
            gaps = [(b - a, a, b) for a, b in zip(pts, pts[1:])]
            g, a, b = max(gaps)
            chosen.append((a + b) / 2)
    return [start] + sorted(chosen) + [end]


# ---------------------------------------------------------------- shots
def render_shot(src, dur, out, cfg, idx):
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    nfr = max(1, round(dur * fps))
    if src.suffix.lower() in PHOTO:
        img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        tmp = out.with_suffix(".png")
        img.save(tmp)
        # slow push-in (alternating direction) on a 2x canvas to avoid zoompan jitter
        z = "1.0+0.07*on/{n}".format(n=nfr) if idx % 2 == 0 else "1.07-0.07*on/{n}".format(n=nfr)
        vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={fps},"
              f"setsar=1,format=yuv420p")
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(fps), "-i", str(tmp),
             "-vf", vf, "-frames:v", str(nfr), "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "16", "-r", str(fps), str(out)])
        tmp.unlink()
    else:
        length = probe_duration(src)
        ss = max(0.0, min(length * 0.3, length - dur - 0.05))
        render_video(src, ss, nfr, out, cfg)


# iPhone HDR (HLG) clips look grey if not tone-mapped to SDR
HDR_TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
               "tonemap=mobius:param=0.3:desat=0,zscale=t=bt709:m=bt709:r=tv,")


def is_hdr(src):
    tr = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
              "stream=color_transfer", "-of", "csv=p=0", str(src)]).strip()
    return tr in ("arib-std-b67", "smpte2084")


def native_rate(src):
    """Source frame rate rounded to a whole number (29.97 -> 30)."""
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=r_frame_rate", "-of", "csv=p=0", str(src)]).strip().split(",")[0]
    n, d = (r.split("/") + ["1"])[:2]
    return max(1, round(float(n) / float(d)))


def lerp_expr(keys, ss):
    """ffmpeg expression in t: a constant, or piecewise-linear over [[clip_time, value], ...]."""
    if not isinstance(keys, list):
        return f"{keys}"
    keys = [(k - ss, v) for k, v in sorted(keys)]
    expr = f"{keys[-1][1]}"
    for (t0, v0), (t1, v1) in reversed(list(zip(keys, keys[1:]))):
        expr = f"if(lt(t,{t1:.4f}),{v0}+({v1}-{v0})*clip((t-{t0:.4f})/{t1 - t0:.4f},0,1),{expr})"
    return expr


def render_video(src, ss, nfr, out, cfg, x=0.5, y=0.5, zoom=1.0):
    """Cut nfr frames from src starting at ss seconds, crop to 9:16 around (x, y)
    (fractions of the frame; x can be [[clip_time, x], ...] to follow the rider),
    zoom in by `zoom`, and tone-map HDR to SDR."""
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    cw = f"(if(gte(iw/ih,{W}/{H}),ih*{W}/{H},iw)/{zoom})"
    ch = f"(if(gte(iw/ih,{W}/{H}),ih,iw*{H}/{W})/{zoom})"
    cx = f"clip(({lerp_expr(x, ss)})*iw-{cw}/2,0,iw-{cw})"
    cy = f"clip(({lerp_expr(y, ss)})*ih-{ch}/2,0,ih-{ch})"
    # Re-time from the frame count at the clip's native rate: some phone files
    # have timestamps that make fps= repeat one frame and skip the next (plays
    # like 20 fps), and an input seek repeats the first frame. Then fps= only
    # has to double frames exactly (30 -> 60) or pass them through (60 -> 60).
    rate = native_rate(src)
    vf = (f"setpts=N/({rate}*TB),"
          f"crop=w='{cw}':h='{ch}':x='{cx}':y='{cy}',scale={W}:{H}:flags=lanczos,"
          + (HDR_TONEMAP if is_hdr(src) else "")
          + f"fps={fps},setsar=1,format=yuv420p")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", str(src), "-vf", vf,
         "-frames:v", str(nfr), "-an", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "16", "-r", str(fps), str(out)])


# ---------------------------------------------------------------- text
def font(cfg, style, size, weight):
    f = ImageFont.truetype(str(ROOT / cfg["fonts"][style]), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def ease_out(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def render_text_frames(cfg, outdir):
    """One RGBA PNG per frame for the whole text section."""
    W, H, fps = cfg["width"], cfg["height"], cfg["fps"]
    tin, rise, tout = cfg["word_in"], cfg["word_rise"], cfg["page_out"]
    end = max(p["end"] for p in cfg["pages"]) + tout
    words = []
    for p in cfg["pages"]:
        for w in p["words"]:
            f = font(cfg, w["font"], w["size"], w["weight"])
            words.append((w, f, p["end"]))
    n = math.ceil(end * fps)
    for i in range(n):
        t = i / fps
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d, ds = ImageDraw.Draw(layer), ImageDraw.Draw(shadow)
        for w, f, pend in words:
            if t < w["t"] or t > pend + tout:
                continue
            a = ease_out((t - w["t"]) / tin)
            if t > pend:
                a *= 1 - (t - pend) / tout
            y = w["y"] + rise * (1 - ease_out((t - w["t"]) / (tin * 1.6)))
            alpha = int(255 * a)
            d.text((w["x"], y), w["text"], font=f, fill=(255, 255, 255, alpha), anchor="mm", features=FEAT)
            ds.text((w["x"], y + 4), w["text"], font=f, fill=(0, 0, 0, int(alpha * 0.45)), anchor="mm", features=FEAT)
        shadow = shadow.filter(ImageFilter.GaussianBlur(10))
        Image.alpha_composite(shadow, layer).save(outdir / f"t{i:04d}.png")
    return end


# ---------------------------------------------------------------- demo media
def make_demo_media(folder, n=18):
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    f = ImageFont.truetype(str(ROOT / "fonts/PlayfairDisplay[wght].ttf"), 90)
    for k in range(n):
        c1, c2 = rng.integers(40, 200, 3), rng.integers(20, 120, 3)
        g = np.linspace(0, 1, 1920)[:, None, None]
        arr = (c1 * (1 - g) + c2 * g).astype(np.uint8).repeat(1080, axis=1)
        im = Image.fromarray(arr)
        ImageDraw.Draw(im).text((540, 1700), f"your photo {k+1}", font=f,
                                fill=(255, 255, 255, 160), anchor="mm")
        im.save(folder / f"demo_{k+1:02d}.jpg", quality=90)
    return folder


# ---------------------------------------------------------------- timelines
def auto_timeline(cfg, media, a, audio, total, work):
    """Intro shots on the voice beats, then a beat-cut montage of the rest."""
    intro, rest = collect_media(media, a.order, a.intro.split(",") if a.intro else None)
    ic, ms = cfg["intro_cuts"], cfg["montage_start"]
    bounds = ic + [ms]
    shots = [(intro[k % len(intro)], bounds[k + 1] - bounds[k]) for k in range(len(ic))]
    pool = rest or intro
    max_shots = int((total - ms) / cfg["montage_min_shot"])
    cuts = montage_cuts(audio, ms, total, max(1, min(len(pool), max_shots)), cfg["montage_min_shot"])
    shots += [(pool[k % len(pool)], e - s) for k, (s, e) in enumerate(zip(cuts, cuts[1:]))]
    fps = cfg["fps"]; clock = 0.0; frames_done = 0; parts = []
    for k, (src, dur) in enumerate(shots):  # accumulate rounding so cuts stay frame-accurate
        clock += dur
        nfr = round(clock * fps) - frames_done
        frames_done += nfr
        out = work / f"shot{k:03d}.mp4"
        print(f"  shot {k+1:2d}/{len(shots)}  {nfr/fps:5.2f}s  {Path(src).name}")
        render_shot(Path(src), nfr / fps, out, cfg, k)
        parts.append(out)
    return parts


def edl_timeline(cfg, edl_path, work):
    """Shots from a JSON list: {"src", "in", "start", "end", optional "x", "y", "zoom"}.
    start/end are timeline seconds (cut on the beat); in is the clip's in-point."""
    edl = json.load(open(edl_path))
    base_dir = Path(edl_path).resolve().parent
    fps = cfg["fps"]; parts = []
    shots = sorted(edl["shots"], key=lambda s: s["start"])
    for k, sh in enumerate(shots):
        src = Path(os.path.expandvars(sh["src"])).expanduser()
        if not src.is_absolute():
            src = base_dir / src
        nfr = round(sh["end"] * fps) - round(sh["start"] * fps)
        out = work / f"shot{k:03d}.mp4"
        print(f"  shot {k+1:2d}/{len(shots)}  {sh['start']:5.2f}-{sh['end']:5.2f}  {src.name} @ {sh['in']}s")
        render_video(src, sh["in"], nfr, out, cfg, sh.get("x", 0.5), sh.get("y", 0.5), sh.get("zoom", 1.0))
        parts.append(out)
    return parts


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", nargs="?", help="folder of photos/clips")
    ap.add_argument("-o", "--out", default="recap_2026.mp4")
    ap.add_argument("--style", default=str(ROOT / "recap/style.json"))
    ap.add_argument("--order", choices=["date", "name"], default="date")
    ap.add_argument("--intro", help="comma-separated files for the 4 intro shots")
    ap.add_argument("--demo", action="store_true", help="use placeholder cards")
    ap.add_argument("--edl", help="JSON shot list: exact clip, in-point, timeline start/end and crop per shot")
    a = ap.parse_args()

    cfg = json.load(open(a.style))
    audio = ROOT / cfg["audio"]
    total = probe_duration(audio)
    work = Path(tempfile.mkdtemp(prefix="recap_"))
    try:
        fps = cfg["fps"]
        if a.edl:
            parts = edl_timeline(cfg, a.edl, work)
        else:
            media = make_demo_media(work / "demo") if a.demo else a.media
            if not media:
                ap.error("give a media folder, --edl or --demo")
            parts = auto_timeline(cfg, media, a, audio, total, work)
        lst = work / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        base = work / "base.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(base)])

        print("  rendering text...")
        tdir = work / "text"; tdir.mkdir()
        render_text_frames(cfg, tdir)

        print("  compositing...")
        fc = (f"[0:v]{cfg['grade']},format=yuv420p[g];"
              f"[1:v]format=rgba[t];[g][t]overlay=0:0:eof_action=pass:format=auto,format=yuv420p[v]")
        run(["ffmpeg", "-v", "error", "-y", "-i", str(base),
             "-framerate", str(fps), "-i", str(tdir / "t%04d.png"), "-i", str(audio),
             "-filter_complex", fc, "-map", "[v]", "-map", "2:a",
             "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
             "-movflags", "+faststart", str(a.out)])
        print(f"done: {a.out} ({probe_duration(a.out):.2f}s)")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
