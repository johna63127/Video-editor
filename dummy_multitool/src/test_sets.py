import numpy as np, cv2, math, time
from eng3d import *
from actors import *
import sets as S
W,H=1080,1920
outs=[]
def go(mesh,light,sky,cam):
    img=sky_gradient(W,H,sky); t=time.time(); render(mesh,cam,img,light); print(len(mesh), round(time.time()-t,3)); return cv2.resize(img,(360,640),interpolation=cv2.INTER_AREA)
# desert
m,L,sky=S.build_desert()
x=6; pos=np.array([x,S.desert_h(x,0),0]); pitch=-math.atan(S.SLOPE_D)
bm,g,p,R=bike_world(pos,pitch=pitch,bar_twist=-0.5)
P=rider_on_bike(R,pos,g,p,expr='shock')
cam=Camera(pos+R@np.array([-3.0,1.9,0.9]), pos+R@np.array([1.5,0.7,0]),fov=55)
outs.append(go(cat([m,bm,dummy_mesh(P)]),L,sky,cam))
# trailhead
m,L,sky=S.build_trailhead()
P=pose_walk((0,0,0),0,0.8,expr='annoyed')
bm,g,p,R=bike_world((0.4,0,-0.55),bar_twist=0.55)
cam=Camera((0.2,1.3,5.5),(0.2,0.9,-1),fov=42)
outs.append(go(cat([m,bm,dummy_mesh(P)]),L,sky,cam))
# living
m,L,sky=S.build_living()
P=pose_sit((0,0.5,-1.55),math.pi/2*0+0, expr='smirk')
cam=Camera((0,1.2,2.6),(0,0.95,-1.5),fov=40)
outs.append(go(cat([m,dummy_mesh(pose_sit((0,0.52,-1.6),-math.pi/2,expr='smirk',hand_l=(0.1,1.05,-1.25),hand_r=(0.18,1.05,-1.25)))]),L,sky,cam))
# garage
m,L,sky=S.build_garage()
bm,g,p,R=bike_world((0,0.35,-0.6),bar_twist=0.3)
P=pose_stand((1.0,0,-0.35),yaw=math.pi,expr='hype',hand_r=g[1]+np.array([0.05,0.05,0]))
cam=Camera((0.6,1.4,3.6),(0.3,1.0,-0.6),fov=42)
outs.append(go(cat([m,bm,dummy_mesh(P)]),L,sky,cam))
# park
m,L,sky=S.build_park()
x=S.KICK_X+1.2; pos=np.array([x,S.park_h(x,0)+0.9,0])
bm,g,p,R=bike_world(pos,pitch=0.15)
P=rider_on_bike(R,pos,g,p,expr='hype')
cam=Camera(pos+np.array([-0.5,0.4,6.0]),pos+np.array([0.5,0.3,0]),fov=45)
outs.append(go(cat([m,bm,dummy_mesh(P)]),L,sky,cam))
cv2.imwrite('/tmp/claude-0/s/516707754617/scratchpad/sets.jpg',np.hstack(outs))
