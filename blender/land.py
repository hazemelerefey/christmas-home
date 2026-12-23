# the far view: lake, village, forest and mountains, rendered once as two wide pictures with a clear sky, plus fir cards.
# usage: land.py pano <width per tile> <samples> [tile] | land.py cards <samples>
import sys; sys.path.insert(0,'/home/user/xmas/blender')
from firs import *; import terrain as TR; from terrain import *
import time; T0=time.time(); mode=sys.argv[1]; sc=reset(); MT=fir_mats(); r=np.random.RandomState(5)
def polar(x,y): dx=x-C[0]; dy=y-C[1]; return np.degrees(np.arctan2(-dx,-dy)),np.hypot(dx,dy)
def at(ph,rr): p=np.radians(ph); return C[0]-np.sin(p)*rr,C[1]-np.cos(p)*rr
def sky(ph,el): # degrees -> linear rgb, the same formula is in the app's sky shader
    e=np.clip(el,0,90)/90; g=lambda a:np.array(a)[None]; ph=np.asarray(ph,float).ravel(); e=e.ravel(); c=g([.010,.024,.078])+(g([.042,.098,.250])-g([.010,.024,.078]))*np.exp(-e*4.2)[:,None]+g([.105,.150,.225])*np.exp(-e*15.)[:,None]; ro=np.exp(-(((ph-97+180)%360-180)/62)**2)
    return c+g([.52,.185,.215])*(ro*np.exp(-e*12.5))[:,None]+g([.42,.20,.06])*(ro*np.exp(-e*34.))[:,None]
def emi(name,col,k):
    m=bpy.data.materials.new(name); n=nodes(m); o=n.nodes.new('ShaderNodeOutputMaterial'); e=n.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=k; n.links.new(e.outputs[0],o.inputs[0]); return m
def vcm(name,rough=.8,glow=False):
    m=bpy.data.materials.new(name); n=nodes(m); o=n.nodes.new('ShaderNodeOutputMaterial'); b=n.nodes.new('ShaderNodeBsdfDiffuse'); c=n.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; n.links.new(c.outputs[0],b.inputs[0])
    if glow: g=n.nodes.new('ShaderNodeVertexColor'); g.layer_name='Glow'; e=n.nodes.new('ShaderNodeEmission'); n.links.new(g.outputs[0],e.inputs[0]); a=n.nodes.new('ShaderNodeAddShader'); n.links.new(b.outputs[0],a.inputs[0]); n.links.new(e.outputs[0],a.inputs[1]); n.links.new(a.outputs[0],o.inputs[0])
    else: n.links.new(b.outputs[0],o.inputs[0])
    return m
VC=vcm('vc'); SNOW=MT[2]; WIN=emi('win',(1,.50,.17),5.5); LAMP=emi('lamp',(1,.62,.28),30)
def lights_world(moon=1.25):
    l=bpy.data.lights.new('moon','SUN'); l.energy=moon; l.color=(.62,.77,1); l.angle=.02; q=link(bpy.data.objects.new('moon',l)); p=math.radians(35); e=math.radians(27); d=Vector((-math.sin(p)*math.cos(e),-math.cos(p)*math.cos(e),math.sin(e))); q.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    # a wide soft fill from behind the house keeps faces that look at us readable
    l=bpy.data.lights.new('fill','SUN'); l.energy=.42; l.color=(.62,.66,1); l.angle=1.2; q=link(bpy.data.objects.new('fill',l)); d=Vector((.45,.75,.62)); q.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    W,Hh=512,256; img=bpy.data.images.new('sky',W,Hh,float_buffer=True); u=(np.arange(W)+.5)/W; v=(np.arange(Hh)+.5)/Hh; a=(u-.5)*2*np.pi; X,Yy=np.meshgrid(a,(v-.5)*180); dx=-np.sin(X)*-1; # equirect: u=.5 looks to -y... mapped below
    ex=np.sin(X); ey=-np.cos(X); ph=np.degrees(np.arctan2(-ex,-ey)); c=sky(ph,np.maximum(0,Yy)).reshape(Hh,W,3); c[Yy<0]*=.5; img.pixels.foreach_set(np.concatenate([c,np.ones((Hh,W,1))],-1).astype(np.float32).ravel()); w=bpy.data.worlds.new('w'); sc.world=w; n=nodes(w) if False else None; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputWorld'); b=nt.nodes.new('ShaderNodeBackground'); t=nt.nodes.new('ShaderNodeTexEnvironment'); t.image=img; nt.links.new(t.outputs[0],b.inputs[0]); nt.links.new(b.outputs[0],o.inputs[0]); b.inputs[1].default_value=1.0
    g=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); nt.links.new(g.outputs['Generated'],mp.inputs[0]); mp.inputs['Rotation'].default_value=(0,0,math.radians(0)); nt.links.new(mp.outputs[0],t.inputs[0]); return b
sc.render.film_transparent=True; sc.cycles.use_denoising=True; sc.cycles.transparent_max_bounces=24; sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.glossy_bounces=2; sc.cycles.sample_clamp_indirect=3; sc.view_settings.view_transform='Raw'
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'
if mode=='cards':
    lights_world(1.1); cam=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); cam.data.type='ORTHO'; cam.data.ortho_scale=1.09; sc.camera=cam; sc.cycles.samples=int(sys.argv[2]); sc.render.resolution_x=512; sc.render.resolution_y=1024
    p=math.radians(48)
    for i,(sd,sl) in enumerate(((11,1.),(12,.82),(13,1.16),(14,.92))):
        o=link(fir('h',sd,1.,1.,sl,MT)); d=Vector((-math.sin(p),-math.cos(p),0)); cam.location=Vector((0,0,.515))-d*6+Vector((0,0,.35)); cam.rotation_euler=(-(Vector((0,0,.505))-cam.location)).to_track_quat('Z','Y').to_euler(); sc.render.filepath=f'{OUT}/card{i}.exr'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
    print('cards',time.time()-T0); sys.exit()
# ---- ground, polar grid
W=int(sys.argv[2]); na=int(3000*min(1,W/2300)); nr=int(1200*min(1,W/2300)); na=int(na*1.42); ph=np.linspace(-180,180,na); rr=np.concatenate([[0.05],np.exp(np.linspace(np.log(1.5),np.log(560),int(nr*.36))),np.exp(np.linspace(np.log(562),np.log(4600),int(nr*.9)))]); P,R=np.meshgrid(ph,rr); X,Y=at(P,R); Z=H(X,Y); V=np.stack([X,Y,Z],-1)
def grid(name,V,C_,G,mat):
    m,n=V.shape[:2]; i=np.arange(m*n).reshape(m,n); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); o=link(build(name,V.reshape(-1,3),q,C_.reshape(-1,3),None,(mat,)))
    ca=o.data.color_attributes.new('Glow','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.c_[G.reshape(-1,3),np.ones(m*n)].astype(np.float32).ravel()); return o
du=np.gradient(V,axis=1); dv=np.gradient(V,axis=0); N=np.cross(du,dv); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9; N*=np.sign(N[...,2:]+1e-9); far=ss(420,900,R)
br=fbm(X/38,Y/38,5,61)+.6*fbm(X/9,Y/9,3,62); st=N[...,2]+.085*br; led=ridged(X/420+Y/420,Z/52+.35*fbm(X/160,Y/160,3,65),4,66); st=st+far*(.30*(led-1.05)); rock=(1-ss(.36,.52,st))*far+(1-ss(.62,.74,st))*(1-far)*ss(60,120,R)*.7; strat=.75+.45*fbm(X/200,Z/14,4,63)
snowc=np.array([.80,.86,.94]); rockc=np.array([.085,.095,.135]); col=snowc*(1-rock[...,None])+rockc*rock[...,None]*np.clip(strat,.35,1.6)[...,None]; col=np.clip(col*(1+.05*br[...,None]),.02,.96)
a=math.radians(112); e=math.radians(9); L=np.array([-math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e)*-1.0,math.sin(e)]); L=np.array([.35,.86,.22]); L/=np.linalg.norm(L); ndl=np.clip((N@L+.08)/1.08,0,1); alt=ss(150,620,Z); rose=np.exp(-(((P-88+180)%360-180)/75)**2)
G=col*(ndl*alt*(.35+.65*rose))[...,None]*np.array([1.05,.40,.36])*1.15*far[...,None]
grid('ground',V,col,G,vcm('ground',glow=True)); print('ground',time.time()-T0,Z.max())
# ---- lake: dark clear ice, drifts of snow, a few pressure cracks
m=bpy.data.materials.new('ice'); n=nodes(m); o=n.nodes.new('ShaderNodeOutputMaterial'); tc=n.nodes.new('ShaderNodeNewGeometry')
def nd(t,**k): q=n.nodes.new(t); [setattr(q,a,b) for a,b in k.items()]; return q
def lk(a,b): n.links.new(a,b)
mp=nd('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.032,.055,1); lk(tc.outputs['Position'],mp.inputs[0]); nz=nd('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1; nz.inputs['Detail'].default_value=7; nz.inputs['Roughness'].default_value=.60; nz.inputs['Distortion'].default_value=.6; lk(mp.outputs[0],nz.inputs[0]); rp=nd('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.47; rp.color_ramp.elements[1].position=.60; lk(nz.outputs[0],rp.inputs[0])
vo=nd('ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value=.055; dn=nd('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value=.12; lk(tc.outputs['Position'],dn.inputs[0]); av=nd('ShaderNodeVectorMath',operation='MULTIPLY_ADD'); av.inputs[1].default_value=(9,9,0); lk(dn.outputs[1],av.inputs[0]); lk(tc.outputs['Position'],av.inputs[2]); lk(av.outputs[0],vo.inputs[0]); cr=nd('ShaderNodeMapRange'); cr.inputs[1].default_value=0; cr.inputs[2].default_value=.012; cr.inputs[3].default_value=.75; cr.inputs[4].default_value=0; lk(vo.outputs[0],cr.inputs[0]); mx=nd('ShaderNodeMath',operation='MAXIMUM'); lk(rp.outputs[0],mx.inputs[0]); lk(cr.outputs[0],mx.inputs[1])
ice=nd('ShaderNodeBsdfPrincipled'); ice.inputs['Base Color'].default_value=(.018,.050,.085,1); ice.inputs['Roughness'].default_value=.115; ice.inputs['IOR'].default_value=1.5; ice.inputs['Specular IOR Level'].default_value=1.0; sn=nd('ShaderNodeBsdfDiffuse'); sn.inputs[0].default_value=(.74,.82,.92,1); ms=nd('ShaderNodeMixShader'); lk(mx.outputs[0],ms.inputs[0]); lk(ice.outputs[0],ms.inputs[1]); lk(sn.outputs[0],ms.inputs[2]); lk(ms.outputs[0],o.inputs[0])
bn=nd('ShaderNodeTexNoise'); bn.inputs['Scale'].default_value=.9; bn.inputs['Detail'].default_value=3; lk(tc.outputs['Position'],bn.inputs[0]); bp=nd('ShaderNodeBump'); bp.inputs['Strength'].default_value=.10; bp.inputs['Distance'].default_value=.05; lk(bn.outputs[0],bp.inputs['Height']); lk(bp.outputs[0],ice.inputs['Normal'])
lk_=link(build('lake',np.array([[-700,-700,LAKE],[700,-700,LAKE],[700,700,LAKE],[-700,700,LAKE]]),np.array([[0,1,2,3]]),None,None,(m,)))
# ---- forest: every tree is an instance on a small triangle
def plant(proto,pts,h,name):
    k=len(pts); 
    if not k: return
    a=r.rand(k)*6.283; s=np.sqrt(4/3**.5)*h; v=np.zeros((k,3,3)); 
    for j in range(3): v[:,j,0]=pts[:,0]+s*.5774*np.cos(a+j*2.0944); v[:,j,1]=pts[:,1]+s*.5774*np.sin(a+j*2.0944); v[:,j,2]=pts[:,2]
    par=link(build(name,v.reshape(-1,3),np.arange(k*3).reshape(-1,3),None)); par.instance_type='FACES'; par.use_instance_faces_scale=True; par.instance_faces_scale=1.0; par.show_instancer_for_render=False; proto.parent=par
HE=[fir('hero%d'%i,20+i,1.,1.,[1,.80,1.12,.90,1.05][i],MT) for i in range(5)]; LO=[fir('lo%d'%i,40+i,.35,1.,[1,.8,1.15,.9][i],MT) for i in range(4)]
for o in HE+LO: link(o)
def scatter(k,r0,r1,dens): # even over the picture's ground area, thinned by density
    q=np.sqrt(r.rand(k)*(r1*r1-r0*r0)+r0*r0); p=r.uniform(-180,180,k); x,y=at(p,q); z=H(x,y); d=dens(p,q,x,y,z); s=r.rand(k)<d; return np.stack([x,y,z],-1)[s],p[s],q[s]
land_=lambda p:np.clip(1-ss(-52,-38,p)+ss(134,152,p),0,1)
def d1(p,q,x,y,z): # open woods beside and behind the house, a few firs on the shore, nothing in the garden or on the way to the lake
    c=fbm(x/28,y/28,3,71); hb=np.hypot(np.maximum(0,np.abs(x-.1)-5.6),np.maximum(0,np.maximum(-5.8-y,y-4.8))); side=land_(p)*(q>19)*(hb>4.5); shore=(1-land_(p))*(z>LAKE+.6)*(q>24)*.10*(np.abs(p-30)>24)*(np.abs(p-92)>20); return side*np.clip(.42+1.2*c,0,1)*np.where(q<60,.55,1)+shore
def d2(p,q,x,y,z): c=fbm(x/60,y/60,3,72); vil=np.exp(-((p-94)/17)**2)*(1-ss(230,330,q)); return (z>LAKE+1.4)*np.clip(.62+1.25*c-1.6*vil,0,1)
def d3(p,q,x,y,z): c=fbm(x/150,y/150,3,73); return (z<190+90*c)*(z>LAKE+1.5)*np.clip(.70+1.2*c,0,1)*(1-ss(130,240,z))
A,p,q=scatter(2100,15,130,d1); h=r.uniform(5.5,11,len(A))*(1+.25*ss(30,90,q))
keep=np.ones(len(A),bool) # no two trunks closer than 2.6 m
for i in range(len(A)): keep[i]=not np.any(np.hypot(*(A[:i][keep[:i]]-A[i])[:,:2].T)<2.6)
A=A[keep]; h=h[keep]; NEARH=h.copy()
if mode=='near':
    for i in range(5): s=np.arange(len(A))%5==i; plant(HE[i],A[s]-[0,0,.15],h[s],'f1%d'%i); HE[i].visible_camera=False
if mode=='near': d2=lambda *a:0*a[0]; d3=d2
B1,p,q=scatter(37000,130,560,d2); h=r.uniform(6,13,len(B1))
B2,p,q2=scatter(85000,560,1900,d3); h=np.concatenate([h,r.uniform(9,17,len(B2))]); B=np.concatenate([B1,B2])
for i in range(4): s=np.arange(len(B))%4==i; plant(LO[i],B[s]-[0,0,.3],h[s],'f2%d'%i)
print('forest',len(A),len(B),time.time()-T0)
# ---- village on the far shore
def solid(name,V,F,mi,mats): me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index',mi); me.update(); return link(bpy.data.objects.new(name,me))
def flat(c): m=bpy.data.materials.new('f'); n=nodes(m); o=n.nodes.new('ShaderNodeOutputMaterial'); b=n.nodes.new('ShaderNodeBsdfDiffuse'); b.inputs[0].default_value=(*c,1); n.links.new(b.outputs[0],o.inputs[0]); return m
WALL=[flat(srgb(c)) for c in('#7a2f26','#8a5a2c','#5c4030','#a08a6a','#34525c','#7d3b2c')]; TRIM=flat((.72,.70,.64)); WOOD=flat(srgb('#4a3426'))
def bx3(V,F,I,c,s,m,R_):
    o=len(V); 
    for k in range(8): p=np.array([(k&1)-.5,(k>>1&1)-.5,(k>>2&1)-.5])*s+c; V.append(p)
    for f in((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)): F.append(tuple(o+i for i in f)); I.append(m)
def house(x,y,z,rot,w,d,h,roof,wall,seed,scale=1):
    q=np.random.RandomState(seed); V=[];F=[];I=[]; bx3(V,F,I,(0,0,h/2-1.7),(w,d,h+3.4),0,0); o=len(V); ov=.55; t=.45 # gable along y, snow on top
    for yy in(-d/2,d/2): V+=[(-w/2,yy,h),(w/2,yy,h),(0,yy,h+roof)]
    F+=[(o,o+1,o+2),(o+3,o+5,o+4)]; I+=[0,0]; k=roof/(w/2)
    for sg in(-1,1): # snow slabs
        o=len(V); xo=sg*(w/2+ov); zo=h-ov*k; 
        for yy in(-d/2-ov,d/2+ov): V+=[(0,yy,h+roof),(xo,yy,zo),(xo,yy,zo+t*.75),(sg*.0,yy,h+roof+t*1.15),(xo*.5,yy,(zo+h+roof)/2+t*1.2)]
        F+=[(o,o+1,o+6,o+5),(o+2,o+4,o+9,o+7),(o+4,o+3,o+8,o+9),(o+1,o+2,o+7,o+6),(o,o+1,o+2,o+4,o+3),(o+5,o+8,o+9,o+7,o+6)]; I+=[1]*6
    bx3(V,F,I,(w*.22,d*.18,h+roof*.9),(.8,.8,roof*1.1),4,0); bx3(V,F,I,(w*.22,d*.18,h+roof*1.5),(1.0,1.0,.3),1,0)
    fl=max(1,int(h/2.7))
    for f in range(fl):
        zc=1.5+f*2.7
        for (n_,L_,ax) in((max(2,int(w/2.3)),w,0),(max(2,int(d/2.5)),d,1)):
            for j in range(n_):
                u=(j+.5)/n_*L_-L_/2
                for sg in(-1,1):
                    lit=q.rand()<.74; c=(u,sg*d/2,zc) if ax==0 else (sg*w/2,u,zc); s=(.95,.10,1.25) if ax==0 else (.10,.95,1.25); s2=(1.25,.07,1.55) if ax==0 else (.07,1.25,1.55); bx3(V,F,I,c,s2,3,0); bx3(V,F,I,c,s,2 if lit else 4,0)
    if roof>2: bx3(V,F,I,(0,-d/2,h+roof*.35),(.8,.1,.9),2,0); bx3(V,F,I,(0,d/2,h+roof*.35),(.8,.1,.9),2,0)
    ob=solid('house',V,F,I,[wall,SNOW,WIN,TRIM,WOOD]); ob.location=(x,y,z); ob.rotation_euler=(0,0,rot); ob.scale=(scale,)*3; return ob
def pl(x,y,z,w,s=.3,c=(1,.58,.25)): l=bpy.data.lights.new('p','POINT'); l.energy=w; l.color=c; l.shadow_soft_size=s; q=link(bpy.data.objects.new('p',l)); q.location=(x,y,z); return q
def lamp(x,y,h=3.2,w=420):
    z=float(H(x,y)); o=tube('lp',[(x,y,z-.3),(x,y,z+h)],.07,6); o.data.materials.append(WOOD); o=sphere('lb',(x,y,z+h+.18),.24,8,6); o.data.materials.append(LAMP); pl(x,y,z+h+.2,w,.25)
def shore(p):
    q=np.linspace(120,300,1400); x,y=at(np.full(1400,p),q); z=H(x,y); i=np.argmax(z>LAKE+.9); return q[i]
rows=[(0,14,9),(17,10,11),(36,8,12)]; k=0
for (off,num,gap) in rows:
    for i in range(num):
        p=94+(i-(num-1)/2)*(3.6 if off<30 else 5.0)+r.uniform(-.7,.7)+(1.8 if off==17 else 0); q=shore(p)+7+off+r.uniform(-2,3); x,y=at(p,q); z=float(H(x,y)); big=r.rand()<.3
        if abs(p-94)<2.6 and off<30: continue
        house(x,y,z,-math.radians(p)+r.uniform(-.5,.5)+(math.pi/2 if r.rand()<.4 else 0),r.uniform(6.2,8),r.uniform(7,10),5.6 if big else r.uniform(3,3.6),r.uniform(3.4,4.8),WALL[k%6],k); k+=1
        if i%2==0: lx,ly=at(p+1.6,q-5.5); lamp(lx,ly)
p=94; q=shore(p)+20; x,y=at(p,q); z=float(H(x,y)); house(x,y,z,-math.radians(p),8.5,15,6.2,6.5,WALL[3],99); tx,ty=at(p,q-9.5); tz=float(H(tx,ty)); house(tx,ty,tz,-math.radians(p),5.2,5.2,14,0.02,WALL[3],98) # church and tower
o=lathe('spire',[(0,14.2),(3.3,14.2),(3.2,14.7),(1.5,18.5),(.35,25),(.10,28)],8,(tx,ty,tz)); o.data.materials.append(SNOW); pl(tx,ty-0,tz+4,900,.5)
gx,gy=at(94,q-16.5); gz=float(H(gx,gy)); HE[0].parent=None if False else HE[0].parent; o=link(bpy.data.objects.new('vt',HE[3].data)); o.location=(gx,gy,gz); o.scale=(11,)*3
for i in range(150): f=(i+.5)/150; a=i*2.4; rad=11*(.205*(1-f)**.8+.02); s=sphere('b',(gx+rad*math.cos(a),gy+rad*math.sin(a),gz+11*(.08+.88*f)),.13,5,4); s.data.materials.append(LAMP)
pl(gx,gy,gz+4,1500,2.); print('village',k,time.time()-T0)
NB=set(bpy.data.objects)
# jetty with a lantern, below the lookout, and two cabins in the woods on the right
jx,jy=at(26,41); d=np.array(at(22,58))-np.array([jx,jy]); d/=np.hypot(*d); s_=np.array([-d[1],d[0]]); JZ=LAKE+1.05
for i in range(46): p0=np.array([jx,jy])+d*(i*.40-1.5); o=box('pk',(p0[0],p0[1],JZ),(1.9,.34,.08),0); o.rotation_euler=(0,0,0); o.data.transform(Matrix.Translation(-Vector((p0[0],p0[1],JZ)))); o.data.transform(Matrix.Rotation(math.atan2(s_[1],s_[0]),4,'Z')); o.location=(p0[0],p0[1],JZ); o.data.materials.append(WOOD if i%7 else SNOW)
for i in range(8):
    for sg in(-1,1): p0=np.array([jx,jy])+d*(i*2.4)+s_*sg*.95; o=tube('ps',[(p0[0],p0[1],LAKE-1),(p0[0],p0[1],JZ+.55)],.10,7); o.data.materials.append(WOOD); o=sphere('sn',(p0[0],p0[1],JZ+.58),.15,8,6); o.data.materials.append(SNOW)
p0=np.array([jx,jy])+d*17; o=tube('lp',[(p0[0],p0[1],JZ),(p0[0],p0[1],JZ+2.3)],.05,6); o.data.materials.append(WOOD); o=sphere('lb',(p0[0],p0[1],JZ+2.42),.15,10,8); o.data.materials.append(LAMP); pl(p0[0],p0[1],JZ+2.4,260,.15)
for (p,q,rt) in((-57,44,.5),(-70,60,2.2),(147,70,.9)): x,y=at(p,q); z=float(H(x,y)); house(x,y,z,rt,6.5,8,3,3.8,WALL[2],int(q)); lx,ly=at(p+5,q-6); lamp(lx,ly,2.8,300)
# ---- things within a walk are real in the app
NEAR=[o for o in bpy.data.objects if o not in NB]
if mode=='pano':
    for o in NEAR: o.hide_render=True
# ---- camera and render
bg=lights_world(); cam=link(bpy.data.objects.new('c',bpy.data.cameras.new('c'))); sc.camera=cam; cam.data.type='PANO'; cam.data.panorama_type='EQUIRECTANGULAR'; cam.data.clip_end=9000; cam.data.clip_start=6.; cam.location=(C[0],C[1],1.0); cam.data.latitude_min=math.radians(-20); cam.data.latitude_max=math.radians(32)
if mode=='near':
    exec(open('/home/user/xmas/blender/near.py').read()); sys.exit()
sc.render.resolution_x=W; sc.render.resolution_y=int(W*52/120); sc.cycles.samples=int(sys.argv[3]); vl=sc.view_layers[0]; vl.use_pass_z=True; vl.use_pass_position=True; sc.render.use_compositing=False
sc.render.image_settings.media_type='MULTI_LAYER_IMAGE' if hasattr(sc.render.image_settings,'media_type') else sc.render.image_settings.media_type; sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
# camera looks at the garden direction (-y); longitude grows to its right, ph grows to its left
cam.rotation_euler=(math.pi/2,0,math.pi)
for i in ([int(sys.argv[4])] if len(sys.argv)>4 else (2,0,1)):
    a,b=((-75,45),(45,165),(165,285))[i]; cam.data.longitude_min=math.radians(a); cam.data.longitude_max=math.radians(b); sc.render.filepath=f'{OUT}/pano{i}.exr'; t=time.time(); bpy.ops.render.render(write_still=True); print('tile',i,time.time()-t,flush=True)
