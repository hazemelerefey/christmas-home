import bpy, bmesh, math, random, os, sys, json
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
OUT='/home/user/xmas/build'
os.makedirs(OUT,exist_ok=True)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    return sc
def link(o):
    bpy.context.scene.collection.objects.link(o); return o
def srgb(h):
    """hex -> linear rgb"""
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple((x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4) for x in c)
def mesh(name,verts,faces,uvs=None,smooth=True):
    me=bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts],[],[tuple(f) for f in faces])
    me.update()
    if uvs is not None:
        ul=me.uv_layers.new(name='UVMap')
        li=np.zeros(len(me.loops),dtype=np.int32); me.loops.foreach_get('vertex_index',li)
        ul.data.foreach_set('uv',np.asarray(uvs,dtype=np.float32)[li].ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return link(bpy.data.objects.new(name,me))
def sel(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
def apply_mods(o):
    sel(o)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    return o
def paint(o,col,rough=0.6,metal=0.0,var=0.0):
    """per-corner colour + _PBR attribute"""
    me=o.data
    if isinstance(col,str): col=srgb(col)
    ca=me.color_attributes.get('Col') or me.color_attributes.new('Col','FLOAT_COLOR','POINT')
    n=len(me.vertices); a=np.ones((n,4),dtype=np.float32); a[:,:3]=col
    if var:
        a[:,:3]*=(1+var*(np.random.rand(n,1)-.5)*2)
    ca.data.foreach_set('color',a.ravel())
    p=me.attributes.get('_PBR') or me.attributes.new('_PBR','FLOAT_VECTOR','POINT')
    b=np.zeros((n,3),dtype=np.float32); b[:,0]=rough; b[:,1]=metal
    p.data.foreach_set('vector',b.ravel())
    return o
def smooth_angle(o,deg=35):
    sel(o); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg)); 
    return o
def box(name,c,s,bev=0.0,seg=2,col=None,rough=.6,metal=0,rot=None):
    """centre, size"""
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2]))
    if bev>0:
        bmesh.ops.bevel(bm,geom=list(bm.edges)+list(bm.verts),offset=bev,segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=link(bpy.data.objects.new(name,me)); 
    if rot: o.rotation_euler=rot
    o.location=c
    me.polygons.foreach_set('use_smooth',[bev>0]*len(me.polygons))
    bake_xf(o)
    if col is not None: paint(o,col,rough,metal)
    return o
def bake_xf(o):
    bpy.context.view_layer.update()
    o.data.transform(o.matrix_world); o.matrix_world=Matrix.Identity(4); return o
def lathe(name,prof,seg=24,c=(0,0,0),col=None,rough=.5,metal=0,axis='Z',arc=2*math.pi):
    """prof list of (r,z)"""
    vs=[];fs=[];uv=[]
    n=len(prof); closed=abs(arc-2*math.pi)<1e-6
    L=[0]
    for i in range(1,n): L.append(L[-1]+math.dist(prof[i],prof[i-1]))
    for i in range(seg+1):
        a=arc*i/seg
        for j,(r,z) in enumerate(prof):
            vs.append((r*math.cos(a),r*math.sin(a),z)); uv.append((i/seg,L[j]/max(L[-1],1e-6)))
    for i in range(seg):
        for j in range(n-1):
            a=i*n+j;b=(i+1)*n+j
            fs.append((a,b,b+1,a+1))
    vs=[(x+c[0],y+c[1],z+c[2]) for x,y,z in vs]
    o=mesh(name,vs,fs,uv)
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.dissolve_degenerate(bm,dist=1e-6,edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    if col is not None: paint(o,col,rough,metal)
    return o
def frames(pts,closed=False):
    P=[Vector(p) for p in pts]; n=len(P); T=[]
    for i in range(n):
        if closed: t=P[(i+1)%n]-P[i-1]
        else: t=P[min(i+1,n-1)]-P[max(i-1,0)]
        T.append(t.normalized())
    up=Vector((0,0,1)) if abs(T[0].z)<.9 else Vector((1,0,0))
    N=[(up-T[0]*up.dot(T[0])).normalized()]
    for i in range(1,n):
        v=N[-1]; v=(v-T[i]*v.dot(T[i]))
        N.append(v.normalized() if v.length>1e-6 else N[-1])
    return P,T,N
def tube(name,pts,r,seg=6,col=None,rough=.5,metal=0,closed=False,cap=True,vscale=1.0):
    P,T,N=frames(pts,closed); n=len(P); vs=[];fs=[];uv=[]; L=0
    for i in range(n):
        if i: L+=(P[i]-P[i-1]).length
        B=T[i].cross(N[i]); rr=r(i/(n-1)) if callable(r) else r
        for k in range(seg):
            a=2*math.pi*k/seg
            vs.append(P[i]+(N[i]*math.cos(a)+B*math.sin(a))*rr); uv.append((k/seg,L*vscale))
    m=n if closed else n-1
    for i in range(m):
        for k in range(seg):
            a=i*seg+k;b=i*seg+(k+1)%seg;c=((i+1)%n)*seg+(k+1)%seg;d=((i+1)%n)*seg+k
            fs.append((a,b,c,d))
    if cap and not closed:
        fs.append(tuple(range(seg))[::-1]); fs.append(tuple((n-1)*seg+k for k in range(seg)))
    o=mesh(name,vs,fs,uv)
    if col is not None: paint(o,col,rough,metal)
    return o
SUBDIV=0
def sweep(name,prof,path,closed=False,col=None,rough=.6,metal=0,up=(0,0,1),out=1):
    """2d profile (out,up) swept with mitres along a horizontal/planar path. prof x = away from wall (to the right of travel*out)"""
    up=Vector(up); P=[Vector(p) for p in path]
    if SUBDIV:
        Q=[]; k=len(P)
        for i in range(k if closed else k-1):
            a,b=P[i],P[(i+1)%k]; c=max(1,int(math.ceil((b-a).length/SUBDIV))); Q+=[a.lerp(b,j/c) for j in range(c)]
        if not closed: Q.append(P[-1])
        P=Q
    n=len(P); vs=[];fs=[]; m=len(prof)
    for i in range(n):
        if closed: a=P[i]-P[i-1]; b=P[(i+1)%n]-P[i]
        else:
            a=P[i]-P[i-1] if i else P[1]-P[0]; b=P[i+1]-P[i] if i<n-1 else a
        a.normalize(); b.normalize()
        na=a.cross(up)*out; nb=b.cross(up)*out; mm=(na+nb).normalized(); k=1/max(.2,mm.dot(na))
        for (x,z) in prof: vs.append(P[i]+mm*(x*k)+up*z)
    for i in range(n if closed else n-1):
        for j in range(m-1):
            a=i*m+j;b=((i+1)%n)*m+j
            fs.append((a,b,b+1,a+1))
    o=mesh(name,vs,fs,smooth=False)
    bm=bmesh.new(); bm.from_mesh(o.data); bm.to_mesh(o.data); bm.free()
    if col is not None: paint(o,col,rough,metal)
    return o
def recalc(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def uvbox(o,scale=1.0,off=(0,0)):
    """world-space cube projection, 1 uv unit = scale metres"""
    me=o.data
    ul=me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        n=p.normal; ax=max(range(3),key=lambda i:abs(n[i]))
        for li in p.loop_indices:
            v=me.vertices[me.loops[li].vertex_index].co
            u=(v.y,v.z) if ax==0 else ((v.x,v.z) if ax==1 else (v.x,v.y))
            ul.data[li].uv=(u[0]/scale+off[0],u[1]/scale+off[1])
    return o
def ensure_uv(o,scale=1.0):
    if not o.data.uv_layers.get('UVMap'): uvbox(o,scale)
    return o
def join(obs,name):
    obs=[o for o in obs if o]
    for o in obs:
        ensure_uv(o)
    sel(*obs); bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; o.name=name; o.data.name=name; return o
def remesh_union(obs,name,voxel=.004,smooth=6,ratio=.2):
    o=join(obs,name)
    m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=voxel
    s=o.modifiers.new('s','SMOOTH'); s.iterations=smooth; s.factor=.5
    d=o.modifiers.new('d','DECIMATE'); d.ratio=ratio
    apply_mods(o); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); 
    for u in list(o.data.uv_layers): o.data.uv_layers.remove(u)
    return o
def sphere(name,c,r,seg=16,ring=10,col=None,rough=.5,metal=0,scale=(1,1,1)):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=ring,radius=r)
    for v in bm.verts: v.co=Vector((v.co.x*scale[0]+c[0],v.co.y*scale[1]+c[1],v.co.z*scale[2]+c[2]))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=link(bpy.data.objects.new(name,me)); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if col is not None: paint(o,col,rough,metal)
    return o
def tris(o): 
    return sum(len(p.vertices)-2 for p in o.data.polygons)
def emis_mat(name,build):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=nt.nodes.new('ShaderNodeOutputMaterial'); em=nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0],out.inputs[0])
    build(nt,em); return m
def bez(p0,p1,p2,p3,n=12):
    p0,p1,p2,p3=map(Vector,(p0,p1,p2,p3)); r=[]
    for i in range(n):
        t=i/(n-1); r.append(p0*(1-t)**3+p1*3*t*(1-t)**2+p2*3*t*t*(1-t)+p3*t**3)
    return r
