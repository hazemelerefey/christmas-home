# run inside land.py (mode near): the ground within a walk seen from above with its light, heights for the app, cabins, jetty and the outside of our house.
import json, struct; from glb import GLB
SPAN=240.; RES=int(W)
# ---- our house stands in the moonlight too
def solidbox(c,s,name): o=box(name,c,s,0); return o
hb=[box('hb',(.1,.37,1.3),(10.6,8.46,4.9),0)]; me=bpy.data.meshes.new('hr'); me.from_pydata([(-5.6,-4.4,3.6),(5.8,-4.4,3.6),(5.8,.37,6.6),(-5.6,.37,6.6),(5.8,5.1,3.6),(-5.6,5.1,3.6)],[],[(0,1,2,3),(3,2,4,5),(0,3,5),(1,4,2)]); hb.append(link(bpy.data.objects.new('hr',me)))
for o in hb+[o for o in NEAR if o.type=='MESH']: o.visible_camera=False
bg=lights_world(); cam=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=SPAN; cam.location=(C[0],C[1],300); cam.data.clip_end=700; cam.rotation_euler=(0,0,0)
sc.render.resolution_x=sc.render.resolution_y=RES; sc.cycles.samples=int(sys.argv[3]); sc.render.filepath=f'{OUT}/near.exr'
# ---- heights
n=161; st=1.5; gx=C[0]+(np.arange(n)-80)*st; gz=-C[1]+(np.arange(n)-80)*st; X,Zz=np.meshgrid(gx,gz); h0=np.maximum(H(X,-Zz),LAKE); a0=np.round(np.clip(h0*100,-32000,32000)).astype('<i2')
na=240; rr=np.concatenate([np.exp(np.linspace(np.log(100),np.log(620),34)),np.exp(np.linspace(np.log(680),np.log(4600),34))]); p_=np.arange(na)*360/na-180; P2,R2=np.meshgrid(p_,rr); x2,y2=at(P2,R2); h1=np.maximum(H(x2,y2),LAKE); a1=np.round(np.clip(h1/.05,-32000,32000)).astype('<i2')
A_='/home/user/xmas/web/public/a/'; open(A_+'land.bin','wb').write(a0.tobytes()+a1.tobytes())
trees=[[round(float(x),2),round(float(z)-.15,2),round(float(-y),2),round(float(hh),2),i%4] for i,((x,y,z),hh) in enumerate(zip(A,NEARH))]
lam=[[round(o.matrix_world.translation.x,2),round(o.matrix_world.translation.z,2),round(-o.matrix_world.translation.y,2)] for o in NEAR if o.type=='LIGHT']
# ---- near models: flat shaded, one colour and one kind per corner
VP=[];VN=[];VC_=[];VK=[]
def tri(p,c,k): # p: (3,3) blender coords
    p=np.asarray(p,float); nn=np.cross(p[1]-p[0],p[2]-p[0]); L_=np.linalg.norm(nn)
    if L_<1e-9: return
    q=np.stack([p[:,0],p[:,2],-p[:,1]],-1); m=nn/L_; VP.append(q); VN.append(np.repeat([[m[0],m[2],-m[1]]],3,0)); VC_.append(np.repeat([c],3,0)); VK.append(np.full(3,k))
def quad(a,b,c_,d,c,k=0): tri([a,b,c_],c,k); tri([a,c_,d],c,k)
def bxq(c,s,col,k=0,skip=()):
    c=np.array(c,float); s=np.array(s,float)/2; v=[c+s*np.array([i,j,l]) for l in(-1,1) for j in(-1,1) for i in(-1,1)]
    for f,(i0,i1,i2,i3) in enumerate(((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5))):
        if f not in skip: quad(v[i0],v[i1],v[i2],v[i3],col,k)
def look(m):
    if m is None: return (.5,.5,.5),0
    if m==SNOW: return (.80,.86,.94),0
    for nd_ in m.node_tree.nodes:
        if nd_.type=='EMISSION': return tuple(nd_.inputs[0].default_value)[:3],(1 if m==WIN else 2)
        if nd_.type=='BSDF_DIFFUSE': return tuple(nd_.inputs[0].default_value)[:3],0
    return (.3,.2,.15),0
bpy.context.view_layer.update(); foot=[]
for o in NEAR:
    if o.type!='MESH': continue
    M=np.array(o.matrix_world); me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; mt=[look(m) for m in me.materials] or [((.5,.5,.5),0)]
    if o.name.startswith('house'): foot.append([round(float(M[0,3]),2),round(float(-M[1,3]),2),5.6])
    for f in me.polygons:
        ix=list(f.vertices); c,k=mt[min(f.material_index,len(mt)-1)]
        for j in range(1,len(ix)-1): tri(v[[ix[0],ix[j],ix[j+1]]],c,k)
CUT=len(VP)
# our house: boarded walls, a snowy gable roof, lit windows, a brick chimney
GR=(.050,.115,.082); WHT=(.74,.72,.66); STO=(.22,.21,.21); SN_=(.80,.86,.94); GLW=(1,.56,.22); x0,x1,yf,yb=-5.2,5.4,-3.86,4.6; ym=(yf+yb)/2; ze=3.62; zr=6.75; k_=(zr-ze)/(ym-yf)
for x,s in((x0,-1),(x1,1)):
    a_=[(x,yf,-.1),(x,yb,-.1),(x,yb,ze),(x,yf,ze)]; a_=a_ if s>0 else a_[::-1]; quad(*a_,GR,3); t_=[(x,yf,ze),(x,yb,ze),(x,ym,zr)]; tri(t_ if s>0 else t_[::-1],GR,3); bxq((x,ym,-.72),(.10,yb-yf+.1,1.3),STO)
quad((x1,yb,-.1),(x0,yb,-.1),(x0,yb,ze),(x1,yb,ze),GR,3); bxq((.1,yb,-.72),(x1-x0+.1,.10,1.3),STO)
for x in(x0,x1):
    for y in(yf,yb): bxq((x,y,1.75),(.16,.16,3.8),WHT)
ov=.55; th=.30
for sg,y in((-1,yf),(1,yb)):
    ye=y+sg*ov; z_e=ze-ov*k_+.10; e0=[(x0-.5,ye,z_e),(x1+.5,ye,z_e),(x1+.5,ym,zr+.10),(x0-.5,ym,zr+.10)]; up=lambda q,d:(q[0],q[1],q[2]+d); lo=e0; hi=[up(q,.10) for q in e0]; to=[up(q,.10+th) for q in e0]
    f=(lambda a,b,c,d,col:quad(a,b,c,d,col)) if sg<0 else (lambda a,b,c,d,col:quad(d,c,b,a,col)); f(*lo[::-1],WHT); f(*to,SN_)
    for A1,B1_,col in((lo,hi,WHT),(hi,to,SN_)):
        f(A1[0],A1[1],B1_[1],B1_[0],col); 
        for i,j in((1,2),(3,0)): f(A1[i],A1[j],B1_[j],B1_[i],col)
def win(side,u,z,w,h): # lit window with frame, bars and a snowy sill
    ax={'w':(x0,-1),'e':(x1,1)}.get(side); 
    def B_(du,dz,w_,h_,d,col,k=0,off=0.):
        if ax: bxq((ax[0]+ax[1]*(off+d/2),u+du,z+dz),(d,w_,h_),col,k)
        else: bxq((u+du,yb+off+d/2,z+dz),(w_,d,h_),col,k)
    B_(0,0,w+.30,h+.30,.05,WHT); B_(0,0,w,h,.02,GLW,1,.05); nb=max(1,int(round(w/.62)))
    for i in range(1,nb): B_(-w/2+i*w/nb,0,.045,h,.035,WHT,0,.05)
    for i in(1,2): B_(0,-h/2+i*h/3,w,.045,.035,WHT,0,.05)
    B_(0,-h/2-.14,w+.40,.10,.16,WHT); B_(0,-h/2-.05,w+.34,.09,.15,SN_)
win('w',-.6,1.63,2.0,1.66); win('w',2.6,1.55,1.1,1.4); win('e',-1.6,1.55,1.1,1.4); win('e',2.2,1.55,1.1,1.4); win('b',-2.9,1.55,1.3,1.4); win('b',3.4,1.55,1.3,1.4)
for s,x in(('w',x0),('e',x1)): win(s,ym,4.75,.8,.9)
bxq((1.05,yb-.9,6.2),(1.15,.80,4.2),(.20,.075,.050),4); bxq((1.05,yb-.9,8.32),(1.36,1.0,.16),STO); bxq((1.05,yb-.9,8.46),(1.30,.94,.14),SN_)
bxq((-2.2,yb+.62,.0),(2.0,1.0,.10),(.16,.10,.06)); 
for i in range(26): # stacked firewood under the back windows
    import random as _q; _q.seed(i); bxq((-3.9+.30*(i%9)+_q.uniform(-.03,.03),yb+.42,-.38+.26*(i//9)),(.22,.75,.22),(.15*_q.uniform(.7,1.3),.085,.045))
g=GLB()
for nm,sl in(('near',slice(0,CUT)),('xhouse',slice(CUT,None))):
    P_=np.concatenate(VP[sl]); N_=np.concatenate(VN[sl]); C3=np.concatenate(VC_[sl]); K_=np.concatenate(VK[sl]); e=np.zeros((len(P_),4)); e[:,0]=K_*50/255; e[:,3]=1; g.node(nm,[g.prim(P_,N_,np.arange(len(P_)),None,None,C3,{'_PBR':e},'near')]); print(nm,len(P_)//3)
g.save(OUT+'/near.glb'); print('trees',len(trees),'lamps',lam,'cabins',foot)
jd=dict(n=n,step=st,x0=float(gx[0]),z0=float(gz[0]),span=SPAN,c=[C[0],1.0,-C[1]],na=na,r=[round(float(q),2) for q in rr],lake=LAKE,trees=trees,lamps=lam,cabins=foot,jetty=[round(float(jx),2),round(float(-jy),2),round(float(d[0]),4),round(float(-d[1]),4),17.4,round(float(JZ+.04),2)]); json.dump(jd,open(A_+'land.json','w'))
if len(sys.argv)>4: print('models only'); sys.exit()
t=time.time(); bpy.ops.render.render(write_still=True); print('NEARDONE',time.time()-t,flush=True)
