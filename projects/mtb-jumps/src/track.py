import subprocess, numpy as np, sys, json
from scipy import ndimage
src, = sys.argv[1:2]
W,H=480,270
raw=subprocess.run(['ffmpeg','-v','error','-i',src,'-vf',f'fps=30,scale={W}:{H}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
fr=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(np.float32)
bg=np.median(fr,axis=0)
D=np.abs(fr-bg)>28
noisy=D.mean(axis=0)>0.12
noisy=ndimage.binary_dilation(noisy,iterations=2)
out=[]
for i,f in enumerate(fr):
    d=(np.abs(f-bg)>28)&~noisy
    d=ndimage.binary_opening(d,iterations=1)
    d=ndimage.binary_dilation(d,iterations=3)
    lab,n=ndimage.label(d)
    if n==0: out.append(None); continue
    sizes=ndimage.sum(d,lab,range(1,n+1))
    k=np.argmax(sizes)+1
    if sizes[k-1]<60: out.append(None); continue
    ys,xs=np.where(lab==k)
    out.append([round(i/30,3),round(xs.mean()/W,3),round(ys.mean()/H,3),round((xs.max()-xs.min())/W,3),round((ys.max()-ys.min())/H,3),int(sizes[k-1])])
for o in out:
    if o: print(o)
