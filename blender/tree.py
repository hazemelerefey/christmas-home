import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
import json
rng=np.random.default_rng(7)
H=2.36; R=.93; BASE=.30   # foliage from BASE to H, star above
def radius(z): # silhouette
    t=(z-BASE)/(H-BASE); 
    return R*(1-t)**.86*(.90+.10*math.sin(t*22))+.035
tiles=[(0,.5),(.5,.5),(0,0),(.5,0)]
V=[];FC=[];UV=[];AO=[];TIP=[];N=[]
def card(p,d,n,L,W,tile,ao,tip0,bend=.12,cup=.10):
    """p base, d dir, n up normal"""
    d=d/np.linalg.norm(d); n=n-d*np.dot(n,d); n/=np.linalg.norm(n); s=np.cross(d,n)
    u0,v0=tiles[tile]; o=len(V); nr,nc=4,3
    for i in range(nr):
        t=i/(nr-1)
        c=p+d*L*t+n*(-bend*L*t*t)
        for j in range(nc):
            x=(j/(nc-1)-.5)
            V.append(c+s*W*x-n*(cup*W*(abs(x)*2)**1.5)*(.4+t))
            UV.append((u0+(j/(nc-1))*.5*.985+.004,v0+t*.5*.985+.004)); AO.append(ao*(1-.25*(1-t))); TIP.append(min(1,tip0+t*(1-tip0)))
            nn=n*1.0+s*x*.55+d*.25; N.append(nn/np.linalg.norm(nn))
    for i in range(nr-1):
        for j in range(nc-1):
            a=o+i*nc+j; FC.append((a,a+1,a+nc+1,a+nc))
tips=[]; branchT=[]
z=BASE; k=0; ga=2.39996
levels=[]
while z<H-.05:
    r=radius(z); levels.append((z,r)); z+=.052+.052*(r/R)
cards=0
for li,(z,r) in enumerate(levels):
    nb=max(4,int(5+11.5*r/R))
    for b in range(nb):
        th=li*ga+b*2*math.pi/nb+rng.normal(0,.10); 
        rr=r*rng.uniform(.86,1.10); zz=z+rng.normal(0,.022)
        out=np.array([math.cos(th),math.sin(th),0]); up=np.array([0,0,1.])
        el=.55*(z-BASE)/(H-BASE)-.12+rng.normal(0,.05)   # upper branches reach up, lower droop
        p0=np.array([0,0,zz+ (0.10-.25*el)*rr*.6]); 
        end=out*rr+np.array([0,0,zz+el*rr*.45-.05])
        mid=(p0+end)/2+up*(.05*rr)
        def P(t): return p0*(1-t)**2+mid*2*t*(1-t)+end*t*t
        def D(t): q=2*(1-t)*(mid-p0)+2*t*(end-mid); return q/np.linalg.norm(q)
        if rr>.18: branchT.append([P(t).tolist() for t in np.linspace(0,.92,4)]+[.011*rr/R+.003])
        side=np.cross(out,up)
        n=max(1,int(round(rr/.118)))
        for i in range(n):
            t=(i+.75)/(n+.25)
            if rr*t<.17 and rr>.35: continue
            q=P(t); d=D(t); ao=.30+.70*min(1,(np.linalg.norm(q[:2])/max(r,.05))**1.6)
            for sg in (-1,1):
                a=rng.uniform(.55,.95); dd=d*math.cos(a)+side*sg*math.sin(a)+up*rng.normal(-.04,.10)
                L=.20*rng.uniform(.8,1.12)*(1 if rr>.3 else .72); nn=up+side*rng.normal(0,.28)+out*rng.normal(.1,.2)
                card(q-dd*.02,dd,nn,L*1.06,L*.98,int(rng.integers(4)),ao*rng.uniform(.85,1),.25+.5*t); cards+=1
        # terminal spray
        L=.22*rng.uniform(.85,1.1)*(1 if rr>.25 else .7); d=D(.98)
        e0=P(.90 if rr>.3 else .55)
        card(e0,d+up*rng.normal(.02,.08),up+side*rng.normal(0,.22),L,L*1.02,int(rng.integers(4)),1.0,.6); cards+=1
        if rng.random()<.60: # vertical-ish filler, gives volume from the side
            card(e0-d*.05,d+up*rng.uniform(-.55,-.15),side*rng.choice([-1,1])+up*.35,L*.9,L*.85,int(rng.integers(4)),.72,.45); cards+=1
        tips.append((e0+d*L*.70).tolist()+[rr])
# leader on top
for i in range(9):
    a=i*2.4; zt=H-.16+.018*i; card(np.array([0,0,zt]),np.array([math.cos(a)*.55,math.sin(a)*.55,1.0]),np.array([math.cos(a),math.sin(a),.2]),.13,.115,i%4,1,.6,bend=-.05)
print('cards',cards,'verts',len(V),'tris',len(FC)*2)
V=np.array(V);N=np.array(N);AO=np.array(AO);TIP=np.array(TIP)
# volume normal blend: outward from the axis and up
rad=V.copy(); rad[:,2]=0; rl=np.linalg.norm(rad,axis=1,keepdims=True)+1e-6
vol=rad/rl*.8+np.array([0,0,.55]); vol/=np.linalg.norm(vol,axis=1,keepdims=True)
flip=np.sign((N*vol).sum(1,keepdims=True)); flip[flip==0]=1; 
NN=N*flip*.55+vol*.75; NN/=np.linalg.norm(NN,axis=1,keepdims=True)
# extra AO by height (under-skirt) 
AO=AO*np.clip(.62+.38*((V[:,2]-BASE)/.45),.62,1)
# bulbs on a helix, pulled just inside the tips
bulbs=[]; NB=264; turns=11
def surf(th,z,k=1.0): r=radius(z)*k; return [r*math.cos(th),r*math.sin(th),z]
zs=np.linspace(0,1,4000); rs=np.array([radius(BASE+.05+(H-.12-BASE-.05)*q) for q in zs])
# arc-length parametrised helix
th=np.cumsum(np.r_[0,np.full(3999,2*math.pi*turns/3999)]); zz=BASE+.05+(H-.12-BASE-.05)*(zs**.88)
rs=np.array([radius(q) for q in zz])
pts=np.c_[rs*np.cos(th),rs*np.sin(th),zz]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
wire=[]
for i in range(NB):
    q=(i+.5)/NB*s[-1]; j=np.searchsorted(s,q); t=th[j]+rng.normal(0,.05); zc=zz[j]+rng.normal(0,.03)
    p=surf(t,min(max(zc,BASE-.02),H-.06),rng.uniform(.90,1.02)); bulbs.append(p)
for i in range(NB*3):
    q=(i)/(NB*3)*s[-1]; j=min(3999,np.searchsorted(s,q)); f=.90+.05*math.sin(i*2.1); wire.append((rs[j]*f*math.cos(th[j]),rs[j]*f*math.sin(th[j]),zz[j]-.012+.012*math.cos(i*2.09)))
B=np.array(bulbs)
glow=np.zeros((len(V),4),np.float32)
for i,b in enumerate(B):
    d2=((V-b)**2).sum(1); dn=(b-V); dl=np.sqrt(d2)+1e-6
    f=np.clip(.55+.45*(NN*(dn/dl[:,None])).sum(1),0,1)
    glow[:,i%4]+=f*.0022/(d2+.0024)*np.exp(-d2/.035)
glow=np.clip(glow,0,1.0)
print('glow',glow.max(),glow.mean())
# ornament slots by farthest point sampling over tips
T=np.array(tips); T=T[T[:,2]<H-.22]; 
P=T[:,:3].copy(); P[:,:2]*= (1.0); 
order=[int(np.argmin(P[:,2]+np.abs(P[:,0]-.5)))]; dist=np.linalg.norm(P-P[order[0]],axis=1)
wgt=np.where(P[:,1]>.35,.8,1.0)  # few at the back
while len(order)<150:
    j=int(np.argmax(dist*wgt)); order.append(j); dist=np.minimum(dist,np.linalg.norm(P-P[j],axis=1))
slots=[[round(float(a),4) for a in P[j]]+[round(float(T[j,3]),3)] for j in order]
def g(p): return [round(p[0],4),round(p[2],4),round(-p[1],4)]
json.dump({'bulbs':[g(b) for b in bulbs],'slots':[g(s[:3])+[s[3]] for s in slots],'H':H,'BASE':BASE,'R':R},open(OUT+'/tree.json','w'))
np.savez(OUT+'/tree_np.npz',V=V,F=np.array(FC),UV=np.array(UV),N=NN,AO=AO,TIP=TIP,G=glow,W=np.array(wire))
json.dump(branchT,open(OUT+'/branches.json','w'))
