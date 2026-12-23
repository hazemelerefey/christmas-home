# the porch and snowy garden outside the front door. Blender coords: outside is y < -3.6
import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
import pickle, xatlas, json
from glb import arrays,cat,GLB,yup
random.seed(2); np.random.seed(2); sc=reset()
Y=-3.80; A=[];SN=[];D=[];EM=[]; DOORX=(-.4,.6)
SID=srgb('#5f7466'); TR=srgb('#e9e1cf'); 
def add(L,*o):
    L.extend(o); return o[0]
# siding boards with gaps for door and windows
W=[(-3.0,-1.55,1.0,2.35),(1.75,3.2,1.0,2.35)]; HOL=[(DOORX[0]-.0,DOORX[1]+.0,0,2.14)]+W
def boards():
    z=0.0
    while z<3.5:
        h=.155; xs=[(-5.2,5.4)]
        for (a,b,c,d) in HOL:
            if z+h*.5>c and z+h*.5<d: xs=[s for (p,q) in xs for s in ((p,min(q,a)),(max(p,b),q)) if s[1]-s[0]>.01] if True else xs
        for (p,q) in xs:
            o=mesh('sb',[(p,Y-.022,z),(q,Y-.022,z),(q,Y-.002,z+h),(p,Y-.002,z+h),(p,Y,z),(q,Y,z)],[(0,1,2,3),(4,5,1,0)],smooth=False); paint(o,tuple(c*random.uniform(.90,1.06) for c in SID),.7); add(A,o)
        z+=h
boards()
for (a,b,c,d) in W: # windows
    for q,s in ((((a+b)/2,Y-.03,d+.05),(b-a+.24,.07,.12)),(((a+b)/2,Y-.04,c-.03),(b-a+.24,.11,.06)),((a-.05,Y-.03,(c+d)/2),(.10,.06,d-c+.02)),((b+.05,Y-.03,(c+d)/2),(.10,.06,d-c+.02))): add(A,box('wt',q,s,.006,2,TR,.5))
    for i in (1,2): add(A,box('m',(a+(b-a)*i/3,Y+.02,(c+d)/2),(.028,.03,d-c),.003,1,TR,.5)); add(A,box('m',((a+b)/2,Y+.02,c+(d-c)*i/3),(b-a,.03,.028),.003,1,TR,.5))
    add(SN,box('sn',((a+b)/2,Y-.05,c+.018),(b-a+.20,.085,.045),.02,3)); add(SN,box('sn',((a+b)/2,Y-.03,d+.125),(b-a+.22,.065,.04),.018,3))
    g=mesh('gl',[(a,Y+.045,c),(b,Y+.045,c),(b,Y+.045,d),(a,Y+.045,d)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],smooth=False); EM.append(g)
# door casing
for q,s in (((DOORX[0]-.07,Y-.03,1.09),(.14,.08,2.18)),((DOORX[1]+.07,Y-.03,1.09),(.14,.08,2.18)),((.1,Y-.04,2.25),(1.42,.11,.20)),((.1,Y-.06,2.37),(1.54,.15,.05))): add(A,box('dc',q,s,.008,2,TR,.5))
add(SN,box('sn',(.1,Y-.065,2.415),(1.50,.13,.045),.02,3))
add(A,box('th',(.1,-3.70,-.012),(1.02,.26,.05),.006,2,srgb('#6b4a2e'),.6))
# porch deck, posts, roof edge
for i in range(17): 
    y0=Y-.02-i*.105; add(A,box('dk',(.1,y0-.05,-.05),(4.2,.099,.04),.004,1,tuple(c*random.uniform(.85,1.1) for c in srgb('#7b6a58')),.75))
for x in (-1.98,2.18):
    add(A,box('po',(x,-5.5,1.35),(.13,.13,2.75),.01,2,TR,.55)); add(A,box('pb',(x,-5.5,.07),(.19,.19,.22),.01,2,TR,.55)); add(A,box('pc',(x,-5.5,2.62),(.19,.19,.10),.01,2,TR,.55))
    add(A,box('rl',(x,-4.7,.92),(.06,1.55,.05),.008,2,TR,.55)); add(A,box('rl',(x,-4.7,.20),(.05,1.55,.04),.006,2,TR,.55)); add(SN,box('sn',(x,-4.7,.962),(.075,1.5,.045),.02,3))
    for k in range(11): add(A,box('ba',(x,-4.05-k*.13,.56),(.03,.03,.70),.003,1,TR,.55))
add(A,box('fa',(.1,-5.55,2.80),(4.7,.10,.24),.01,2,TR,.55)); add(A,box('cl',(.1,-4.65,2.90),(4.7,1.75,.03),.0,1,srgb('#cfc5b0'),.8))
add(SN,box('sn',(.1,-5.0,3.02),(4.85,1.35,.20),.09,5)); 
for k in range(3): add(A,box('st',(.1,-5.72-k*.26,-.10-k*.15),(1.7,.30,.05),.006,2,srgb('#7b6a58'),.75)); add(A,box('st',(.1,-5.60-k*.26,-.18-k*.15),(1.66,.03,.14),.0,1,TR,.7))
# snow ground follows the shared terrain; fine near the walk, coarse far out
from terrain import H,C as TC,LOOK,PATH,LR,LAKE
def axis(lo,hi,c,n,k): t=np.linspace(-1,1,n); q=np.sign(t)*np.abs(t)**k; return np.where(q<0,c+(c-lo)*q,c+(hi-c)*q)
gx=axis(-21,16,-.9,104,1.55); gy=axis(-29,8,-9.5,104,1.5); XX,YY=np.meshgrid(gx,gy); ZZ=H(XX,YY)
idx=np.arange(104*104).reshape(104,104); fs=[]
for j in range(103):
    for i in range(103):
        x=(gx[i]+gx[i+1])/2; y=(gy[j]+gy[j+1])/2
        if (-3.0<x<3.3 and y>-3.55) or math.hypot(x-TC[0],y-TC[1])>19.5 or ZZ[j,i]<LAKE+.2: continue
        fs.append((int(idx[j,i]),int(idx[j,i+1]),int(idx[j+1,i+1]),int(idx[j+1,i])))
bm=bmesh.new(); vv=[bm.verts.new(v) for v in np.stack([XX,YY,ZZ],-1).reshape(-1,3)]; [bm.faces.new([vv[i] for i in f]) for f in fs]; bmesh.ops.delete(bm,geom=[v for v in vv if not v.link_faces],context='VERTS'); me=bpy.data.meshes.new('gnd'); bm.to_mesh(me); bm.free(); g=link(bpy.data.objects.new('gnd',me)); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update()
if sum(p.normal.z for p in me.polygons)<0: me.flip_normals()
SN.append(g); hz=lambda x,y: float(H(np.array([x]),np.array([y]))[0]); STN=[srgb(c) for c in('#7d7a74','#6b6864','#8b857a','#5f5d5b')]
# low stone wall round the lookout, capped with snow
from terrain import C as _c
wall=[]
for k in range(25):
    ph=math.radians(-62+k*8.4); wall.append((LOOK[0]-math.sin(ph)*2.95,LOOK[1]-math.cos(ph)*2.95,ph))
for k,(x,y,ph) in enumerate(wall[:-1]):
    zb=-.62
    for row in range(3):
        a=ph+math.radians(4.2+(2.1 if row%2 else 0)); xx=LOOK[0]-math.sin(a)*2.95; yy=LOOK[1]-math.cos(a)*2.95; h=random.uniform(.17,.21); o=box('wl',(0,0,0),(random.uniform(.38,.45),random.uniform(.25,.31),h),.035,1,tuple(c*q_ for q_ in [0]) if False else tuple(c*random.uniform(.92,1.08)*w_ for w_ in [random.uniform(.7,1.2)] for c in random.choice(STN)),.9); o.data.transform(Matrix.Rotation(-a+random.uniform(-.05,.05),4,'Z')); o.data.transform(Matrix.Translation((xx,yy,zb+.10+row*.185))); add(A,o)
core=[]; cf=[]
for i,(x,y,ph) in enumerate(wall):
    for (u,v) in((-.09,-.62),(-.09,-.06),(.09,-.06),(.09,-.62)): core.append((x-math.sin(ph)*u,y-math.cos(ph)*u,v))
for i in range(len(wall)-1):
    for j in range(3): k=i*4+j; cf.append((k,k+4,k+5,k+1))
o=mesh('wk',core,cf); recalc(o); paint(o,'#2b2a2c',.95); add(A,o)
P_=[]; N_=len(wall)
cap=[(-.19,-.03),(-.20,.03),(-.12,.085),(0,.10),(.12,.085),(.20,.03),(.19,-.03)]; vs=[];f2=[]
for i,(x,y,ph) in enumerate(wall):
    e=min(1,min(i,N_-1-i)/1.5+.25); w=1+.12*math.sin(i*2.3); 
    for (u,v) in cap: vs.append((x-math.sin(ph)*u*w,y-math.cos(ph)*u*w,-.03+v*e*(1+.25*math.sin(i*1.7+1))))
for i in range(N_-1):
    for j in range(6): k=i*7+j; f2.append((k,k+7,k+8,k+1))
o=mesh('wc',vs,f2); recalc(o); SN.append(o)
# lamp posts
POSTS=[(1.20,-7.65),(-1.72,-9.15),(.62,-10.75),(-4.05,-11.35),(-2.25,-14.55)]; K='#1b1a18'; TOP=[]
for (x,y) in POSTS:
    z=hz(x,y)-.05; add(A,lathe('po',[(.12,0),(.12,.10),(.075,.16),(.055,.30),(.034,.42),(.030,1.95),(.055,2.0),(.055,2.05),(.02,2.07)],10,(x,y,z),K,.45,.9)); zt=z+2.27; TOP.append((x,y,zt))
    add(A,lathe('hd',[(.125,.17),(.075,.235),(.02,.275),(.012,.32),(0,.33)],6,(x,y,zt),K,.45,.9)); add(A,lathe('hb',[(0,-.20),(.05,-.20),(.078,-.17),(.078,-.155),(0,-.155)],6,(x,y,zt),K,.45,.9)); add(SN,lathe('hs',[(.128,.175),(.10,.235),(.045,.285),(0,.30)],8,(x,y,zt+.012)))
    for k in range(6): a=k*math.pi/3; add(A,tube('hw',[(x+.074*math.cos(a),y+.074*math.sin(a),zt-.16),(x+.118*math.cos(a),y+.118*math.sin(a),zt+.18)],.006,4,K,.45,.9))
    add(SN,lathe('ft',[(.30,-.03),(.22,.05),(.10,.10),(.05,.11)],10,(x,y,z)))
# strings of bulbs between posts
BULB=[]
def string(a,b,sag,n):
    a=Vector(a)+Vector((0,0,.26)); b=Vector(b)+Vector((0,0,.26)); pts=[]
    for i in range(n+1): t=i/n; q=a.lerp(b,t); q.z-=sag*4*t*(1-t); pts.append(q)
    add(A,tube('sw',pts,.0035,3,'#15130f',.6)); BULB.extend([(q.x,q.y,q.z-.045) for q in pts[1:-1]])
string(TOP[0],TOP[1],.34,9); string(TOP[1],TOP[2],.30,8); string(TOP[2],TOP[4],.42,11); string(TOP[2],TOP[3],.44,12)
# bench at the lookout: yaw looks to 50 degrees on the lake side
BP=math.radians(50); bd=(-math.sin(BP),-math.cos(BP)); BX,BY=LOOK[0]-bd[0]*1.42,LOOK[1]-bd[1]*1.42; WD=srgb('#7a5334'); BL=[]
for i in range(4): BL.append(box('bs',(0,-.17+i*.112,.43),(1.46,.10,.035),.008,1,tuple(c*random.uniform(.8,1.15) for c in WD),.65))
for i in range(3): BL.append(box('bk',(0,.235+i*.022,.60+i*.13),(1.46,.028,.10),.008,1,tuple(c*random.uniform(.8,1.15) for c in WD),.65))
for sx in(-.62,.62): BL+=[box('bl',(sx,-.15,.21),(.06,.06,.43),.006,1,K,.5,.8),box('bl',(sx,.22,.48),(.06,.05,.96),.006,1,K,.5,.8),box('ba',(sx,.02,.64),(.07,.46,.035),.008,1,WD,.65),box('bl',(sx,-.17,.53),(.04,.04,.20),.004,1,K,.5,.8)]
sn_=[box('sn',(-.02,.285,.955),(1.40,.075,.05),.022,2),box('sn',(-.60,.04,.67),(.09,.34,.035),.015,2)]
Mx=Matrix.Translation((BX,BY,-.53))@Matrix.Rotation(-BP,4,'Z') # local -y is where you look
for o in BL: o.data.transform(Mx); add(A,o)
for o in sn_: o.data.transform(Mx); add(SN,o)
# snowman
sx,sy=2.05,-9.75; sz=hz(sx,sy)-.05; f=Vector((-.55,-9.4,0))-Vector((sx,sy,0)); f.z=0; f.normalize(); sd=Vector((-f.y,f.x,0))
for (h,r_) in((.32,.40),(.86,.29),(1.27,.20)): o=sphere('sm',(sx,sy,sz+h),r_,22,14,scale=(1,1,.93)); SN.append(o)
c=Vector((sx,sy,sz+1.27)); add(A,tube('cr',[c+f*.17,c+f*.25+Vector((0,0,.005)),c+f*.37-Vector((0,0,.012))],lambda t:.030*(1-t)+.004,8,'#d9702a',.6))
for sg in(-1,1): add(A,sphere('ey',tuple(c+f*.172+sd*sg*.068+Vector((0,0,.055))),.018,8,6,'#0c0b0b',.4)); add(A,tube('ar',bez(Vector((sx,sy,sz+.95))+sd*sg*.24,Vector((sx,sy,sz+1.0))+sd*sg*.42,Vector((sx,sy,sz+1.12))+sd*sg*.55,Vector((sx,sy,sz+1.26))+sd*sg*.66+f*.08,6),.013,5,'#3a2a1e',.9)); q=Vector((sx,sy,sz+1.17))+sd*sg*.585; add(A,tube('ar',[q,q+sd*sg*.02+f*.10+Vector((0,0,.12))],.008,4,'#3a2a1e',.9))
for k in range(5): a=(k-2)*.36; add(A,sphere('mo',tuple(c+f*(.182*math.cos(a)*1.0)+sd*(.105*math.sin(a))+Vector((0,0,-.075+.03*abs(k-2)**1.4))),.011,6,5,'#0c0b0b',.4))
for k in range(3): add(A,sphere('bt',(sx+f.x*(.277-.02*(k==0)),sy+f.y*(.277-.02*(k==0)),sz+.76+k*.12),.018,8,6,'#0c0b0b',.4))
add(A,lathe('sc',[(.165,-.045),(.205,-.03),(.215,0),(.205,.03),(.165,.045)],20,(sx,sy,sz+1.085),'#a02222',.9)); q=Vector((sx,sy,sz+1.08))+f*.20+sd*.07; o=box('st',(0,0,-.16),(.10,.028,.36),.012,2,'#a02222',.9); o.data.transform(Matrix.Translation(q)@Matrix.Rotation(math.atan2(f.y,f.x)+math.pi/2,4,'Z')@Matrix.Rotation(.12,4,'X')); add(A,o)
add(A,lathe('ht',[(.21,0),(.215,.018),(.135,.022),(.130,.21),(.120,.225),(0,.226)],20,(sx,sy,sz+1.435),'#17161a',.7)); add(A,lathe('hb',[(.138,.022),(.139,.065),(.134,.066)],20,(sx,sy,sz+1.435),'#a02222',.8)); add(SN,lathe('hs',[(.122,.222),(.10,.252),(0,.262)],14,(sx,sy,sz+1.435)))
# a wooden sled by the steps
SL=[]; RD='#8f2a22'
for sg in(-1,1): SL.append(tube('sr',bez((sg*.19,.46,.03),(sg*.19,.1,.03),(sg*.19,-.30,.03),(sg*.19,-.56,.05),8)+bez((sg*.19,-.60,.06),(sg*.19,-.72,.10),(sg*.19,-.74,.24),(sg*.19,-.60,.27),7),.013,6,'#2a2622',.4,.8)); SL+=[box('sp',(sg*.19,y_,.12),(.03,.05,.18),.004,1,'#7a5334',.7) for y_ in(-.40,0,.36)]
for i in range(5): SL.append(box('sb',(-.21+i*.105,-.02,.225),(.088,.98,.022),.006,1,tuple(c*random.uniform(.85,1.15) for c in srgb(RD)),.55))
SL.append(tube('sr',bez((-.19,-.60,.27),(-.15,-.95,.20),(.15,-1.0,.05),(.05,-1.2,.03),10),.008,5,'#c8b48a',.9))
qx,qy=-2.35,-7.25; Mx=Matrix.Translation((qx,qy,hz(qx,qy)-.02))@Matrix.Rotation(-.55,4,'Z')
for o in SL: o.data.transform(Mx); add(A,o)
o=box('sn',(0,.05,.255),(.44,.62,.05),.025,2); o.data.transform(Mx); add(SN,o)
CARDS=[(6.4,13.4,6.4,0),(8.6,10.6,8.2,1),(10.8,14.8,9,2),(5.4,18.2,7.2,3),(12.2,8.2,8.6,0),(8.0,6.3,6.2,2),(-8.2,5.2,6.0,1),(-11.8,4.1,7.6,2),(-11.6,-3.9,8.2,0),(-14.2,-7.2,9,3),(-13.6,3.3,6.6,0),(14.2,11.6,9.4,1),(9.0,17.6,8.4,1)]
CARDS=[(x,round(hz(x,-z)-.12,3),z,h,k) for (x,z,h,k) in CARDS]
json.dump(dict(posts=[[round(x,3),round(z,3),round(-y,3)] for (x,y,z) in TOP],bulbs=[[round(x,3),round(z,3),round(-y,3)] for (x,y,z) in BULB],cards=CARDS,bench=[round(BX,3),round(-BY,3)],snowman=[sx,-sy],look=[LOOK[0],-LOOK[1]],path=[[float(a),float(-b)] for a,b in PATH]),open('/home/user/xmas/web/public/a/garden.json','w'))
# lanterns by the door
LA=[(-.78,Y-.17,1.72),(.98,Y-.17,1.72)]
for (x,y,z) in LA:
    K='#17140f'; add(D,box('l',(x,Y-.03,z+.10),(.09,.03,.24),.006,2,K,.4,.9)); D.append(tube('l',bez((x,Y-.04,z+.10),(x,Y-.10,z+.26),(x,y,z+.30),(x,y,z+.20),8),.009,7,K,.4,.9))
    D.append(lathe('l',[(.085,.15),(.05,.20),(.012,.225),(0,.225)],6,(x,y,z),K,.4,.9)); D.append(lathe('l',[(0,-.14),(.055,-.14),(.062,-.12),(0,-.12)],6,(x,y,z),K,.4,.9))
    for k in range(6): a=k*math.pi/3; D.append(tube('l',[(x+.058*math.cos(a),y+.058*math.sin(a),z-.12),(x+.080*math.cos(a),y+.080*math.sin(a),z+.15)],.0045,5,K,.4,.9))
    D.append(lathe('l',[(0,0),(.020,0),(.020,.09),(0,.09)],12,(x,y,z-.12),'#f3e6c8',.5))
# planters for two small firs (trees are added by the app), door mat, sled, wood stack
for x in (-1.30,1.50): add(A,lathe('pl',[(0,-.03),(.17,-.03),(.21,.28),(.235,.29),(.235,.33),(.20,.33),(.19,.27),(0,.27)],20,(x,-4.22,0),srgb('#7a2a26'),.6))
add(A,box('mat',(.1,-4.18,-.022),(.80,.48,.02),.004,1,srgb('#5a4632'),.95))
# ---- door leaf (separate, pivot on its left edge as seen from inside: x=.6 side)
DL=[]; dw,dh=.985,2.115; GR='#1f3d33'
def leaf_side(s,yf):
    for (cx,cz,w,h) in ((-dw*.27,.42,.33,.52),(dw*.27,.42,.33,.52),(-dw*.27,1.08,.33,.58),(dw*.27,1.08,.33,.58)):
        DL.append(box('p',(cx,yf+s*.004,cz),(w,.014,h),.010,3,GR,.42)); 
        for (qx,qz,sx,sz) in ((cx,cz+h/2+.012,w+.05,.02),(cx,cz-h/2-.012,w+.05,.02),(cx-w/2-.012,cz,.02,h),(cx+w/2+.012,cz,.02,h)): DL.append(box('m',(qx,yf+s*.006,qz),(sx,.016,sz),.005,2,GR,.42))
DL.append(box('d',(0,0,.72),(dw,.045,1.44),.004,2,GR,.42)); DL.append(box('d',(-dw/2+.09,0,1.76),(.18,.045,.70),.004,2,GR,.42)); DL.append(box('d',(dw/2-.09,0,1.76),(.18,.045,.70),.004,2,GR,.42)); DL.append(box('d',(0,0,2.05),(dw,.045,.13),.004,2,GR,.42)); DL.append(box('d',(0,0,1.715),(dw-.3,.020,.022),0,1,GR,.42)); DL.append(box('d',(0,0,1.71),(.022,.020,.62),0,1,GR,.42))
leaf_side(1,.0225); leaf_side(-1,-.0225)
for s in (1,-1):
    DL.append(sphere('k',(-dw*.43,s*.075,1.02),.030,16,11,'#c79a45',.22,1)); DL.append(tube('k',[(-dw*.43,s*.02,1.02),(-dw*.43,s*.07,1.02)],.012,10,'#c79a45',.25,1)); DL.append(box('k',(-dw*.43,s*.025,1.02),(.05,.006,.17),.002,2,'#c79a45',.25,1))
for z in (.25,1.05,1.85): DL.append(tube('h',[(dw/2,.026,z-.05),(dw/2,.026,z+.05)],.008,8,'#c79a45',.3,1))
DG=mesh('dg',[(-.31,0,1.42),(.31,0,1.42),(.31,0,1.98),(-.31,0,1.98)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],smooth=False)
RES=1024
# ---- lightmap for A + SN
P={'xvc':cat([arrays(ensure_uv(o)) for o in A]),'xsnow':cat([arrays(uvbox(o,1.6)) for o in SN])}
at=xatlas.Atlas(); K=[]
for k,a in P.items():
    c=a['P'][a['T']].mean(1); near=(c[:,1]>-6.6)&(c[:,1]<-3.4)&(np.abs(c[:,0])<5.6)|(k=='xvc')
    for sel_,s in ((near,1.0),(~near,.36)):
        ti=np.where(sel_)[0]; 
        if not len(ti): continue
        T=a['T'][ti]; u,inv=np.unique(T,return_inverse=True); at.add_mesh((a['P'][u]*s).astype(np.float32),inv.reshape(-1,3).astype(np.uint32),a['N'][u].astype(np.float32)); K.append((k,ti))
po=xatlas.PackOptions(); po.resolution=RES; po.padding=3; co=xatlas.ChartOptions(); co.max_cost=3.0; at.generate(co,po,False); print('atlas',at.width,at.height,at.atlas_count,at.utilization)
R={k:[] for k in P}
for i,(k,ti) in enumerate(K):
    a=P[k]; u=np.unique(a['T'][ti]); vm,idx,uv=at[i]; s=u[vm]; R[k].append(dict(P=a['P'][s],N=a['N'][s],UV=a['UV'][s],C=a['C'][s],M=a['M'][s],L=uv,T=idx.astype(np.int64)))
R={k:cat(v) for k,v in R.items()}
DD=cat([arrays(ensure_uv(o)) for o in D]); DR=cat([arrays(ensure_uv(o)) for o in DL]); EG=cat([arrays(o) for o in EM]); DGA=arrays(DG)
pickle.dump(dict(R=R,D=DD,LA=LA),open(OUT+'/ext.pkl','wb'))
g=GLB(); cl=lambda M:np.c_[M[:,0],M[:,1],np.clip(M[:,2],0,1),(M[:,2]<0)*1.0]
a=R['xvc']; g.node('xvc',[g.prim(yup(a['P']),yup(a['N']),a['T'],None,a['L'],a['C'],{'_PBR':cl(a['M'])},'xvc')]); a=R['xsnow']; g.node('xsnow',[g.prim(yup(a['P']),yup(a['N']),a['T'],a['UV'],a['L'],None,None,'xsnow')])
g.node('xdyn',[g.prim(yup(DD['P']),yup(DD['N']),DD['T'],None,None,DD['C'],{'_PBR':cl(DD['M'])},'dyn')]); g.node('xglass',[g.prim(yup(EG['P']),yup(EG['N']),EG['T'],EG['UV'],None,None,None,'glass')])
g.node('door',[g.prim(yup(DR['P']),yup(DR['N']),DR['T'],None,None,DR['C'],{'_PBR':cl(DR['M'])},'dyn')]); g.node('doorglass',[g.prim(yup(DGA['P']),yup(DGA['N']),DGA['T'],DGA['UV'],None,None,None,'glass')])
g.save(OUT+'/ext.glb'); print({k:len(v['T']) for k,v in R.items()},'dyn',len(DD['T']),'door',len(DR['T']))
# ---- bake
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def mk(name,a,alb=None):
    me=bpy.data.meshes.new(name); me.vertices.add(len(a['P'])); me.vertices.foreach_set('co',a['P'].astype(np.float32).ravel()); nt=len(a['T']); me.loops.add(nt*3); me.polygons.add(nt); me.loops.foreach_set('vertex_index',a['T'].astype(np.int32).ravel()); me.polygons.foreach_set('loop_start',np.arange(nt,dtype=np.int32)*3); me.update(calc_edges=True); me.validate()
    if 'L' in a: ul=me.uv_layers.new(name='LM'); ul.data.foreach_set('uv',a['L'][a['T'].ravel()].astype(np.float32).ravel())
    ca=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',a['C'].astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth',[True]*nt); me.normals_split_custom_set_from_vertices([tuple(q) for q in a['N']]); o=link(bpy.data.objects.new(name,me))
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; n.nodes.clear(); out=n.nodes.new('ShaderNodeOutputMaterial'); b=n.nodes.new('ShaderNodeBsdfDiffuse'); n.links.new(b.outputs[0],out.inputs[0])
    if alb: b.inputs[0].default_value=(*alb,1)
    else: c=n.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; n.links.new(c.outputs[0],b.inputs[0])
    me.materials.append(m); return o
obs=[mk('xvc',R['xvc']),mk('xsnow',R['xsnow'],(.80,.84,.90))]; mk('d',DD); mk('dr',dict(DR,P=DR['P']+np.array([.1,-3.7,0])))
def L(t,c,w,col,**k):
    l=bpy.data.lights.new('l',t); l.energy=w; l.color=col
    for a,b in k.items(): setattr(l,a,b)
    o=link(bpy.data.objects.new('l',l)); o.location=c; return o
for (x,y,z) in LA: L('POINT',(x,y,z+.0),11,(1,.58,.25),shadow_soft_size=.03)
for (a,b,c,d) in W: q=L('AREA',((a+b)/2,Y-.01,(c+d)/2),34,(1,.60,.28),shape='RECTANGLE',size=b-a,size_y=d-c); q.rotation_euler=(-math.pi/2,0,0)
q=L('AREA',(.1,Y-.005,1.72),4,(1,.6,.28),shape='RECTANGLE',size=.6,size_y=.55); q.rotation_euler=(-math.pi/2,0,0)
for k in range(22): x=-2.2+k*4.6/21; L('POINT',(x,-5.63,2.66),.55,(1,.66,.34),shadow_soft_size=.01)
for (x,y,z) in TOP: L('POINT',(x,y,z),52,(1,.56,.24),shadow_soft_size=.05)
for (x,y,z) in BULB: L('POINT',(x,y,z),1.3,(1,.60,.28),shadow_soft_size=.02)
import land_light
land_light.apply(sc)
from firs import fir
for i,(x,y,z,h,k) in enumerate(CARDS): o=link(fir('cf',11+k,.35,1.,[1,.82,1.16,.92][k],[bpy.data.materials.new('c1'),bpy.data.materials.new('c2'),bpy.data.materials.new('c3')])); o.scale=(h,)*3; o.location=(x,-z,y)
img=bpy.data.images.new('lm',RES,RES,float_buffer=True,alpha=False)
for o in obs: nt=o.data.materials[0].node_tree; n=nt.nodes.new('ShaderNodeTexImage'); n.image=img; nt.nodes.active=n; n.select=True
sel(*obs); b=sc.render.bake; b.use_pass_direct=True; b.use_pass_indirect=True; b.use_pass_color=False; sc.cycles.samples=48; sc.cycles.max_bounces=4; sc.cycles.sample_clamp_indirect=6
import time; t=time.time(); bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=4,use_clear=True); px=np.empty(RES*RES*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(RES,RES,4)[...,:3]; np.save(OUT+'/lm_ext.npy',px); print('ext baked',time.time()-t,px.mean())
