# ground seen from above -> one encoded picture (square root of light / 1.2)
import sys, numpy as np, OpenEXR, os; from PIL import Image
f=OpenEXR.File(sys.argv[1]); p=f.parts[0].channels; k=[c for c in p if p[c].pixels.ndim==3]; a=p[k[0]].pixels.astype(np.float32) if k else np.stack([p[c].pixels for c in 'RGB'],-1).astype(np.float32)
c=np.maximum(0,a[...,:3]); print(c.shape,np.percentile(c.mean(-1),[1,25,50,75,99,99.9]).round(3)); e=np.sqrt(np.clip(c/1.2,0,1)); im=Image.fromarray((e*255+np.random.RandomState(1).rand(*e.shape)).clip(0,255).astype(np.uint8)); O=sys.argv[2]
if O.endswith('.jpg'): im.save(O,quality=90)
else:
    for n,s,q in(('',1,86),('m',.75,86),('s',.5,86)): g=im if s==1 else im.resize((int(im.width*s),)*2,Image.LANCZOS); g.save(f'{O}{n}.webp',quality=q,method=6); print(n,g.size,os.path.getsize(f'{O}{n}.webp')//1024,'KB')
