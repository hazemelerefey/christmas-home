# fir pictures -> one sheet, colours bled under the clear parts so edges stay clean
import numpy as np, OpenEXR, os; from PIL import Image; from scipy.ndimage import distance_transform_edt as edt
B='/home/user/xmas/build/'; O='/home/user/xmas/web/public/a/'; R=1.0; S=[]
for i in range(4):
    c=np.maximum(0,list(OpenEXR.File(f'{B}card{i}.exr').parts[0].channels.values())[0].pixels.astype(np.float32)); a=np.clip(c[...,3],0,1); rgb=c[...,:3]/np.maximum(a,1e-3)[...,None]; k=edt(a<.35,return_distances=False,return_indices=True); rgb=rgb[k[0],k[1]]; S.append(np.concatenate([np.sqrt(np.clip(rgb/R,0,1)),a[...,None]],-1))
im=Image.fromarray((np.concatenate(S,1)*255+.5).astype(np.uint8),'RGBA'); print(im.size, [float(s[...,:3].max()) for s in S])
for n,s in(('',1),('s',.5)): q=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS); q.save(f'{O}firs{n}.webp',quality=80,method=6,alpha_quality=88,exact=True); print(os.path.getsize(f'{O}firs{n}.webp')//1024,'KB')
im.resize((1024,512)).save('/tmp/firs.png')
