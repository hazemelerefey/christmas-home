# snow laden firs, built from drooping boughs: dark needle fans below, snow pads on top
import numpy as np, bpy, math
from lib import *
from terrain import fbm
def quadsheet(P): # grid (m,n,3) -> verts, quads
    m,n=P.shape[:2]; i=np.arange(m*n).reshape(m,n); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); return P.reshape(-1,3),q
def build(name,V,Q,C,uv=None,mats=(),mi=None,smooth=True):
    me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',np.asarray(V,np.float32).ravel()); nt=len(Q); k=Q.shape[1]; me.loops.add(nt*k); me.polygons.add(nt); me.loops.foreach_set('vertex_index',Q.astype(np.int32).ravel()); me.polygons.foreach_set('loop_start',np.arange(nt,dtype=np.int32)*k); me.update(calc_edges=True)
    if C is not None: ca=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); ca.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype(np.float32).ravel())
    if uv is not None: ul=me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',uv.astype(np.float32).ravel())
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',mi.astype(np.int32))
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(nt,bool))
    return bpy.data.objects.new(name,me)
def fir(name,seed,detail=1.0,snow=1.0,slim=1.0,mats=()):
    """1 m tall. detail 1 = seen close (feathered boughs), .35 = forest filler"""
    r=np.random.RandomState(seed); V=[];Q=[];C=[];U=[];M=[];o=0; hero=detail>.6
    def put(P,col,uv,mat):
        nonlocal o; v,q=quadsheet(P); V.append(v); Q.append(q+o); C.append(np.broadcast_to(col,v.shape) if np.ndim(col)==1 else col.reshape(-1,3)); u=np.asarray(uv).reshape(-1,2); U.append(u[q].reshape(-1,2)); M.append(np.full(len(q),mat)); o+=len(v)
    def spray(cl,s,w,Lb,f,n,m,pad):
        t=np.linspace(0,1,n); e=np.linspace(-1,1,m); rg=1+.42*(r.rand(n,m)-.5)*(np.abs(e)[None]>.6); d=cl[-1]-cl[0]; d=d/(np.linalg.norm(d)+1e-9)
        P=cl[:,None]+s*(e[None,:,None]*(w*1.35)[:,None,None]*rg[...,None])+d*((np.abs(e)*.10*Lb)[None,:,None]); P[...,2]-=(np.abs(e)**1.7)[None]*(w*.62)[:,None]+.003+.010*r.rand(n,m); g=np.array([.016,.042,.036])*r.uniform(.6,1.5); col=np.ones((n,m,3))*g*(1+.8*r.rand(n,m,1))*(.55+.9*t)[:,None,None]
        uv=np.stack(np.broadcast_arrays((e*.5+.5)[None]*min(1,w.max()*14)+r.rand(),t[:,None]),-1); uv[...,0]=np.broadcast_to((e*.5+.5)[None],(n,m)); put(P,col,uv,1)
        if hero: P2=P.copy(); P2[...,2]-=.006+w[:,None]*.30; P2+=s*(e[None,:,None]*(w*.16)[:,None,None]); put(P2,col*.6,uv,1)
        if r.rand()<pad:
            k0=r.uniform(.05,.22); k1=r.uniform(.84,1.03); tt=np.linspace(k0,k1,n); c2=np.stack([np.interp(tt,t,cl[:,i]) for i in range(3)],-1); pr=np.sin(np.pi*np.clip((tt-k0)/(k1-k0)*.94+.03,0,1)); th=(.010+.42*w.max() if hero else .030+.075*Lb)*pr**.55*snow*r.uniform(.6,1.25); ww=np.interp(tt,t,w)*r.uniform(.66,.98)*pr**.45
            e2=np.linspace(-1,1,m+2); ne=1+.34*(r.rand(n,m+2)-.5); P=c2[:,None]+s*(e2[None,:,None]*ww[:,None,None]*ne[...,None]); P[...,2]+=th[:,None]*(1-np.abs(e2)**2.6)[None]*(.7+.6*r.rand(n,m+2))-(np.abs(e2)**2.2)[None]*(ww*.40)[:,None]; put(P,np.array([.80,.86,.94]),np.zeros((n,m+2,2)),2)
    nl=30 if hero else 16; a=np.linspace(0,2*np.pi,9); z=np.linspace(0,.97,8); put(np.stack([np.outer(.017*(1-z*.95),np.cos(a)),np.outer(.017*(1-z*.95),np.sin(a)),np.outer(z,np.ones(9))],-1),np.array([.05,.035,.03]),np.zeros((8,9,2)),0)
    for l in range(nl):
        f=l/(nl-1); h=.075+.885*f**.94; L=(.225*(1-f)**.80+.018)*slim*r.uniform(.90,1.08); nb=int(round((8-3.5*f)*(1 if hero else .82))); off=r.rand()*6.28
        for b in range(nb):
            an=off+2*np.pi*(b+r.uniform(-.28,.28))/nb; Lb=L*r.uniform(.74,1.18); d=np.array([math.cos(an),math.sin(an),0]); s=np.array([-d[1],d[0],0]); n=8 if hero else 6; t=np.linspace(0,1,n); up=.10+.55*f; droop=(.66-.42*f)*r.uniform(.75,1.25)
            cz=lambda t:up*t-droop*t**1.9+.14*np.maximum(0,t-.70); at=lambda t:np.stack([d[0]*t*Lb,d[1]*t*Lb,h+Lb*cz(t)],-1); prof=np.sin(np.pi*np.clip(t*.93+.07,0,1)**.72)**.8
            if not hero: spray(at(t),s,Lb*.40*prof+.002,Lb,f,n,5,.96*snow); continue
            spray(at(t),s,Lb*.125*prof+.0015,Lb,f,n,5,.9*snow)
            for k,tk in enumerate((.20,.34,.48,.61,.73,.84)):
                for sg in (-1,1):
                    if r.rand()<.08: continue
                    a2=math.radians(r.uniform(38,56)-14*tk); d2=d*math.cos(a2)+s*sg*math.sin(a2); s2=np.array([-d2[1],d2[0],0]); l2=Lb*(.52*(1-tk*.72))*r.uniform(.75,1.2); t2=np.linspace(0,1,5); p0=at(np.array([tk]))[0]; dz=(cz(np.array([min(1,tk+.1)]))-cz(np.array([tk])))[0]/.1; c2=p0+d2*(t2*l2)[:,None]; c2[:,2]=p0[2]+l2*(dz*.55*t2-.34*t2**2*r.uniform(.6,1.4)); spray(c2,s2,l2*.24*np.sin(np.pi*np.clip(t2*.93+.07,0,1)**.72)**.8+.001,l2,f,5,4,.80*snow)
    a=np.linspace(0,2*np.pi,7); put(np.stack([np.outer([.004,.008,.001],np.cos(a)),np.outer([.004,.008,.001],np.sin(a)),np.outer([.93,.97,1.02],np.ones(7))],-1),np.array([.80,.86,.94]),np.zeros((3,7,2)),2)
    return build(name,np.concatenate(V),np.concatenate(Q),np.concatenate(C),np.concatenate(U),mats,np.concatenate(M))
def nodes(m): m.use_nodes=True; n=m.node_tree; n.nodes.clear(); return n
def fir_mats():
    def bark():
        m=bpy.data.materials.new('bark'); n=nodes(m); o=n.nodes.new('ShaderNodeOutputMaterial'); b=n.nodes.new('ShaderNodeBsdfDiffuse'); b.inputs[0].default_value=(.05,.035,.03,1); n.links.new(b.outputs[0],o.inputs[0]); return m
    def needle():
        m=bpy.data.materials.new('needle'); n=nodes(m); o=n.nodes.new('ShaderNodeOutputMaterial'); b=n.nodes.new('ShaderNodeBsdfDiffuse'); c=n.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; uv=n.nodes.new('ShaderNodeUVMap'); 
        # needles: fine fringe cut out of the fan
        mp=n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(46,5,1); n.links.new(uv.outputs[0],mp.inputs[0]); nz=n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1; nz.inputs['Detail'].default_value=2; n.links.new(mp.outputs[0],nz.inputs[0]); sp=n.nodes.new('ShaderNodeSeparateXYZ'); n.links.new(uv.outputs[0],sp.inputs[0])
        ma=lambda op,a=None,b=None:(lambda q:(setattr(q,'operation',op),[ (n.links.new(v,q.inputs[i]) if hasattr(v,'node') else setattr(q.inputs[i],'default_value',v)) for i,v in enumerate((a,b)) if v is not None],q.outputs[0])[-1])(n.nodes.new('ShaderNodeMath'))
        ed=ma('ABSOLUTE',ma('MULTIPLY',ma('SUBTRACT',sp.outputs[0],.5),2.)); ed=ma('MAXIMUM',ed,ma('MULTIPLY',ma('SUBTRACT',sp.outputs[1],.55),2.2)); th=ma('ADD',ma('MULTIPLY',ma('POWER',ma('MAXIMUM',ed,0.),2.),.42),.18); al=ma('GREATER_THAN',nz.outputs[0],th)
        tr=n.nodes.new('ShaderNodeBsdfTransparent'); mx=n.nodes.new('ShaderNodeMixShader'); n.links.new(al,mx.inputs[0]); n.links.new(tr.outputs[0],mx.inputs[1]); n.links.new(c.outputs[0],b.inputs[0]); n.links.new(b.outputs[0],mx.inputs[2]); n.links.new(mx.outputs[0],o.inputs[0]); return m
    def snow():
        m=bpy.data.materials.new('snowpad'); n=nodes(m); o=n.nodes.new('ShaderNodeOutputMaterial'); b=n.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value=(.82,.88,.95,1); b.inputs['Roughness'].default_value=.6
        t=n.nodes.new('ShaderNodeTexCoord'); nz=n.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=60; nz.inputs['Detail'].default_value=4; n.links.new(t.outputs['Object'],nz.inputs[0]); bp=n.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.02; n.links.new(nz.outputs[0],bp.inputs['Height']); n.links.new(bp.outputs[0],b.inputs['Normal']); n.links.new(b.outputs[0],o.inputs[0]); return m
    return [bark(),needle(),snow()]
