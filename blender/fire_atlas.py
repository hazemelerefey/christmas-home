import numpy as np
from PIL import Image
a=np.load('/home/user/xmas/build/fire_frames.npy'); print(a.shape)
N=64;X=10;s=len(a)-N; f=[]
for i in range(N):
    j=s+i; k=i-(N-X)
    f.append(a[j] if k<0 else a[j]*(1-(k+1)/(X+1))+a[s-X+k]*((k+1)/(X+1)))
f=np.array(f); print(f.shape,f.max())
# crop: solver box 132 x 160 -> tile 224(w)x256(h) (same aspect ~ .825 -> .875)
W,H=240,256; atlas=np.zeros((8*H,8*W),np.float32)
for i in range(N):
    q=f[i]; q=q*np.clip(np.minimum(np.arange(q.shape[1]),np.arange(q.shape[1])[::-1])/6,0,1)[None]
    im=np.asarray(Image.fromarray(q).resize((W-4,H-4),Image.BICUBIC)); r,c=divmod(i,8); atlas[r*H+2:(r+1)*H-2,c*W+2:(c+1)*W-2]=im
v=np.sqrt(np.clip(atlas/1.7,0,1)); im=Image.fromarray((v*255).astype(np.uint8)).resize((1536,2048),Image.LANCZOS); im.save('/home/user/xmas/build/fire.png'); im.save('/home/user/xmas/build/fire.webp',quality=72); im.convert('L').save('/home/user/xmas/build/fire.jpg',quality=80)
import os; print(os.path.getsize('/home/user/xmas/build/fire.webp')//1024,os.path.getsize('/home/user/xmas/build/fire.jpg')//1024)
