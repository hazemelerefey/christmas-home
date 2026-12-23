import numpy as np, json, struct
CT={np.dtype('float32'):5126,np.dtype('uint16'):5123,np.dtype('uint32'):5125,np.dtype('uint8'):5121,np.dtype('int8'):5120,np.dtype('int16'):5122}
class GLB:
    def __init__(s): s.b=bytearray(); s.bv=[];s.ac=[];s.me=[];s.no=[];s.ma=[];s.mi={}
    def acc(s,a,typ,target=None,norm=False,mm=False):
        while len(s.b)%4: s.b.append(0)
        # 4-byte stride alignment
        if a.ndim==2 and a.dtype.itemsize*a.shape[1]%4 and target==34962:
            pad=(4-a.dtype.itemsize*a.shape[1]%4)//a.dtype.itemsize; st=a.dtype.itemsize*(a.shape[1]+pad)
            q=np.zeros((len(a),a.shape[1]+pad),a.dtype); q[:,:a.shape[1]]=a; raw=q.tobytes()
        else: st=None; raw=np.ascontiguousarray(a).tobytes()
        v={'buffer':0,'byteOffset':len(s.b),'byteLength':len(raw)}
        if target: v['target']=target
        if target==34962: v['byteStride']=st or a.dtype.itemsize*(a.shape[1])
        s.b+=raw; s.bv.append(v)
        A={'bufferView':len(s.bv)-1,'componentType':CT[a.dtype],'count':len(a),'type':typ}
        if norm: A['normalized']=True
        if mm: A['min']=a.min(0).tolist();A['max']=a.max(0).tolist()
        s.ac.append(A); return len(s.ac)-1
    def mat(s,n):
        if n not in s.mi: s.mi[n]=len(s.ma); s.ma.append({'name':n})
        return s.mi[n]
    def prim(s,pos,nrm,idx,uv=None,uv1=None,col=None,extra=None,mat='m'):
        at={'POSITION':s.acc(pos.astype(np.float32),'VEC3',34962,mm=True)}
        if nrm is not None:
            n=nrm/np.maximum(1e-9,np.linalg.norm(nrm,axis=1,keepdims=True)); at['NORMAL']=s.acc(np.round(n*127).astype(np.int8),'VEC3',34962,True)
        if uv is not None: at['TEXCOORD_0']=s.acc(uv.astype(np.float32),'VEC2',34962)
        if uv1 is not None: at['TEXCOORD_1']=s.acc(np.round(np.clip(uv1,0,1)*65535).astype(np.uint16),'VEC2',34962,True)
        if col is not None: at['COLOR_0']=s.acc(np.round(np.clip(np.c_[np.sqrt(np.clip(col[:,:3],0,1)),np.ones(len(col))],0,1)*255).astype(np.uint8),'VEC4',34962,True)  # sqrt-encoded!
        for k,v in (extra or {}).items():
            at[k]=s.acc(np.round(np.clip(v,0,1)*255).astype(np.uint8),{2:'VEC2',3:'VEC3',4:'VEC4'}[v.shape[1]],34962,True)
        idx=np.asarray(idx).ravel(); idx=idx.astype(np.uint16 if len(pos)<65535 else np.uint32)
        return {'attributes':at,'indices':s.acc(idx,'SCALAR',34963),'material':s.mat(mat)}
    def node(s,name,prims,t=None,extras=None):
        s.me.append({'name':name,'primitives':prims}); n={'name':name,'mesh':len(s.me)-1}
        if t is not None: n['translation']=[float(x) for x in t]
        if extras: n['extras']=extras
        s.no.append(n)
    def save(s,p):
        while len(s.b)%4: s.b.append(0)
        j={'asset':{'version':'2.0','generator':'xmas'},'scene':0,'scenes':[{'nodes':list(range(len(s.no)))}],'nodes':s.no,'meshes':s.me,'materials':s.ma,'accessors':s.ac,'bufferViews':s.bv,'buffers':[{'byteLength':len(s.b)}]}
        js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
        with open(p,'wb') as f:
            f.write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(s.b))); f.write(struct.pack('<II',len(js),0x4E4F534A)+js); f.write(struct.pack('<II',len(s.b),0x004E4942)+bytes(s.b))
        print(p,round((28+len(js)+len(s.b))/1024),'KB')
def yup(a): return np.c_[a[:,0],a[:,2],-a[:,1]]
def arrays(o,uvname='UVMap'):
    """blender object -> split-vertex arrays (Z-up)"""
    import bpy
    me=o.data; me.calc_loop_triangles()
    nl=len(me.loops); vi=np.empty(nl,np.int32); me.loops.foreach_get('vertex_index',vi)
    P=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',P); P=P.reshape(-1,3)
    CN=np.empty(nl*3,np.float32); me.corner_normals.foreach_get('vector',CN); CN=CN.reshape(-1,3)
    uv=np.zeros((nl,2),np.float32)
    if me.uv_layers.get(uvname): 
        q=np.empty(nl*2,np.float32); me.uv_layers[uvname].data.foreach_get('uv',q); uv=q.reshape(-1,2)
    col=np.ones((len(P),4),np.float32)*.8; ca=me.color_attributes.get('Col')
    if ca: q=np.empty(len(P)*4,np.float32); ca.data.foreach_get('color',q); col=q.reshape(-1,4)
    pb=np.zeros((len(P),3),np.float32); pb[:,0]=.6; pa=me.attributes.get('_PBR')
    if pa: q=np.empty(len(P)*3,np.float32); pa.data.foreach_get('vector',q); pb=q.reshape(-1,3)
    T=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('loops',T)
    key=np.c_[vi,np.round(CN*200).astype(np.int32),np.round(uv*4096).astype(np.int32)]
    _,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel()
    return dict(P=P[vi[first]],N=CN[first],UV=uv[first],C=col[vi[first]],M=pb[vi[first]],T=inv[T].reshape(-1,3))
def cat(L):
    o=0;T=[]
    for a in L: T.append(a['T']+o); o+=len(a['P'])
    r={k:np.concatenate([a[k] for a in L]) for k in L[0] if k!='T'}; r['T']=np.concatenate(T); return r
