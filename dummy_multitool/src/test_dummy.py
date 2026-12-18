import numpy as np, cv2, time, math
from eng3d import *
from actors import *
W,H=1080*2,1920*2
img=sky_gradient(W,H,[(0,(230,200,170)),(1,(200,190,180))])
t0=time.time()
bm,grips,peds,R=bike_world((0,0,0),wheel_ang=0.3,bar_twist=0.0)
P=rider_on_bike(R,np.zeros(3),grips,peds,expr='hype')
m=cat([bm,dummy_mesh(P), quad((-3,0,-3),(3,0,-3),(3,0,3),(-3,0,3),(120,170,190),nx=8,ny=8)])
print('tris',len(m), time.time()-t0)
cam=Camera((2.4,1.7,3.2),(0,0.95,0),fov=40)
L=Light()
t0=time.time(); render(m,cam,img,L); print('render',time.time()-t0)
out=cv2.resize(img,(540,960),interpolation=cv2.INTER_AREA)
img2=sky_gradient(W,H,[(0,(230,200,170)),(1,(200,190,180))])
P2=pose_stand((0,0,0),yaw=0,expr='annoyed')
cam2=Camera((1.5,1.6,0.25),(0,1.55,0),fov=30)
render(cat([dummy_mesh(P2)]),cam2,img2,L)
out2=cv2.resize(img2,(540,960),interpolation=cv2.INTER_AREA)
img3=sky_gradient(W,H,[(0,(230,200,170)),(1,(200,190,180))])
cam3=Camera((0.2,1.3,4.0),(0,0.95,0),fov=38)
render(cat([bm,dummy_mesh(P)]),cam3,img3,L)
out3=cv2.resize(img3,(540,960),interpolation=cv2.INTER_AREA)
cv2.imwrite('/tmp/claude-0/s/516707754617/scratchpad/t1.jpg',np.hstack([out,out2,out3]))
