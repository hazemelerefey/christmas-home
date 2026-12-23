import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
import pickle, time, xatlas
from glb import yup
MODE=sys.argv[1] if len(sys.argv)>1 else 'preview'; RES=int(sys.argv[2]) if len(sys.argv)>2 else 2048; SPP=int(sys.argv[3]) if len(sys.argv)>3 else 64
LAY=sys.argv[4].split(',') if len(sys.argv)>4 else ['static','fire','tree']
sc=reset(); d=pickle.load(open(OUT+'/room.pkl','rb')); A=d['A']
UVF=OUT+f'/room_uv_{RES}.pkl'
if not os.path.exists(UVF):
    t=time.time(); at=xatlas.Atlas(); parts=[]
    for k,a in A.items():
        P=a['P']*1.0; T=a['T']; 
        if k=='rug': parts.append((k,np.arange(len(T)),.55))
        elif k=='vc':
            c=P[T].mean(1); hi=c[:,2]>2.9; fr=(c[:,1]<-3.45)&~hi; parts+=[(k,np.where(hi)[0],.45),(k,np.where(fr)[0],.62),(k,np.where(~hi&~fr)[0],1.0)]
        elif k in('mo','st2'): parts.append((k,np.arange(len(T)),1.75 if k=='mo' else 1.35))
        elif k=='bark': parts.append((k,np.arange(len(T)),.8))
        elif k=='brick': parts.append((k,np.arange(len(T)),.8))
        else: parts.append((k,np.arange(len(T)),1.0))
    for (k,ti,s) in parts:
        a=A[k]; T=a['T'][ti]; u,inv=np.unique(T,return_inverse=True); at.add_mesh((a['P'][u]*s).astype(np.float32),inv.reshape(-1,3).astype(np.uint32),a['N'][u].astype(np.float32))
    co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=1.6; co.max_cost=3.0
    po=xatlas.PackOptions(); po.resolution=RES; po.padding=4; po.bilinear=True; po.create_image=False
    # find a density which fits one atlas
    lo,hi=40.,260.*RES/2048
    for it in range(1):
        pass
    po.texels_per_unit=0; at.generate(co,po,False)
    print('atlas',at.width,at.height,'tpu',at.texels_per_unit,'charts',at.chart_count,'util',at.utilization,at.atlas_count,round(time.time()-t,1),flush=True)
    R={k:[] for k in A}
    for i,(k,ti,s) in enumerate(parts):
        a=A[k]; T=a['T'][ti]; u=np.unique(T); vm,idx,uv=at[i]; src=u[vm]
        R[k].append(dict(P=a['P'][src],N=a['N'][src],UV=a['UV'][src],C=a['C'][src],M=a['M'][src],L=uv,T=idx.astype(np.int64)))
    from glb import cat
    R={k:cat(v) for k,v in R.items()}
    pickle.dump(R,open(UVF,'wb'))
R=pickle.load(open(UVF,'rb'))
for k in ('mo','st2'): R[k]=dict(A[k]) # smooth trims are lit per vertex
print('verts',{k:len(v['P']) for k,v in R.items()})
ALB={'floor':(.36,.20,.095),'stone':(.72,.62,.46),'st2':(.72,.62,.46),'brick':(.07,.045,.032),'bark':(.16,.10,.06),'rug':(.62,.54,.42)}
def mat(k):
    m=bpy.data.materials.new(k); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(b.outputs[0],out.inputs[0])
    if k in ALB: b.inputs[0].default_value=(*ALB[k],1)
    else: c=nt.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; nt.links.new(c.outputs[0],b.inputs[0])
    return m
obs=[]
def mk(name,a):
    me=bpy.data.meshes.new(name); me.vertices.add(len(a['P'])); me.vertices.foreach_set('co',a['P'].astype(np.float32).ravel())
    nt=len(a['T']); me.loops.add(nt*3); me.polygons.add(nt); me.loops.foreach_set('vertex_index',a['T'].astype(np.int32).ravel()); me.polygons.foreach_set('loop_start',np.arange(nt,dtype=np.int32)*3)
    me.update(calc_edges=True); me.validate()
    if 'L' in a: ul=me.uv_layers.new(name='LM'); ul.data.foreach_set('uv',a['L'][a['T'].ravel()].astype(np.float32).ravel())
    ca=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); c=a['C'].copy()
    if name in('knit',): c[:,:3]*=.7
    ca.data.foreach_set('color',c.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth',[True]*nt); 
    me.normals_split_custom_set_from_vertices([tuple(q) for q in a['N']])
    o=link(bpy.data.objects.new(name,me)); me.materials.append(mat(name)); return o
for k,a in R.items(): obs.append(mk(k,a))
dyn=mk('dyn',d['D']); 
# tree stand-in: real sprays as opaque-ish cards are too dark, use a noisy cone + actual cards at 45% transparency
t=np.load(OUT+'/tree_np.npz'); TX,TY=-1.0,1.52
tp=mesh('tree',t['V']+np.array([TX,TY,0]),t['F'],t['UV'],smooth=False); m=bpy.data.materials.new('tw'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
im=bpy.data.images.load(OUT+'/twig_col.png'); ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=im; tr=nt.nodes.new('ShaderNodeBsdfTransparent'); df=nt.nodes.new('ShaderNodeBsdfDiffuse'); mx=nt.nodes.new('ShaderNodeMixShader'); o_=nt.nodes.new('ShaderNodeOutputMaterial')
df.inputs[0].default_value=(.05,.11,.05,1)
nt.links.new(ti.outputs[1],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(df.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o_.inputs[0]); 
if MODE=='preview': nt.links.new(ti.outputs[0],df.inputs[0])
tp.data.materials.append(m); 
trunk=tube('trunk',[(TX,TY,.02),(TX,TY,1.6)],lambda q:.05*(1-.7*q),8); trunk.data.materials.append(mat('bark'))
# ---- lights per layer
WARM=(1,.60,.27); FL=(1,.46,.13)
def pt(c,w,col,r=.02): 
    l=bpy.data.lights.new('p','POINT'); l.energy=w; l.color=col; l.shadow_soft_size=r; o=link(bpy.data.objects.new('p',l)); o.location=c; return o
def area(c,w,col,sx,sy,rot,spread=math.pi):
    l=bpy.data.lights.new('a','AREA'); l.energy=w; l.color=col; l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.spread=spread; o=link(bpy.data.objects.new('a',l)); o.location=c; o.rotation_euler=rot; return o
flames=json.load(open(OUT+'/flames.json'))
LAYERS={'static':[],'fire':[],'tree':[]}
S=LAYERS['static']
for f in flames['sconce']: S.append(pt(f,3.6,WARM,.018))
for f in flames['mantel']: S.append(pt(f,1.5,WARM,.014))
for f in flames['tea']: S.append(pt(f,.55,WARM,.012))
S.append(pt((2.80,-1.80,1.52),15,(1,.66,.34),.07)) # floor lamp
S.append(area((2.93,.62,2.27),5.5,(1,.70,.40),.05,.5,(0,math.radians(-28),0),math.radians(120)))  # picture light
S.append(area((-3.25,-.60,1.63),34,(.34,.50,1.0),1.9,1.6,(0,math.radians(-78),0)))   # night sky through the window
S.append(area((.1,-.4,2.9),8,(1,.72,.46),4.4,4.4,(0,0,0)))   # soft fill standing in for ceiling bounce
F=LAYERS['fire']
for (x,y,z,w) in ((.88,2.42,.42,15),(1.05,2.44,.50,24),(1.22,2.42,.43,16),(1.05,2.36,.33,9)): F.append(pt((x,y,z),w*1.35,FL,.05))
Tt=LAYERS['tree']; tj=json.load(open(OUT+'/tree.json')); bl=tj['bulbs']
for i in range(3,len(bl),6): x,y,z=bl[i]; Tt.append(pt((TX+x*1.06,TY-z*1.06,y),1.15,(1,1,1),.02))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=[n for n in w.node_tree.nodes if n.type=='BACKGROUND']; 
if bg: bg[0].inputs[0].default_value=(0,0,0,1); bg[0].inputs[1].default_value=0
def show(l):
    for k,v in LAYERS.items():
        for o in v: o.hide_render=(k!=l and l!='all')
sc.cycles.samples=SPP; sc.cycles.max_bounces=5; sc.cycles.diffuse_bounces=5; sc.cycles.sample_clamp_indirect=6; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False; sc.cycles.transparent_max_bounces=16
if MODE=='preview':
    show('all'); cam=bpy.data.cameras.new('c'); co=link(bpy.data.objects.new('c',cam)); sc.camera=co; cam.clip_start=.05
    for i,(p,q,f,rx,ry) in enumerate((((.05,-2.9,1.55),(-.0,2.0,1.12),75,480,900),((.6,-2.6,1.6),(.05,2.0,1.0),52,960,600),((-1.6,1.0,1.6),(1.6,-3.4,1.0),70,960,600))):
        co.location=p; co.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler(); cam.sensor_fit='VERTICAL'; cam.angle=math.radians(f)
        sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.6; sc.cycles.use_denoising=True
        sc.render.filepath=OUT+f'/prev{i}.png'; bpy.ops.render.render(write_still=True)
elif MODE=='vert':
    b=sc.render.bake; b.target='VERTEX_COLORS'; b.use_pass_direct=True; b.use_pass_indirect=True; b.use_pass_color=False; V={}
    for l in LAY:
        t0=time.time(); show(l)
        for o in obs:
            if o.name not in('mo','st2'): continue
            me=o.data; ca=me.color_attributes.get('LV') or me.color_attributes.new('LV','FLOAT_COLOR','POINT'); me.color_attributes.active_color=ca; sel(o); bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},use_clear=True)
            q=np.empty(len(me.vertices)*4,np.float32); me.color_attributes['LV'].data.foreach_get('color',q); V[(o.name,l)]=q.reshape(-1,4)[:,:3]
        print(l,'vertex light',round(time.time()-t0,1),{k[0]:float(v.mean()) for k,v in V.items() if k[1]==l},flush=True)
    pickle.dump(V,open(OUT+'/vlight.pkl','wb'))
else:
    img=bpy.data.images.new('lm',RES,RES,float_buffer=True,alpha=False)
    lmo=[o for o in obs if o.name not in ('mo','st2')]
    for o in lmo:
        nt=o.data.materials[0].node_tree; n=nt.nodes.new('ShaderNodeTexImage'); n.image=img; nt.nodes.active=n; n.select=True
    sel(*lmo); b=sc.render.bake; b.use_pass_direct=True; b.use_pass_indirect=True; b.use_pass_color=False; b.margin=4; b.margin_type='EXTEND'
    for l in LAY:
        t0=time.time(); show(l); bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=4,use_clear=True)
        px=np.empty(RES*RES*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(RES,RES,4)[...,:3]; np.save(OUT+f'/lm_{l}_{RES}.npy',px.astype(np.float16)); print(l,'baked',round(time.time()-t0,1),'mean',px.mean(),'p99',np.percentile(px,99),flush=True)
