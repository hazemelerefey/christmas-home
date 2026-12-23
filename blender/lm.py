import sys; sys.path.insert(0,'/home/user/xmas/blender')
import numpy as np, json, os
from PIL import Image
O='/home/user/xmas/build/'; P='/home/user/xmas/web/public/a/'; RES=2048
from denoise import denoise
from scipy.ndimage import distance_transform_edt as edt
def load(l):
    f=O+f'lm_{l}_{RES}.npy'
    if not os.path.exists(f): print('missing',l); return None
    c=O+f'lm_{l}_dn.npy'
    if os.path.exists(c) and os.path.getmtime(c)>os.path.getmtime(f): return np.load(c).astype(np.float32)
    a=np.load(f).astype(np.float32); m=a.sum(-1)<=0
    i=edt(m,return_distances=False,return_indices=True); a=a[i[0],i[1]]  # fill gaps so nothing dark bleeds in
    a=np.minimum(a,np.percentile(a,99.97)*2); d=np.maximum(0,denoise(a)); np.save(c,d.astype(np.float16)); return d
z=np.zeros((RES,RES,3),np.float32); S,F,T=[load(k) for k in('static','fire','tree')]
R=[]
def enc(a,q=99.95): r=float(np.percentile(a,q)); R.append(round(r,3)); return np.sqrt(np.clip(a/r,0,1))
lumS=lambda a:(a@np.array([.25,.6,.15],np.float32))[...,None]
s=enc(S*.72+lumS(S)*.28*np.array([1.06,1.0,.92],np.float32)) if S is not None else (R.append(1.0) or z+.5)
FC=np.array([1,.46,.13]); f=enc((F/FC).mean(-1)*.5+F[...,0]*.5) if F is not None else (R.append(1.) or z[...,0])
t=enc(T.mean(-1)) if T is not None else (R.append(1.) or z[...,0])
dith=lambda a:np.clip(a*255+.5,0,255).astype(np.uint8)
Image.fromarray(dith(s+(np.random.default_rng(2).random(s.shape[:2])[...,None]-.5)/255*.8)[::-1]).save(P+'lm0.webp',quality=94,method=6)
for n,x in(('lm1',f),('lm2',t)): Image.fromarray(dith(x+(np.random.default_rng(3).random(x.shape)-.5)/255*.8)[::-1],'L').save(P+n+'.webp',quality=92,method=6) # one grey picture each: two lights packed in red and green lose detail to colour compression
json.dump(R,open(P+'lm.json','w')); print(R,os.path.getsize(P+'lm0.webp')//1024,os.path.getsize(P+'lm1.webp')//1024,os.path.getsize(P+'lm2.webp')//1024)

def calm(a,s=5): # light colour changes slowly outdoors: keep the brightness detail, smooth the leftover colour speckle within similar brightness
    from scipy.ndimage import gaussian_filter as G
    L=np.maximum(a@np.array([.25,.6,.15],np.float32),1e-5); c=a/L[...,None]; l=np.log(L); lo=np.floor(l.min()); n=np.zeros_like(a); w=np.zeros_like(L)
    for k in np.arange(lo,l.max()+1,1.0):
        m=np.exp(-.5*((l-k)/.6)**2).astype(np.float32); g=G(m,s)+1e-6; o=np.stack([G(c[...,j]*m,s)/g for j in range(3)],-1); n+=o*m[...,None]; w+=m
    c=n/w[...,None]; c/=np.maximum(c@np.array([.25,.6,.15],np.float32),1e-5)[...,None]; return c*L[...,None]
x=O+'lm_ext.npy'
if os.path.exists(x):
    a=np.load(x).astype(np.float32); m=a.sum(-1)<=0; i=edt(m,return_distances=False,return_indices=True); a=np.maximum(0,denoise(a[i[0],i[1]])); a=calm(a); r=8.0; e=np.cbrt(np.clip(a/r,0,1)); e+=(np.random.default_rng(1).random(e.shape[:2])[...,None]-.5)/255*.8; Image.fromarray(dith(e)[::-1]).save(P+'lmx.webp',quality=93,method=6); json.dump([r],open(P+'lmx.json','w')); print('ext',r,os.path.getsize(P+'lmx.webp')//1024)
