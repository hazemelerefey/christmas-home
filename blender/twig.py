import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
import numpy as np
# four fir sprays rendered from above -> colour+alpha, normal
rng=np.random.default_rng(5)
def shoot(p0,d0,L,nneed,verts,faces,cols,rngv,curl=.15,needle=.021,spread=1.0):
    d=np.array(d0,float); d/=np.linalg.norm(d); side=np.array([-d[1],d[0],0]); 
    n=max(5,int(L/.012)); pts=[]; p=np.array(p0,float); bend=rngv.normal(0,curl)
    for i in range(n+1):
        pts.append(p.copy()); a=bend/n; dd=np.array([d[0]*math.cos(a)-d[1]*math.sin(a),d[0]*math.sin(a)+d[1]*math.cos(a),d[2]]); d=dd; p=p+d*(L/n)
    pts=np.array(pts)
    # stem
    for i in range(n):
        a,b=pts[i],pts[i+1]; dd=(b-a)/np.linalg.norm(b-a); s=np.array([-dd[1],dd[0],0]); w=.0021*(1-.6*i/n)
        o=len(verts); verts+= [a-s*w,a+s*w,b+s*w,b-s*w,(a)+np.array([0,0,w]),(b)+np.array([0,0,w])]
        faces+=[(o,o+4,o+5,o+3),(o+4,o+1,o+2,o+5)]; cols+=[(.16,.085,.035)]*6
    # needles
    for k in range(nneed):
        t=rngv.random()**.92; f=t*n; i=min(int(f),n-1); q=pts[i]+(pts[i+1]-pts[i])*(f-i); dd=pts[i+1]-pts[i]; dd/=np.linalg.norm(dd)
        s=np.array([-dd[1],dd[0],0]); u=np.array([0,0,1.])
        az=rngv.uniform(-.55,math.pi+.55); 
        if rngv.random()<.45: az=rngv.choice([rngv.normal(.15,.25),rngv.normal(math.pi-.15,.25)])
        rad=s*math.cos(az)+u*math.sin(az)*.75
        fw=rngv.uniform(.35,.75)+.5*t
        nd=rad*spread+dd*fw; nd/=np.linalg.norm(nd)
        ln=needle*rngv.uniform(.75,1.15)*(1-.35*max(0,t-.8)/.2)
        w=.00115*rngv.uniform(.8,1.2)
        sd=np.cross(nd,u); sd/=max(1e-6,np.linalg.norm(sd)); up2=np.cross(sd,nd)
        mid=q+nd*ln*.55+dd*ln*.03; tip=q+nd*ln+dd*ln*.12+np.array([0,0,-.0015])
        o=len(verts)
        verts+=[q-sd*w*.7,q+sd*w*.7,mid-sd*w,mid+sd*w,tip,mid+up2*w*.9,q+up2*w*.6]
        faces+=[(o,o+6,o+5,o+2),(o+6,o+1,o+3,o+5),(o+2,o+5,o+4),(o+5,o+3,o+4)]
        young=max(0,(t-.72)/.28); g=rngv.random()
        base=np.array([.030,.088,.034])*(.65+.75*g); yng=np.array([.095,.20,.055])*(.8+.4*g)
        blue=np.array([.028,.085,.055])
        c=base*(1-young*.75)+yng*young*.75; 
        if g>.72: c=c*.6+blue*.4*(.9+g*.4)
        cols+=[tuple(c*.7)]*2+[tuple(c)]*2+[tuple(c*1.35)]+[tuple(c*1.1)]+[tuple(c*.7)]
def spray(seed,kind):
    r=np.random.default_rng(seed); v=[];f=[];c=[]
    L=.24; nd=.0150
    shoot((0,-.12,0),(r.normal(0,.05),1,0.0),L,560,v,f,c,r,.10,nd)
    ns=[6,5,6][kind]
    for i in range(ns):
        t=.12+.70*i/(ns-1); y=-.12+L*t
        for sgn in (-1,1):
            ll=(.125*(1-t*.62))*r.uniform(.82,1.10); a=r.uniform(.80,1.02)-.18*t
            yy=y+r.uniform(-.007,.007)+(.012 if sgn>0 else 0)
            shoot((0,yy,0),(sgn*math.sin(a),math.cos(a),r.uniform(-.05,.10)),ll,int(2500*ll),v,f,c,r,.20,nd*.95)
            if ll>.085:
                for q,s2 in ((.42,-1),(.62,1)):
                    if r.random()<.25: continue
                    a2=sgn*a+s2*.72; x0=sgn*math.sin(a)*ll*q; y0=yy+math.cos(a)*ll*q
                    shoot((x0,y0,.001),(math.sin(a2),math.cos(a2),.05),ll*.40,int(2600*ll*.40),v,f,c,r,.2,nd*.85)
    return v,f,c
sc=reset()
sc.view_settings.view_transform='Standard'
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=1024
sc.cycles.samples=48; sc.cycles.use_denoising=False; sc.cycles.pixel_filter_type='BLACKMAN_HARRIS'; sc.cycles.filter_width=1.1
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=.572; co=link(bpy.data.objects.new('c',cam)); co.location=(0,0,2); sc.camera=co
objs=[]
for i in range(4):
    v,f,c=spray(11+i*7,i%3)
    o=mesh(f'sp{i}',v,f,smooth=False); ca=o.data.color_attributes.new('Col','FLOAT_COLOR','POINT')
    ca.data.foreach_set('color',np.c_[np.array(c),np.ones(len(c))].astype(np.float32).ravel())
    o.location=((-.143,.143)[i%2],(.143,-.143)[i//2],0); objs.append(o); print(i,len(f))
def colm(nt,em):
    vc=nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name='Col'
    ao=nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.03; ao.samples=8
    g=nt.nodes.new('ShaderNodeGeometry'); 
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=.85
    nt.links.new(vc.outputs[0],mx.inputs[6]); nt.links.new(ao.outputs[1],mx.inputs[7]); nt.links.new(mx.outputs[2],em.inputs[0]); em.inputs[1].default_value=2.0
def norm(nt,em):
    g=nt.nodes.new('ShaderNodeNewGeometry'); m=nt.nodes.new('ShaderNodeVectorMath'); m.operation='MULTIPLY_ADD'
    m.inputs[1].default_value=(.5,.5,.5); m.inputs[2].default_value=(.5,.5,.5); nt.links.new(g.outputs['Normal'],m.inputs[0]); nt.links.new(m.outputs[0],em.inputs[0])
M1=None
def colm2(nt,em):
    vc=nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name='Col'
    ao=nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.03; ao.samples=8
    mx=nt.nodes.new('ShaderNodeVectorMath'); mx.operation='MULTIPLY'; nt.links.new(vc.outputs[0],mx.inputs[0]); nt.links.new(ao.outputs[1],mx.inputs[1])
    nt.links.new(mx.outputs[0],em.inputs[0]); em.inputs[1].default_value=2.2
A=emis_mat('col',colm2); B=emis_mat('nrm',norm)
for m,n in((A,'twig_col'),(B,'twig_nrm')):
    for o in objs: o.data.materials.clear(); o.data.materials.append(m)
    sc.view_settings.view_transform='Standard' if n=='twig_col' else 'Raw'
    sc.render.filepath=f'{OUT}/{n}.png'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
    bpy.ops.render.render(write_still=True)
