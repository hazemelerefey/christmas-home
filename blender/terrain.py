# the lie of the land around the house, shared by the far view, the garden mesh and the light bake.
# Blender coordinates: the garden is at y<0, the big window looks toward -x. Far view centre C.
import numpy as np
C=(-1.0,-10.5); LAKE=-8.5
_r=np.random.RandomState(7); _p=_r.permutation(4096); _g=_r.rand(4096)*2*np.pi
def pn(x,y,s=0):
    xi=np.floor(x).astype(np.int64); yi=np.floor(y).astype(np.int64); fx=x-xi; fy=y-yi
    def G(i,j,dx,dy): a=_g[_p[(_p[(xi+i+s*131)&4095]+yi+j)&4095]]; return np.cos(a)*dx+np.sin(a)*dy
    u=fx**3*(fx*(fx*6-15)+10); v=fy**3*(fy*(fy*6-15)+10)
    a=G(0,0,fx,fy); b=G(1,0,fx-1,fy); c=G(0,1,fx,fy-1); d=G(1,1,fx-1,fy-1)
    return 1.5*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v)
def fbm(x,y,o=5,s=0,g=.5):
    r=0; a=1; f=1; 
    for i in range(o): r=r+a*pn(x*f,y*f,s+i); a*=g; f*=2.03
    return r
def ridged(x,y,o=8,s=0,g=.52):
    r=0; a=1; f=1; w=1
    for i in range(o):
        n=1-np.abs(pn(x*f,y*f,s+i)); n=n*n*w; w=np.clip(n*1.9,0,1); r=r+a*n; a*=g; f*=2.05
    return r
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
bump=lambda x,c,w:np.exp(-((x-c)/w)**2)
# walkway: steps -> lookout. three.js (x,z) = (x,-y)
PATH=np.array([[.1,-6.2],[.05,-7.6],[-.45,-9.2],[-1.05,-10.6],[-1.45,-11.9]]); LOOK=(-1.45,-12.1); LR=2.5
def path_d(x,y):
    d=np.full(np.shape(x),1e9)
    for a,b in zip(PATH[:-1],PATH[1:]):
        v=b-a; t=np.clip(((x-a[0])*v[0]+(y-a[1])*v[1])/(v@v),0,1); d=np.minimum(d,np.hypot(x-a[0]-v[0]*t,y-a[1]-v[1]*t))
    return d
def H(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float); dx=x-C[0]; dy=y-C[1]; r=np.hypot(dx,dy)+1e-6; ph=np.degrees(np.arctan2(-dx,-dy))  # 0 = garden, 90 = window side, negative = to the right
    # terrace round the house, then a slope to the lake
    wn=9*pn(x/19,y/19,81)+5*pn(x/8,y/8,82); lake=ss(-48,-27,ph+wn)*(1-ss(127,149,ph+wn)); shore=36+6*pn(ph/26,r*0+3.1)+3*pn(ph/8,r*0+9.7)
    bx=np.hypot(np.maximum(0,np.maximum(-6.8-x,x-9.)),np.maximum(0,np.maximum(-8.6-y,y-6.))); sd=np.minimum(np.hypot(x-LOOK[0],y-LOOK[1])-4.3,bx); t=np.clip(sd/shore,0,1); sl=1-(1-t)**1.8
    near=-.50+.10*pn(x*.45,y*.45)+.04*pn(x*1.7,y*1.7,3)+.30*ss(2.6,7,np.abs(x-.1))*ss(6,1,np.abs(y+9))*(.6+.6*pn(x*.21,y*.21,5))*(x>.1)
    slope=near+(LAKE-1.4+.5)*sl+(1-sl)*np.minimum(sl*4,1)*.9*fbm(x/9,y/9,4,11)
    land=near+ss(12,140,r)*(26+14*fbm(x/70,y/70,4,21))+1.0*ss(10,40,r)*fbm(x/11,y/11,4,23)
    # far shore: starts beyond the lake, village flat at ph 78..112
    far0=168+26*pn(ph/19,r*0+5.5)+10*pn(ph/6,r*0+2.2)+70*bump(ph,28,20)-14*bump(ph,95,18); k=ss(far0-6,far0+26,r); flat=bump(ph,94,19)
    hill=(LAKE-1.2)+k*3.4+ss(far0+18,far0+260,r)*(38+30*fbm(x/130,y/130,5,31))*(1-.72*flat*(1-ss(far0+120,far0+420,r)))+k*1.2*fbm(x/16,y/16,4,33)
    a=np.where(r<110,slope,hill); wl=a*lake+land*(1-lake)
    # mountains
    m=ss(520,2300,r); wx=x+190*fbm(x/900,y/900,3,41); wy=y+190*fbm(x/900,y/900,3,43); R=ridged(wx/1250,wy/1250,9,51)
    env=.42+1.05*bump(ph,97,17)+.62*bump(ph,52,13)+.80*bump(ph,6,17)+.46*bump(ph,-33,14)+.58*bump(ph,142,14)-.25*bump(ph,30,9)-.16*bump(ph,73,6)
    mt=m*(R-.35)*560*env*(1+.35*ss(1500,3600,r)); mt=np.where(mt>620,620+(mt-620)*.62,mt); h=wl+np.maximum(0,mt)+m*20
    # flat trodden places
    d=path_d(x,y); L=np.hypot(x-LOOK[0],y-LOOK[1]); f=np.maximum(np.exp(-(d/.95)**4),1-ss(LR-.2,LR+1.2,L)); t=np.exp(-(np.minimum(d,np.maximum(0,L-1.7))/.60)**4); h=h*(1-f)+(-.50-.05*t+.018*pn(x*5,y*5,1)*t+.012*pn(x*2.2,y*2.2,2))*f
    h=np.where((y>-6.6)&(np.abs(x-.1)<2.5)&(y<-3.5),np.minimum(h,-.52),h); return h
