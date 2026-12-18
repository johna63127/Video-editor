"""Read-then-say voice-over guide: one countdown per line.

For each voice-over line: READ (the line big, take your time), 3-2-1, GO (words turn yellow at the pace to say
them while the matching part of the Short plays underneath), then the next line. Silent, so it works with
phone screen recording. Every line is its own take; place them afterwards with place_vo_lines.py.

    python3 make_vo_countdown.py SHORT.mp4 OUT.mp4 [--words short_words.json]
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw
from make_vo_guide import font, lines_from, wrap, YEL, WHITE, GREY

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
VX, VY, VW, VH = 270, 960, 540, 960            # footage window under the text (9:16)
GREEN = (80, 220, 120)
F_HEAD, F_LINE, F_SMALL, F_BIG, F_GO = font(38, 700), font(70, 800), font(40, 600), font(330, 800), font(120, 800)


def plan(lines):
    """Timeline of phases: (kind, t0, t1, line index)."""
    P, t = [('intro', 0, 4.0, -1)], 4.0
    for i, l in enumerate(lines):
        n = len(l['words'])
        read = max(3.5, 0.45 * n)
        say = (l['end'] - l['start']) + 0.8
        P += [('read', t, t + read, i), ('count', t + read, t + read + 3, i), ('go', t + read + 3, t + read + 3 + say, i)]
        t += read + 3 + say
        P.append(('done', t, t + 1.0, i)); t += 1.0
    P.append(('end', t, t + 3.0, -1))
    return P


def draw_line(d, words, y, col_fn, f=F_LINE, step=92):
    for row in wrap(d, words, f, W - 160):
        x = 80
        for w in row:
            d.text((x, y), w['word'], font=f, fill=col_fn(w))
            x += d.textlength(w['word'] + ' ', font=f)
        y += step
    return y


def frame(t, P, lines):
    im = Image.new('RGB', (W, H), (12, 12, 12)); d = ImageDraw.Draw(im)
    kind, t0, t1, i = next(p for p in P if p[1] <= t < p[2]) if t < P[-1][2] else P[-1]
    n = len(lines)
    if kind == 'intro':
        d.text((W / 2, 300), 'Start recording,', font=F_LINE, fill=WHITE, anchor='mm')
        d.text((W / 2, 400), 'then press play', font=F_LINE, fill=WHITE, anchor='mm')
        d.text((W / 2, 560), f'{n} lines. For each one:', font=F_SMALL, fill=GREY, anchor='mm')
        d.text((W / 2, 630), 'READ it  >  3 2 1  >  SAY it', font=F_SMALL, fill=YEL, anchor='mm')
        d.text((W / 2, 800), f'starting in {int(t1 - t) + 1}', font=F_SMALL, fill=GREY, anchor='mm')
        return im
    if kind == 'end':
        d.text((W / 2, 400), "That's all of them", font=F_LINE, fill=YEL, anchor='mm')
        d.text((W / 2, 500), 'stop recording', font=F_LINE, fill=WHITE, anchor='mm')
        return im
    l = lines[i]
    d.text((70, 80), f'LINE {i + 1} OF {n}', font=F_HEAD, fill=GREY, anchor='lm')
    if kind == 'read':
        d.text((W - 70, 80), 'READ IT', font=F_HEAD, fill=WHITE, anchor='rm')
        y = draw_line(d, l['words'], 170, lambda w: WHITE)
        d.text((80, y + 30), f'countdown in {t1 - t:.0f}', font=F_SMALL, fill=GREY)
    elif kind == 'count':
        d.text((W - 70, 80), 'GET READY', font=F_HEAD, fill=YEL, anchor='rm')
        draw_line(d, l['words'], 170, lambda w: GREY, F_SMALL, 54)
        d.text((W / 2, 620), str(int(t1 - t) + 1), font=F_BIG, fill=YEL, anchor='mm')
    elif kind == 'go':
        d.text((W - 70, 80), 'SAY IT', font=F_HEAD, fill=GREEN, anchor='rm')
        lt = l['start'] + (t - t0) - 0.2       # Short time; small lead so the first word lights as you start
        y = draw_line(d, l['words'], 170, lambda w: YEL if lt >= w['start'] else WHITE)
        frac = min(1, max(0, (t - t0) / (t1 - t0)))
        d.rounded_rectangle((80, y + 20, W - 80, y + 38), 9, fill=(60, 60, 60))
        d.rounded_rectangle((80, y + 20, 80 + (W - 160) * frac, y + 38), 9, fill=GREEN)
    elif kind == 'done':
        d.text((W - 70, 80), 'NICE', font=F_HEAD, fill=GREEN, anchor='rm')
        draw_line(d, l['words'], 170, lambda w: GREY, F_SMALL, 54)
        nxt = f'next: line {i + 2}' if i + 1 < n else 'last one done'
        d.text((W / 2, 620), nxt, font=F_LINE, fill=WHITE, anchor='mm')
    return im


def main():
    a = sys.argv[1:]
    src, out = a[0], a[1]
    words = json.load(open(a[a.index('--words') + 1] if '--words' in a else os.path.join(HERE, 'short_words.json')))
    lines = [l for l in lines_from(words) if not l['cam']]
    P = plan(lines)
    total = P[-1][2]; N = int(total * FPS)
    # the matching stretch of the Short plays (muted) under each GO phase
    gos = [(t0, t1, lines[i]) for k, t0, t1, i in P if k == 'go']
    fc = [f'[1:v]split={len(gos)}' + ''.join(f'[s{k}]' for k in range(len(gos)))]
    cur = '0:v'
    for k, (t0, t1, l) in enumerate(gos):
        a0 = max(0, l['start'] - 0.2)
        fc.append(f'[s{k}]trim=start={a0:.3f}:duration={t1 - t0:.3f},setpts=PTS-STARTPTS+{t0:.3f}/TB,'
                  f'scale={VW}:{VH}[c{k}]')
        fc.append(f"[{cur}][c{k}]overlay={VX}:{VY}:eof_action=pass:enable='between(t,{t0:.3f},{t1:.3f})'[o{k}]")
        cur = f'o{k}'
    fc.append(f'[{cur}]format=yuv420p[v]')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', src, '-filter_complex', ';'.join(fc), '-map', '[v]', '-t', f'{total:.3f}',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-an', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(N):
        p.stdin.write(frame(f / FPS, P, lines).tobytes())
    p.stdin.close(); p.wait()
    json.dump([dict(line=i + 1, text=' '.join(w['word'] for w in lines[i]['words']), short_start=lines[i]['start'],
                    guide_go=round(t0, 2)) for k, t0, t1, i in P if k == 'go'],
              open(os.path.splitext(out)[0] + '_plan.json', 'w'), indent=1)
    print('wrote', out, f'{total:.1f}s')


if __name__ == '__main__':
    main()
