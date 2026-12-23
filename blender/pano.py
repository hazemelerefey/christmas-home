# far view passes -> fogged, encoded pictures with a clear sky
import sys; sys.path.insert(0,'/home/user/xmas/blender'); import numpy as np, json, os, OpenEXR; from PIL import Image
from scipy.ndimage import uniform_filter
B='/home/user/xmas/build/'; O='/home/user/xmas/web/public/a/'; LAKE=-8.5
def sky(ph,e):
    g=lambda a:np.array(a); e=np.clip(e,0,90)[...,None]/90; c=g([.010,.024,.078])+(g([.042,.098,.250])-g([.010,.024,.078]))*np.exp(-e*4.2)+g([.105,.150,.225])*np.exp(-e*15.); ro=np.exp(-(((ph-97+180)%360-180)/62)**2)[...,None]
    return c+g([.52,.185,.215])*ro*np.exp(-e*12.5)+g([.42,.20,.06])*ro*np.exp(-e*34.)
def load(i):
    f=OpenEXR.File(f'{B}pano{i}.exr'); D={}; #
    for p in f.parts:
        n=p.name().split('.')[-1]
        for k,v in p.channels.items(): D[n if v.pixels.ndim==3 else (k.split('.')[-1] if n=='Position' else n)]=v.pixels
    return D
T=[]
for i in(0,1,2):
    D=load(i); c=np.maximum(0,D['Combined'].astype(np.float32)); a=np.clip(c[...,3:],0,1); rgb=c[...,:3]/np.maximum(a,1e-3); h,w=a.shape[:2]; lo=[[-75,45],[45,165],[165,285]][i]; ph=lo[0]+(np.arange(w)+.5)/w*120; el=32-(np.arange(h)+.5)/h*52; P,E=np.meshgrid(ph,el); 
    z=np.stack([D[k] for k in 'XYZ'],-1).astype(np.float32) if 'X' in D else D['Position'].astype(np.float32); pz=z[...,2]; d=np.hypot(z[...,0]+1,z[...,1]+10.5); d=np.where(a[...,0]>.01,d,5000)
    fog=1-np.exp(-(d/5200)**1.15); low=(1-np.exp(-np.maximum(0,d-120)/520))*np.exp(-np.maximum(0,pz-LAKE)/34)*.62; f=np.clip(fog+low*(1-fog),0,1)[...,None]
    fc=sky(P,np.maximum(E,.8))*.80+np.array([.03,.04,.06]); lum=rgb.max(-1,keepdims=True); f=f*(1-.55*np.clip((lum-1.2)/3,0,1)); rgb=rgb*(1-f)+fc*f; T.append((rgb,a))
R=float(1.9); 
def dither(x): return np.clip(x*255+np.random.RandomState(1).rand(*x.shape),0,255).astype(np.uint8)
for i,(rgb,a) in enumerate(T):
    e=np.sqrt(np.clip(rgb/R,0,1)); m=a[...,0]<.004; e[m]=np.sqrt(np.clip(sky(np.zeros(1),np.array([4.]))/R,0,1)); im=Image.fromarray(np.concatenate([dither(e),(np.clip(a,0,1)*255+.5).astype(np.uint8)],-1),'RGBA'); im.save(B+f'far{i}.png')
    for n,s in(('',1),('m',.75),('s',.5)): q=im if s==1 else im.resize((int(im.width*s)//4*4,int(im.height*s)//4*4),Image.LANCZOS); f=f'{O}far{i}{n}.webp'; q.save(f,quality=80 if s==1 else 82,method=6,alpha_quality=90); print(f[-11:],q.size,os.path.getsize(f)//1024,'KB')
# a plain look at it: tone mapped with the sky behind
def tone(x): x=x*1.0; return np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)**(1/2.2)
L=[]
for i in(0,1,2): rgb,a=T[i]; h,w=a.shape[:2]; lo=[[-75,45],[45,165],[165,285]][i]; P,E=np.meshgrid(lo[0]+(np.arange(w)+.5)/w*120,32-(np.arange(h)+.5)/h*52); s=sky(P,E); L.append(rgb*a+s*(1-a))
Image.fromarray((tone(np.concatenate(L,1))*255).astype(np.uint8)).save('/tmp/far.png')
