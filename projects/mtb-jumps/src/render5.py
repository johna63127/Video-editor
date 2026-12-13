import json, engine as E, time, sys
shots=json.load(open('shots5.json'))
for s in shots:
    s['ov']=[tuple(o) for o in s['ov']]
order=sorted(range(len(shots)), key=lambda i: -(E.shot_dur(shots[i]) * (8 if shots[i].get('speed',1)!=1 and shots[i].get('freeze') is None else 1)))
t=time.time()
only=set(int(x) for x in sys.argv[1:]) if len(sys.argv)>1 else None
import concurrent.futures as cf
tasks=[E.build(shots[i], i) for i in order if only is None or i in only]
with cf.ThreadPoolExecutor(4) as ex:
    futs={ex.submit(E.run,a): o for a,o in tasks}
    for f in cf.as_completed(futs):
        try: f.result(); print('done', futs[f].split('/')[-1], round(time.time()-t), flush=True)
        except Exception as e: print('FAIL', futs[f], e, flush=True)
print('ALL DONE', round(time.time()-t))
