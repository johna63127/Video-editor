"""Place voice-over takes onto the Short's timeline, line by line.

Works with the countdown guide (one take per line, redos fine) or a straight read-through:
the recording is split at pauses, each piece is transcribed on its own (whisper drops words on long files),
its words are matched to the script, and for every line the LAST complete take wins, so a redo replaces a
fumble. Each line's first word is put where that line starts in the Short.

    python3 place_vo_lines.py RECORDING OUT.wav OUT_words.json [--words short_words.json]
    python3 short.py ../../../output/short_final.mp4 --vo OUT.wav --words OUT_words.json
"""
import difflib, json, os, re, subprocess, sys
import numpy as np
from make_vo_guide import lines_from

HERE = os.path.dirname(os.path.abspath(__file__))
SR, TOTAL = 48000, 27.02
norm = lambda s: re.sub(r"[^a-z0-9']", '', s.lower())


def envelope(x):
    hop = int(0.02 * SR)
    e = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) + 1e-9 for i in range(0, len(x) - hop, hop)])
    db = 20 * np.log10(e)
    return db, max(np.percentile(db, 10) + 12, -50)


def onset(db, thr, t_guess, t_max, t_min):
    """where the voice really starts (whisper's first-word time at the top of a piece is often early):
    the first rise from quiet to voice after the previous word ended"""
    lo = max(0, int(max(t_min, t_guess - 0.4) / 0.02))
    for f in range(max(lo, 5), min(len(db) - 3, int(t_max / 0.02))):
        if db[f:f + 3].min() > thr + 10 and db[f - 5:f].max() <= thr + 10: return f * 0.02   # voice, not a breath
    return t_guess


def speech_regions(x, gap=0.6, pad=0.2):
    db, thr = envelope(x)
    on = db > thr
    regs, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            regs.append([i * 0.02, j * 0.02]); i = j
        else:
            i += 1
    merged = []
    for r in regs:
        if merged and r[0] - merged[-1][1] < gap: merged[-1][1] = r[1]
        else: merged.append(r)
    return [(max(0, a - pad), b + pad) for a, b in merged if b - a > 0.25]


def main():
    a = sys.argv[1:]
    rec, out_wav, out_json = a[0], a[1], a[2]
    script = json.load(open(a[a.index('--words') + 1] if '--words' in a else os.path.join(HERE, 'short_words.json')))
    lines = [l for l in lines_from(script) if not l['cam']]
    flat = [(k, norm(w['word'])) for k, l in enumerate(lines) for w in l['words']]
    audio = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', rec, '-vn', '-ac', '1', '-ar', str(SR),
                                          '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    from faster_whisper import WhisperModel
    m = WhisperModel('small', device='cpu', compute_type='int8')
    cands = {k: [] for k in range(len(lines))}; every = []
    for r0, r1 in speech_regions(audio):
        seg = audio[int(r0 * SR):int(r1 * SR)][::3].copy()           # 16 kHz for whisper
        ss, _ = m.transcribe(seg, language='en', word_timestamps=True, beam_size=5, condition_on_previous_text=False)
        heard = [dict(word=w.word.strip(), start=r0 + w.start, end=r0 + w.end) for s in ss for w in s.words]
        every += heard
        if not heard: continue
        sm = difflib.SequenceMatcher(None, [f for _, f in flat], [norm(h['word']) for h in heard], autojunk=False)
        owner = [None] * len(heard); hits = [0] * len(heard)
        for blk in sm.get_matching_blocks():
            for q in range(blk.size):
                owner[blk.b + q] = flat[blk.a + q][0]; hits[blk.b + q] = 1
        for q in range(len(heard)):                                    # unmatched words join a neighbour's line
            if owner[q] is None:
                owner[q] = next((owner[p] for p in range(q - 1, -1, -1) if owner[p] is not None),
                                next((owner[p] for p in range(q + 1, len(heard)) if owner[p] is not None), None))
        for k in set(o for o in owner if o is not None):
            idx = [q for q in range(len(heard)) if owner[q] == k]
            cov = sum(hits[q] for q in idx) / len(lines[k]['words'])
            cands[k].append(dict(cov=cov, words=heard[idx[0]:idx[-1] + 1]))
    out = np.zeros(int(TOTAL * SR), np.float32); placed = []
    for k, l in enumerate(lines):
        good = [c for c in cands[k] if c['cov'] >= 0.6]
        pick = good[-1] if good else (max(cands[k], key=lambda c: c['cov']) if cands[k] else None)
        if not pick:
            print(f'line {k + 1}: NOT FOUND'); continue
        ws = [dict(w) for w in pick['words']]
        db, thr = envelope(audio) if k == 0 else (db, thr)
        prev_end = max([w['end'] for w in every if w['end'] <= ws[0]['start'] + 0.05] or [0])
        real = onset(db, thr, ws[0]['start'], ws[0]['end'], prev_end)
        ws[0]['start'] = real
        t0, t1 = max(prev_end + 0.02, ws[0]['start'] - 0.2), ws[-1]['end'] + 0.25   # lead-in keeps soft starts like the S in Stop
        clip = audio[int(t0 * SR):int(t1 * SR)].copy()
        fade = int(0.03 * SR); clip[:fade] *= np.linspace(0, 1, fade); clip[-fade:] *= np.linspace(1, 0, fade)
        shift = l['start'] - ws[0]['start']
        s0 = int((t0 + shift) * SR)
        if s0 < 0: clip, s0 = clip[-s0:], 0
        clip = clip[:max(0, len(out) - s0)]
        out[s0:s0 + len(clip)] += clip
        placed += [dict(word=w['word'], start=round(w['start'] + shift, 3), end=round(w['end'] + shift, 3), src='vo')
                   for w in ws]
        nxt = lines[k + 1]['start'] if k + 1 < len(lines) else TOTAL
        warn = '  (runs into the next line!)' if ws[-1]['end'] + shift > nxt + 0.05 else ''
        print(f'line {k + 1}: {len(good)} good take(s), using the one at {ws[0]["start"]:.1f}s '
              f'(match {pick["cov"]:.0%}) -> {l["start"]:.2f}s  "{" ".join(w["word"] for w in ws)}"{warn}')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', out_wav],
                   input=out.tobytes(), check=True)
    cam = [w for w in script if w.get('src') == 'on-camera']
    json.dump(sorted(placed + cam, key=lambda w: w['start']), open(out_json, 'w'), indent=1)
    print('wrote', out_wav, out_json)


if __name__ == '__main__':
    main()
