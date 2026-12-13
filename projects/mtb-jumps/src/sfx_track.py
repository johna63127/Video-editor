import json, subprocess, numpy as np, os, engine as E
SR = 48000
def load(p):
    raw = subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
S = 'sfx/'
whoosh, pop, cam = load(S+'1491.mp3'), load(S+'2356.mp3'), load(S+'1430.mp3')
def peak(a):
    env = np.abs(a).max(axis=1); return int(np.argmax(env))
wpk = peak(whoosh)
shots = json.load(open('shots.json'))
TOTAL = 330.0
out = np.zeros((int(TOTAL * SR) + SR, 2), np.float32)
def add(clip, t, g):
    i = int(t * SR)
    if i < 0: clip = clip[-i:]; i = 0
    n = min(len(clip), len(out) - i)
    out[i:i+n] += clip[:n] * g
t = 0.0
WH = ('step', 'title', 'm0', 'm1', 'm2', 'm3', 'end')
NOPOP = ('profile', 'loose', 'land', 'ladder', 'harsh0', 'step', 'title', 'end', 'm1', 'm2', 'm3', 'wm')
ev = []
for s in shots:
    d = E.shot_dur(s)
    names = [os.path.basename(o[0])[:-4] for o in s['ov']]
    if s.get('freeze') is not None and any(n in ('pedals','yank','pushfeet','chest','calm','spot','susp') for n in names):
        add(cam, t, 0.45); ev.append(('cam', round(t, 2)))
    for (png, a, b), n in zip(s['ov'], names):
        a = max(0, a)
        if n.startswith(WH):
            add(whoosh, t + a - wpk / SR, 0.40); ev.append(('whoosh', n, round(t + a, 2)))
        elif not n.startswith(NOPOP):
            add(pop, t + a, 0.32); ev.append(('pop', n, round(t + a, 2)))
    t += d
out = out[:int(TOTAL * SR)]
print(len(ev), 'events; peak', float(np.abs(out).max()))
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s16le','sfx_track.wav'], input=np.clip(out,-1,1).tobytes(), check=True)
