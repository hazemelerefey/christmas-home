import numpy as np
from scipy.ndimage import gaussian_filter as G, zoom, map_coordinates as mc
from PIL import Image
O='/home/user/xmas/build/'
rng=np.random.default_rng(1)
def nz(n,s,seed=0):  # tileable gaussian noise normalised
    q=np.random.default_rng(seed).normal(size=(n,n)); q=G(q,s,mode='wrap'); q-=q.mean(); return q/q.std()
def fbm(n,s0,oct=5,seed=0,gain=.55):
    r=0;a=1
    for i in range(oct): r=r+a*nz(n,s0/2**i,seed+i*13); a*=gain
    return r/r.std()
def warp(im,dx,dy):
    n=im.shape[0]; y,x=np.mgrid[0:n,0:n].astype(float); return mc(im,[(y+dy)%n,(x+dx)%n],order=1,mode='grid-wrap')
def normal(h,s):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s
    n=np.stack([-dx,dy,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return n*.5+.5
def lin(h): h=h.lstrip('#'); c=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)]); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def save(n,a,srgb=True,q=90):
    a=np.clip(a,0,1)
    if srgb: a=np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
    Image.fromarray((a*255+.5).astype(np.uint8)).save(O+n+'.png')
def mix(a,b,t): t=np.clip(t,0,1)[...,None]; return a*(1-t)+b*t
# ---------- floor: oak boards 1.6 m tile, 8 boards wide (0.2 m)
n=1024; NB=10; bw=n/NB; y,x=np.mgrid[0:n,0:n]
bi=(x//bw).astype(int); alb=np.zeros((n,n,3)); hgt=np.zeros((n,n)); rgh=np.zeros((n,n))
long1=G(np.random.default_rng(3).normal(size=(n,n)),(60,1.1),mode='wrap'); long1/=long1.std()
long2=G(np.random.default_rng(4).normal(size=(n,n)),(26,3.2),mode='wrap'); long2/=long2.std()
wx=nz(n,38,5)*7; fine=G(np.random.default_rng(6).normal(size=(n,n)),(9,.6),mode='wrap'); fine/=fine.std()
ends=[]
c1,c2,c3=lin('#a8713f'),lin('#6e4222'),lin('#c08a52')
for b in range(NB):
    m=bi==b; offs=rng.integers(0,n); cut=sorted(((offs+np.array([0,n*rng.uniform(.38,.62)]))%n).astype(int))
    seg=((y>=cut[0])&(y<cut[1])).astype(int)
    for s in (0,1):
        mm=m&(seg==s); sx,sy=rng.integers(0,n,2)
        cx=rng.uniform(.2,.8)*bw; u=(x-b*bw-cx); g=np.roll(np.roll(long1,sy,0),sx,1); g2=np.roll(np.roll(long2,sx,0),sy,1); w=np.roll(wx,sy,0)
        rings=np.sin((np.abs(u+w)*.33+((y-n*rng.random())/n*3)**2*2.2+g2*.6)*1.35)
        t=.42+.17*rings+.13*g+.10*g2; tone=rng.uniform(.74,1.14); hue=rng.uniform(-.05,.05)
        col=mix(mix(np.broadcast_to(c1,(n,n,3)),c2,t),c3,(.45-t)*1.2)*tone*np.array([1+hue,1,1-hue])
        alb[mm]=col[mm]; hgt[mm]=(.10*g+.05*rings+.08*np.roll(fine,sx,1))[mm]; rgh[mm]=(.40+.07*t+.03*g)[mm]
    for c in cut:
        d=np.minimum(np.abs(y-c),n-np.abs(y-c)); k=np.exp(-(d/1.6)**2)*m; alb*=(1-.75*k)[...,None]; hgt-=k*3.2
e=np.minimum(x%bw,bw-x%bw); k=np.exp(-(e/1.7)**2); alb*=(1-.72*k)[...,None]; hgt-=k*3.2
alb*=(1+.05*fine)[...,None]; pores=(fine>1.9); alb[pores]*=.72
save('floor_col',alb); Image.fromarray((normal(G(hgt,.5,mode='wrap'),.55)*255).astype(np.uint8)).save(O+'floor_nrm.png')
save('floor_rgh',np.repeat((rgh+.10*np.clip(fbm(n,60,4,9),-1,1)*.5)[...,None],3,-1),False)
# ---------- limestone / marble 512 (1.2 m)
n=512; f=fbm(n,48,6,20); w1=fbm(n,40,4,31)*26; w2=fbm(n,40,4,41)*26
v=warp(nz(n,20,50),w1,w2); vein=np.exp(-(np.abs(v)/.10)**1.1)*np.clip(nz(n,60,51)*.6+.45,0,1)
st=mix(np.broadcast_to(lin('#e4d6bd'),(n,n,3)),lin('#cdb794'),.35+.22*f); st=mix(st,lin('#a98a63'),vein*.42); st*=(1+.03*nz(n,.8,60))[...,None]
save('stone_col',st)
# ---------- soot brick 512: 1.0 m x 1.0 m, rows .0833 m, bricks .25
rows=12; cols=4; y,x=np.mgrid[0:n,0:n]; ry=(y*rows//n); xo=(x+(ry%2)*n//cols//2)%n; cx=xo*cols//n
fy=(y*rows/n)%1; fx=(xo*cols/n)%1; ed=np.minimum(np.minimum(fy,1-fy)*n/rows,np.minimum(fx,1-fx)*n/cols)+nz(n,3,70)*.7
br=np.clip((ed-1.6)/2.6,0,1); rid=np.random.default_rng(8).uniform(0,1,(rows,cols)); rr=rid[ry,cx]
bc=mix(mix(np.broadcast_to(lin('#8a4a30'),(n,n,3)),lin('#5f3526'),rr),lin('#a5673f'),np.clip(rr*3-2.2,0,1)); bc*=(1+.16*fbm(n,14,5,71))[...,None]
bb=mix(np.broadcast_to(lin('#8f8375'),(n,n,3))*(1+.1*nz(n,1,72))[...,None],bc,br); save('brick_col',bb)
Image.fromarray((normal(br*3.2+.35*fbm(n,6,4,73),.9)*255).astype(np.uint8)).save(O+'brick_nrm.png')
# ---------- knit 512 : stitches (V) 24 columns
c=20; rws=26; y,x=np.mgrid[0:n,0:n]/n; ux=(x*c)%1; hx=np.abs(ux-.5)*2; yy=(y*rws+ (hx)*.75)%1
st=np.sqrt(np.clip(1-((hx-.5)/.52)**2,0,1))*np.sqrt(np.clip(1-((yy-.5)/.56)**2,0,1)); fib=G(np.random.default_rng(9).normal(size=(n,n)),(2.4,.7),mode='wrap'); fib/=fib.std()
k=st*(1+.05*fib); save('knit_col',np.repeat((.34+.66*st**.7)[...,None]*(1+.06*fib[...,None]),3,-1))
Image.fromarray((normal(k*5+.25*fib,.8)*255).astype(np.uint8)).save(O+'knit_nrm.png')
# ---------- bark 512
b1=G(np.random.default_rng(12).normal(size=(n,n)),(16,2.6),mode='wrap');b1/=b1.std(); b2=G(np.random.default_rng(13).normal(size=(n,n)),(5,1.3),mode='wrap');b2/=b2.std()
h=np.abs(warp(b1,nz(n,18,80)*8,nz(n,18,81)*8)); ridge=np.clip(h*.8,0,1); bk=mix(np.broadcast_to(lin('#2c1c12'),(n,n,3)),lin('#8b6b4c'),ridge*.8+.12*b2); bk=mix(bk,lin('#a59a86'),np.clip(nz(n,14,82)-1.1,0,1)*.7)
save('bark_col',bk); Image.fromarray((normal(ridge*4+.5*b2,.8)*255).astype(np.uint8)).save(O+'bark_nrm.png')
# ---------- grunge 256: R mottling, G roughness variation, B fine
n=256; gg=np.stack([.5+.13*fbm(n,30,5,90),.5+.16*fbm(n,14,5,95),.5+.17*nz(n,.8,99)],-1); save('grunge',gg,False)
# snow normal
n=512; s=fbm(n,40,6,120)*2.6+.5*nz(n,1,121); Image.fromarray((normal(s,.35)*255).astype(np.uint8)).save(O+'snow_nrm.png')
im=[Image.open(O+f+'.png').resize((340,340)).convert('RGB') for f in('floor_col','floor_nrm','stone_col','brick_col','knit_col','bark_col')]; S=Image.new('RGB',(1020,680))
for i,m in enumerate(im): S.paste(m,(i%3*340,i//3*340))
S.save(O+'tex_sheet.jpg')
