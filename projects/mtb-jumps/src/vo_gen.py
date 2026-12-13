import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro('kokoro/kokoro-v1.0.onnx', 'kokoro/voices-v1.0.bin')
VOICE = 'am_michael'
lines = json.load(open('vo_lines.json'))
LEAD = 0.15
for i, l in enumerate(lines):
    nxt = lines[i + 1]['t'] if i + 1 < len(lines) else l['t'] + l['win'] + 3
    room = min(nxt - l['t'] - LEAD - 0.15, l['win'] + 1.0)   # may overhang its picture by up to 1s (J-cut)
    sp = 1.05
    while True:
        a, sr = K.create(l['text'].replace('MTB', 'M T B'), voice=VOICE, speed=sp, lang='en-us')
        # trim leading/trailing silence
        nz = np.where(np.abs(a) > 0.01)[0]
        a = a[max(nz[0] - int(0.03 * sr), 0): nz[-1] + int(0.08 * sr)]
        d = len(a) / sr
        if d <= room or sp >= 1.25: break
        sp = round(min(1.25, sp * d / room + 0.02), 3)
    l.update(file=f'vo/l{i:02d}.wav', dur=round(d, 2), speed=sp, room=round(room, 2), sr=sr)
    sf.write(l['file'], a, sr)
    print(f"{i:02d} t={l['t']:6.1f} dur={d:5.2f} room={room:5.2f} sp={sp} {'OVER' if d > room else ''} {l['text'][:50]}", flush=True)
json.dump(lines, open('vo_lines.json', 'w'), indent=1)
