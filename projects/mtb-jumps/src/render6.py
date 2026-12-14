import json, engine as E, time, sys, shutil, os
D = json.load(open('shots6.json')); shots = D['shots']
s5 = json.load(open('shots5.json'))
IGN = ('mus', 'stop_at', 'drop', 'snap')
key = lambda s: json.dumps({k: v for k, v in s.items() if k not in IGN}, sort_keys=True)
k5 = {}
for i, s in enumerate(s5): k5.setdefault(key(s), i)
todo = []
for i, s in enumerate(shots):
    j = k5.get(key(s))
    if j is not None and os.path.exists(f'segs5/s{j:03d}.mp4'):
        shutil.copy(f'segs5/s{j:03d}.mp4', f'segs6/s{i:03d}.mp4')
    else:
        todo.append(i)
print('reused', len(shots) - len(todo), 'render', len(todo), todo, flush=True)
for s in shots: s['ov'] = [tuple(o) for o in s['ov']]
order = sorted(todo, key=lambda i: -(E.shot_dur(shots[i]) * (8 if shots[i].get('speed', 1) < 1 and shots[i].get('freeze') is None else 1)))
t = time.time()
import concurrent.futures as cf
tasks = [E.build(shots[i], i) for i in order]
with cf.ThreadPoolExecutor(4) as ex:
    futs = {ex.submit(E.run, a): o for a, o in tasks}
    for f in cf.as_completed(futs):
        try: f.result(); print('done', futs[f].split('/')[-1], round(time.time() - t), flush=True)
        except Exception as e: print('FAIL', futs[f], e, flush=True)
print('ALL DONE', round(time.time() - t))
