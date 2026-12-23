# small 3D fire solver (periodic spectral projection, MacCormack advection) -> flipbook
import numpy as np, scipy.fft as F, numba as nb, time, sys
from PIL import Image
NX,NY,NZ=132,44,160
FR=int(sys.argv[1]) if len(sys.argv)>1 else 40; WARM=45; SUB=2
rng=np.random.default_rng(4)
@nb.njit(parallel=True,fastmath=True,cache=True)
def samp(f,px,py,pz,out,mn,mx,lim):
    nx,ny,nz=f.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                x=px[i,j,k];y=py[i,j,k];z=pz[i,j,k]
                x0=int(np.floor(x));y0=int(np.floor(y));z0=int(np.floor(z)); a=x-x0;b=y-y0;c=z-z0
                i0=x0%nx;i1=(x0+1)%nx;j0=y0%ny;j1=(y0+1)%ny;k0=z0%nz;k1=(z0+1)%nz
                v=(f[i0,j0,k0],f[i1,j0,k0],f[i0,j1,k0],f[i1,j1,k0],f[i0,j0,k1],f[i1,j0,k1],f[i0,j1,k1],f[i1,j1,k1])
                out[i,j,k]=((v[0]*(1-a)+v[1]*a)*(1-b)+(v[2]*(1-a)+v[3]*a)*b)*(1-c)+((v[4]*(1-a)+v[5]*a)*(1-b)+(v[6]*(1-a)+v[7]*a)*b)*c
                if lim:
                    mn[i,j,k]=min(v); mx[i,j,k]=max(v)
I,J,K=np.meshgrid(np.arange(NX),np.arange(NY),np.arange(NZ),indexing='ij'); I=I.astype(np.float32);J=J.astype(np.float32);K=K.astype(np.float32)
z32=lambda:np.zeros((NX,NY,NZ),np.float32)
t1,t2,mn,mx,d0,d1=[z32() for _ in range(6)]
def adv(f,u,v,w,dt,mac=True):
    bx,by,bz=I-dt*u,J-dt*v,K-dt*w
    samp(f,bx,by,bz,t1,mn,mx,True)
    if not mac: return t1.copy()
    samp(t1,I+dt*u,J+dt*v,K+dt*w,t2,d0,d1,False)
    return np.clip(t1+.5*(f-t2),mn,mx)
kx=np.fft.fftfreq(NX)[:,None,None]*2*np.pi;ky=np.fft.fftfreq(NY)[None,:,None]*2*np.pi;kz=np.fft.rfftfreq(NZ)[None,None,:]*2*np.pi
k2=kx**2+ky**2+kz**2; k2[0,0,0]=1
def project(u,v,w):
    U,V,W=[F.rfftn(q,workers=3) for q in (u,v,w)]
    D=(kx*U+ky*V+kz*W)/k2; U-=kx*D;V-=ky*D;W-=kz*D
    return [F.irfftn(q,s=u.shape,workers=3).astype(np.float32) for q in (U,V,W)]
def grad(f): return [ (np.roll(f,-1,a)-np.roll(f,1,a))*.5 for a in (0,1,2)]
u,v,w,r=z32(),z32(),z32(),z32()
damp=np.ones((NX,NY,NZ),np.float32); zz=K/NZ
damp*=1-np.clip((zz-.86)/.14,0,1)*.5; 
ex=np.minimum(I,NX-1-I); damp*=np.clip(ex/6,0,1)*.2+.8; ey=np.minimum(J,NY-1-J); damp*=np.clip(ey/4,0,1)*.2+.8
src=[(.24,.5,.075,.10,.8),(.40,.42,.10,.12,1.),(.56,.55,.10,.12,1.05),(.72,.5,.08,.09,.85),(.48,.6,.14,.08,1.0)]
ph=rng.uniform(0,6.28,(len(src),4)); fq=rng.uniform(.05,.21,(len(src),4))
def noisefield(seed):
    q=np.random.default_rng(seed).normal(size=(NX//4,NY//4+1,NZ//5)).astype(np.float32)
    from scipy.ndimage import zoom
    return zoom(q,(4,NY/(NY//4+1),5),order=1)[:NX,:NY,:NZ]
n1=[noisefield(s) for s in (1,2,3)]
frames=[]; t0=time.time(); dt=.5
for fr in range(WARM+FR):
    for s in range(SUB):
        t=fr+s/SUB
        S=z32()
        for i,(x,y,z,rad,a) in enumerate(src):
            fl=.72+.28*np.sin(fq[i,0]*t*2+ph[i,0])*np.sin(fq[i,1]*t+ph[i,1])+.2*np.sin(fq[i,2]*3.1*t+ph[i,2])
            cx=(x+.022*np.sin(fq[i,3]*t+ph[i,3]))*NX
            q=((I-cx)/(rad*NX*1.0))**2+((J-y*NY)/(rad*NX*.62))**2+((K-z*NZ)/(rad*NX*.26))**2
            S=np.maximum(S,np.clip((1.25-q)*1.6,0,1)*a*fl)
        nz=np.roll(n1[0],int(t*2.3),2)
        S*=np.clip(.45+.75*nz,0,1.25)
        r=np.maximum(r,S)
        # forces
        w+=dt*(.46*np.clip(r,0,1.3)**1.0); 
        tb=.085*np.clip(r*2,0,1)
        u+=dt*tb*np.roll(n1[1],int(t*3.1),2); v+=dt*tb*np.roll(n1[2],int(t*2.7),2)
        # pull to the middle (entrainment)
        u-=dt*.004*(I/NX-.48)*2*np.clip(zz*2,0,1)*np.clip(r*3,0,1)*6
        # vorticity confinement
        du,dv,dw=grad(u),grad(v),grad(w)
        ox,oy,oz=dw[1]-dv[2],du[2]-dw[0],dv[0]-du[1]; m=np.sqrt(ox*ox+oy*oy+oz*oz)+1e-5
        g=grad(m); gl=np.sqrt(g[0]**2+g[1]**2+g[2]**2)+1e-4; gx,gy,gz=[q/gl for q in g]
        e=.12*dt; u+=e*(gy*oz-gz*oy);v+=e*(gz*ox-gx*oz);w+=e*(gx*oy-gy*ox)
        u*=damp;v*=damp;w*=damp
        u,v,w=project(u,v,w)
        nu,nv,nw=adv(u,u,v,w,dt),adv(v,u,v,w,dt),adv(w,u,v,w,dt)
        r=adv(r,u,v,w,dt); u,v,w=nu,nv,nw
        r=np.maximum(0,r-dt*(.0075+.004*zz+.013*(1-np.clip(r*2,0,1)))) # cool
        r*=np.where(zz>.95,.6,1); u*=.997;v*=.997;w*=.997
    if fr>=WARM:
        # sheet-like emission: peak at mid reaction values
        em=np.clip(r-.10,0,None); sh=em*np.exp(-((r-.42)/.34)**2)*1.0+np.clip(r-.75,0,None)*.12
        sh*=np.clip(zz*9-.15,.25,1); im=sh.sum(1)/NY*7.5
        frames.append(im.T[::-1].astype(np.float32))
    if fr%20==0: print(fr,round(time.time()-t0,1),'w',float(w.max()),'r',float(r.max()),flush=True)
np.save('/home/user/xmas/build/fire_frames.npy',np.array(frames))
a=np.array(frames); print(a.shape,a.max(),np.percentile(a,[50,90,99]))
idx=np.linspace(0,len(a)-1,8).astype(int)
row=np.concatenate([a[i] for i in idx[:8]],1); 
def ramp(x):
    x=np.clip(x,0,None); R=1-np.exp(-x*3.2);G=1-np.exp(-x**1.6*1.5);B=1-np.exp(-x**2.6*.5); return np.stack([R,G,B],-1)
Image.fromarray((np.clip(ramp(row),0,1)**(1/2.2)*255).astype(np.uint8)).save('/home/user/xmas/build/fire_test.png')
