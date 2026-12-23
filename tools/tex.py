# final web textures
import numpy as np, os, json, shutil
from PIL import Image
B='/home/user/xmas/build/'; P='/home/user/xmas/web/public/a/'
def j(n,s=None,q=82,fmt='webp',src=None):
    im=Image.open(B+(src or n)+'.png'); im=im.convert('RGBA' if im.mode=='RGBA' else 'RGB')
    if s: im=im.resize((s,s),Image.LANCZOS)
    im.save(P+n+'.'+fmt,quality=q,method=6); return os.path.getsize(P+n+'.'+fmt)//1024
r={}
for n,s,q in(('floor_col',1024,80),('floor_nrm',1024,84),('stone_col',512,82),('brick_col',512,80),('brick_nrm',512,82),('knit_col',512,78),('knit_nrm',512,82),('bark_col',512,78),('grunge',256,85),('snow_nrm',512,80)): r[n]=j(n,s,q)
# floor roughness goes in the blue... keep it as its own small map
Image.open(B+'floor_rgh.png').convert('L').resize((512,512)).save(P+'floor_rgh.webp',quality=75)
# twig: dilate colour under the alpha so mips stay green
im=np.asarray(Image.open(B+'twig_col.png').convert('RGBA')).astype(np.float32)/255; nr=np.asarray(Image.open(B+'twig_nrm.png').convert('RGBA')).astype(np.float32)/255
from scipy.ndimage import gaussian_filter as G
def dil(rgb,a):
    out=rgb.copy(); w=a.copy(); o=rgb*a[...,None]
    acc=o.copy(); wa=a.copy()
    for s in (2,6,16,40,90):
        b=np.stack([G(o[...,k],s) for k in range(3)],-1); wb=G(a,s); m=(wa<.02); acc[m]=(b/np.maximum(wb,1e-5)[...,None])[m]*(wb[m]>1e-4)[...,None]; wa=np.where(m,(wb>1e-4)*1.0,wa)
    base=rgb.copy(); lo=a<.6; base[lo]=np.where(a[lo][...,None]>.02,rgb[lo],acc[lo]); return np.clip(base,0,1)
a=im[...,3]; c=dil(im[...,:3],a); n=dil(nr[...,:3],a)
Image.fromarray((np.dstack([c,a])*255).astype(np.uint8)).save(P+'twig.webp',quality=82,method=6,alpha_quality=80,exact=True); Image.fromarray((n*255).astype(np.uint8)).save(P+'twig_nrm.webp',quality=78,method=6)
shutil.copy(B+'fire.webp',P+'fire.webp'); shutil.copy(B+'tree.json',P+'tree.json'); shutil.copy(B+'points.json',P+'points.json')
print(r,{f:os.path.getsize(P+f)//1024 for f in sorted(os.listdir(P))},'total',sum(os.path.getsize(P+f) for f in os.listdir(P))//1024)
