import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
import pickle
from glb import arrays,cat,GLB,yup
random.seed(9); np.random.seed(9)
sc=reset(); fj=json.load(open(OUT+'/flames.json'))
D=[]; EM=[]   # dressed-room props (vertex colour), emissive bits
BR='#2b2118'; GO='#c08f43'; WAX='#f3e6c8'
def tint(o,v=1.0):
    p=o.data.attributes['_PBR']; 
    for q in p.data: q.vector=(q.vector[0],q.vector[1],v)
    return o
def xf(obs,M):
    for o in obs: o.data.transform(M); 
    return obs
def candle(c,r,h,L=D,seg=12): L.append(lathe('cn',[(0,0),(r*.98,0),(r,.004),(r,h-.006),(r*.93,h),(r*.55,h-.004),(0,h-.007)],seg,c,WAX,.45)); L.append(tube('wk',[(c[0],c[1],c[2]+h-.008),(c[0]+.001,c[1],c[2]+h+.010)],.0014,4,'#1a120c',.9))
# ---- sconces (built at origin, wall normal -y)
def sconce():
    L=[]; 
    L.append(lathe('pl',[(0,0),(.052,0),(.056,.006),(.045,.012),(.040,.020),(.020,.026),(.014,.034),(0,.036)],20,(0,0,0),BR,.38,.9)); L[-1].data.transform(Matrix.Rotation(math.pi/2,4,'X')@Matrix.Diagonal((.82,1.9,1,1)))
    for s in (-1,1):
        pts=bez((0,-.03,-.03),(s*.03,-.09,-.13),(s*.12,-.13,-.10),(s*.105,-.115,.055),14); L.append(tube('arm',pts,lambda t:.0085-.002*t,7,BR,.38,.9))
        cu=[(s*(.03+.030*math.cos(a)*(1-a/9)),-.055,-.075+.030*math.sin(a)*(1-a/9)) for a in np.linspace(0,6.5,16)]; L.append(tube('cu',cu,.005,6,BR,.38,.9))
    pts=bez((0,-.03,.02),(0,-.10,.0),(0,-.17,.03),(0,-.150,.115),12); L.append(tube('arm',pts,.0075,7,BR,.38,.9))
    L.append(tube('tail',bez((0,-.02,-.05),(0,-.05,-.12),(.0,-.02,-.17),(0,-.035,-.21),10),lambda t:.008*(1-.7*t),6,BR,.38,.9)); L.append(sphere('ba',(0,-.035,-.215),.011,10,7,BR,.35,.9))
    for (s,o,z) in fj['arms']:
        c=(s,-o,z-.105); L.append(lathe('cup',[(0,0),(.010,.0),(.013,.010),(.034,.016),(.037,.022),(.030,.020),(.015,.022),(.015,.034),(0,.034)],16,c,BR,.35,.9)); candle((s,-o,z-.085),.0105,.098,L,10)
    return L
for (p,n) in fj['sconces']:
    a=math.atan2(n[1],n[0])+math.pi/2; D+=xf(sconce(),Matrix.Translation(p)@Matrix.Rotation(a,4,'Z'))
# ---- mantel
SH=1.26; cb=(.26,2.14,SH)
D.append(lathe('cb',[(0,0),(.062,0),(.064,.008),(.050,.016),(.022,.026),(.012,.05),(.018,.065),(.012,.08),(.009,.17),(.016,.185),(.010,.20),(.009,.27),(0,.272)],20,cb,BR,.34,.9))
for s in (-1,1): D.append(tube('ca',bez((cb[0],cb[1],SH+.185),(cb[0]+s*.05,cb[1],SH+.13),(cb[0]+s*.12,cb[1],SH+.14),(cb[0]+s*.10,cb[1],SH+.215),12),.0065,7,BR,.34,.9))
for x,z in ((-.10,.335),(.10,.335),(0,.40)):
    D.append(lathe('cup',[(0,0),(.030,.006),(.034,.012),(.014,.012),(.014,.028),(0,.028)],16,(cb[0]+x,cb[1],SH+z-.135),BR,.34,.9)); candle((cb[0]+x,cb[1],SH+z-.120),.0105,.098)
for (x,y,h,r) in ((.60,2.12,.142,.030),(.70,2.17,.192,.033),(.795,2.11,.112,.028)):
    candle((x,y,SH+.008),r,h,D,18); D.append(lathe('sa',[(0,0),(r+.012,0),(r+.016,.006),(r+.010,.009),(0,.008)],20,(x,y,SH),GO,.3,1))
for (x,y,z) in fj['tea']:
    zb=.14; D.append(lathe('tl',[(0,.002),(.033,.002),(.037,.010),(.039,.05),(.037,.052),(.035,.05),(.033,.012),(0,.010)],20,(x,y,zb),'#d9a55c',.12,.35)); candle((x,y,zb+.010),.028,.028,D,14)
# porcelain reindeer + sleigh by voxel union
def deer():
    L=[]; e=lambda c,r,s=(1,1,1):L.append(sphere('d',c,r,14,10,None,scale=s))
    e((0,0,.112),.030,(1.62,.80,.92)); e((.034,0,.118),.026,(1,.85,1.1)); e((-.036,0,.114),.027,(1,.9,1))
    L.append(tube('n',[(.045,0,.125),(.062,0,.150),(.074,0,.178)],lambda t:.0165-.006*t,9)); e((.082,0,.184),.0135,(1.35,.85,.95)); e((.099,0,.179),.0075)
    for s in (-1,1): L.append(tube('e',[(.074,s*.008,.192),(.066,s*.022,.199)],lambda t:.005*(1-.5*t),6))
    for (x,s,b,f) in ((.046,1,.02,.030),(.040,-1,.028,-.012),(-.042,1,-.022,-.006),(-.046,-1,-.03,-.04)):
        L.append(tube('l',[(x,s*.012,.105),(x+b*.35,s*.013,.060),(x+f*.55,s*.013,.028),(x+f*.7,s*.013,0)],lambda t:.0115-.0068*t,8))
    L.append(tube('t',[(-.062,0,.125),(-.076,0,.134)],.006,6))
    for s in (-1,1):
        m=[(.076,s*.006,.194),(.066,s*.020,.222),(.056,s*.034,.246),(.066,s*.040,.272)]; L.append(tube('a',m,lambda t:.0042-.0014*t,6))
        L.append(tube('a2',[(.064,s*.024,.228),(.084,s*.030,.250)],.0032,6)); L.append(tube('a3',[(.057,s*.034,.248),(.040,s*.044,.262)],.003,6))
    o=remesh_union(L,'deer',.0021,3,.10); paint(o,'#f3ebdc',.28); return o
d1=deer(); print('deer',tris(d1)); 
d2=d1.copy(); d2.data=d1.data.copy(); link(d2); d2.data.transform(Matrix.Rotation(.0,4,'Z'))
D+=xf([d1],Matrix.Translation((1.80,2.12,SH))@Matrix.Rotation(math.pi-.10,4,'Z')@Matrix.Scale(1.02,4)); D+=xf([d2],Matrix.Translation((1.62,2.16,SH))@Matrix.Rotation(math.pi+.12,4,'Z')@Matrix.Scale(.92,4))
def sleigh():
    L=[]; side=[(-.075,.045),(-.090,.085),(-.082,.125),(-.062,.128),(-.050,.085),(.0,.072),(.035,.088),(.060,.112),(.082,.110),(.086,.092),(.070,.055),(.045,.038),(-.05,.034)]
    vs=[(x,y,z) for y in (-.036,.036) for x,z in side]; n=len(side)
    fs=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]; o=mesh('sl',vs,fs,smooth=False); recalc(o); b=o.modifiers.new('b','BEVEL'); b.width=.004; b.segments=2; apply_mods(o); paint(o,'#a3222a',.3); smooth_angle(o,35); L.append(o)
    for s in (-1,1):
        L.append(tube('r',[(-.10,s*.030,.008),(-.04,s*.030,.004),(.05,s*.030,.004),(.095,s*.030,.014),(.112,s*.030,.038),(.102,s*.030,.056),(.088,s*.030,.050)],.0035,6,GO,.3,1))
        for x in (-.05,.04): L.append(tube('p',[(x,s*.030,.005),(x,s*.028,.040)],.0028,5,GO,.3,1))
    for (x,y,s,c) in ((-.03,.008,.040,'#c9a050'),(.012,-.010,.034,'#2f5a45'),(-.012,.0,.030,'#e8dcc6')): L.append(box('g',(x,y,.095+(.024 if c=='#e8dcc6' else 0)),(s,s,s),.002,1,c,.4))
    return L
D+=xf(sleigh(),Matrix.Translation((1.98,2.14,SH))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(1.05,4))
# little porcelain houses with lit windows
def house(c,w,dp,h,rh,col,rot):
    L=[];E=[]; L.append(box('h',(0,0,h/2),(w,dp,h),.002,1,col,.35)); 
    o=mesh('rf',[(-w*.58,-dp*.6,h*.96),(w*.58,-dp*.6,h*.96),(w*.58,dp*.6,h*.96),(-w*.58,dp*.6,h*.96),(0,-dp*.6,h+rh),(0,dp*.6,h+rh)],[(0,4,5,3),(1,2,5,4),(0,1,4),(2,3,5),(0,3,2,1)],smooth=False); recalc(o); b=o.modifiers.new('b','BEVEL'); b.width=.003;b.segments=2; apply_mods(o); paint(o,'#fbf6ec',.6); L.append(o)
    L.append(box('ch',(w*.24,0,h+rh*.75),(w*.13,w*.13,rh*.7),.001,1,col,.4))
    for x in (-.24,.24): E.append(box('w',(x*w,-dp/2,h*.62),(w*.20,.003,h*.26),0,1,'#ffb45a',.5))
    E.append(box('w',(0,-dp/2,h*.22),(w*.20,.003,h*.40),0,1,'#ff9a40',.5)); E.append(sphere('w',(0,-dp*.6,h+rh*.42),w*.075,8,6,'#ffb45a',.5))
    M=Matrix.Translation(c)@Matrix.Rotation(rot,4,'Z'); xf(L+E,M); D.extend(L); EM.extend(E)
house((1.02,2.18,SH),.095,.075,.095,.060,'#efe6d6',.05); house((1.14,2.13,SH),.075,.065,.070,.050,'#d9c7ab',-.12); house((1.29,2.18,SH),.085,.07,.120,.058,'#e6dccb',.02); house((.92,2.12,SH),.065,.06,.06,.045,'#cfd6cc',.2)
# ---- foliage cards for garland + wreaths (same twig atlas as the tree)
V=[];F=[];UV=[];AO=[];TP=[];N=[]; tiles=[(0,.5),(.5,.5),(0,0),(.5,0)]; rng=np.random.default_rng(3)
def card(p,d,n,L,W,ao,bend=.1):
    d=np.array(d,float);n=np.array(n,float);p=np.array(p,float); d/=np.linalg.norm(d); n=n-d*d.dot(n); n/=np.linalg.norm(n); s=np.cross(d,n); u0,v0=tiles[int(rng.integers(4))]; o=len(V)
    for i in range(3):
        t=i/2; c=p+d*L*t-n*bend*L*t*t
        for j in range(3):
            x=j/2-.5; V.append(c+s*W*x-n*.10*W*abs(x*2)); UV.append((u0+j/2*.492+.004,v0+t*.492+.004)); AO.append(ao*(.6+.4*t)); TP.append(.4+.6*t); q=n+s*x*.5+d*.2; N.append(q/np.linalg.norm(q))
    for i in range(2):
        for j in range(2): a=o+i*3+j; F.append((a,a+1,a+4)); F.append((a,a+4,a+3))
BULB=[]; BALL=[]
def garland(path,rad,dens,down=(0,-1,0)):
    P=[Vector(q) for q in path]; L=[0]
    for i in range(1,len(P)): L.append(L[-1]+(P[i]-P[i-1]).length)
    n=int(L[-1]*dens)
    for k in range(n):
        s=(k+.5)/n*L[-1]; i=max(1,int(np.searchsorted(L,s))); t=(s-L[i-1])/(L[i]-L[i-1]); q=P[i-1].lerp(P[i],t); T=np.array((P[i]-P[i-1]).normalized()); 
        a=rng.uniform(0,6.283); f=np.array(down,float); u=np.cross(T,f); u/=np.linalg.norm(u); r=f*math.cos(a)*1.0+u*math.sin(a)
        if r.dot(np.array((0,1.,0)))>.45: r=-r
        dd=T*rng.choice([-1,1])*rng.uniform(.6,1.2)+r; card(np.array(q)-dd*.03,dd,np.cross(dd,T)+r*.9+f*.4,rad*rng.uniform(1.0,1.45),rad*rng.uniform(1.0,1.4),.9)
def cat3(a,b,sag,n=14): a,b=Vector(a),Vector(b); return [tuple(a.lerp(b,i/(n-1))+Vector((0,-.02*math.sin(math.pi*i/(n-1)),-sag*4*(i/(n-1))*(1-i/(n-1))))) for i in range(n)]
gy=1.955; x0,xm,x1=.0,1.05,2.10; zt=1.235
g1=cat3((x0,gy,zt),(xm,gy,zt),.155); g2=cat3((xm,gy,zt),(x1,gy,zt),.155)
dl=[(x0-.01,gy,zt),(x0-.03,gy-.005,1.12),(x0-.02,gy,.98),(x0-.0,gy+.01,.86)]; dr=[(x1+.01,gy,zt),(x1+.03,gy-.005,1.12),(x1+.02,gy,.98),(x1,gy+.01,.86)]
for g in (g1,g2): garland(g,.125,92)
for g in (dl,dr): garland(g,.120,82)
for g,n in ((g1,11),(g2,11),(dl,4),(dr,4)):
    P=[Vector(q) for q in g]
    for k in range(n):
        t=(k+.5)/n*(len(P)-1); i=int(t); q=P[i].lerp(P[min(i+1,len(P)-1)],t-i); BULB.append((q.x+rng.uniform(-.03,.03),q.y-.055-rng.uniform(0,.02),q.z+rng.uniform(-.045,.045)))
        if k%2==0: BALL.append((q.x+rng.uniform(-.02,.02),q.y-.06,q.z-.055+rng.uniform(-.03,.02),rng.uniform(.021,.029),['#b3202a','#c99a45','#b3202a','#d8b46a'][k%4]))
def wreath(c,R,ny,n,z=1):
    for k in range(n):
        a=k/n*6.283+rng.normal(0,.05); rr=R*(1+rng.normal(0,.10)); T=np.array((-math.sin(a),0,math.cos(a))); O=np.array((math.cos(a),0,math.sin(a))); f=np.array((0,-ny,0.)); side=rng.uniform(-1,1)
        dd=T*rng.uniform(.6,1.1)+O*side*.95+f*rng.uniform(.05,.55); card(np.array(c)+O*rr+f*.02,dd,f+O*side*.3+rng.normal(0,.12,3),R*.42*rng.uniform(.85,1.2),R*.42*rng.uniform(.85,1.2),.92)
    for k in range(18):
        a=k/18*6.283+.12; rr=R*(1+.17*math.sin(k*2.4)); 
        if k%18 in (13,): continue
        BALL.append((c[0]+rr*math.cos(a),c[1]-ny*.075,c[2]+rr*math.sin(a),[.030,.022,.026][k%3]*R/.30,['#b3202a','#d0a04a','#b3202a','#e0bd74','#8f1720'][k%5]))
    for k in range(20): a=k/20*6.283; rr=R*(1+.20*math.cos(k*3.7)); BULB.append((c[0]+rr*math.cos(a),c[1]-ny*.082,c[2]+rr*math.sin(a)))
WC=(1.05,2.33,2.12); wreath(WC,.29,1,150)
nR=len(V),len(F)
# bows
def ribbon(path,w,n0,col=None,thick=.0,rough=.42,wf=lambda t:1,crease=.12):
    """flat band following path, n0 = initial band 'width' axis"""
    P=[np.array(p,float) for p in path]; n=len(P); vs=[];fs=[]; W=np.array(n0,float); W/=np.linalg.norm(W)
    for i in range(n):
        T=P[min(i+1,n-1)]-P[max(0,i-1)]; T/=np.linalg.norm(T); w0=W-T*W.dot(T); w0/=np.linalg.norm(w0); nn=np.cross(T,w0); t=i/(n-1)
        for u in (-1,-.45,0,.45,1): vs.append(P[i]+w0*u*w/2*wf(t)+nn*w*crease*(1-u*u)*(1+.3*math.sin(t*9+u*2)))
    for i in range(n-1):
        for j in range(4): a=i*5+j; fs.append((a,a+1,a+6,a+5))
    o=mesh('rb',vs,fs); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=max(.0012,w*.02); s.offset=0; apply_mods(o); 
    if col: paint(o,col,rough)
    return o
def bow(sz=1.0,col='#a3191f',tails=True,hang=1):
    L=[]
    for s in (-1,1):
        lp=[(0,0,0),(s*.05,-.018,.030),(s*.115,-.030,.052),(s*.155,-.022,.030),(s*.150,-.008,-.010),(s*.105,-.006,-.026),(s*.05,-.008,-.012),(0,0,0)]
        P=[Vector(p) for p in lp]; pts=[]
        for i in range(len(P)-1):
            for k in range(4):
                t=k/4; p0=P[max(i-1,0)];p1=P[i];p2=P[i+1];p3=P[min(i+2,len(P)-1)]; pts.append(tuple(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3)))
        pts.append(lp[-1]); L.append(ribbon(pts,.078*1.0,(0,1,.18*s),col,wf=lambda t:.42+.58*math.sin(math.pi*min(1,max(0,t)))**.6))
        if tails: L.append(ribbon(bez((s*.004,-.004,-.004),(s*.03,-.03,-.05),(s*.075,-.012,-.11),(s*.072*1.0,-.022,-.215*hang),10),.052,(1,-.15*s,.25*s),col,wf=lambda t:.5+.5*min(1,t*2.2)))
    L.append(box('kn',(0,-.014,.004),(.040,.036,.044),.012,3,col,.42))
    if sz!=1: xf(L,Matrix.Scale(sz,4))
    return L
D+=xf(bow(1.12),Matrix.Translation((WC[0]-.02,WC[1]-.085,WC[2]-.315)))
D+=xf(bow(.62),Matrix.Translation((x0,gy-.085,zt+.0))); D+=xf(bow(.62),Matrix.Translation((x1,gy-.085,zt+.0))); D+=xf(bow(.55),Matrix.Translation((xm,gy-.085,zt+.0)))
for (x,y,z,r,c) in BALL: D.append(sphere('bl',(x,y,z),r,14,9,c,.22 if c[1]!='d' else .2,.75 if c in('#d0a04a','#e0bd74','#c99a45','#d8b46a') else .25))
D.append(lathe('clk',[(0,.0),(.158,.0),(.160,.012),(.168,.020),(.176,.012),(.178,0)],40,(0,0,0),GO,.28,1)); D[-1].data.transform(Matrix.Translation((WC[0],WC[1]-.030,WC[2]))@Matrix.Rotation(math.pi/2,4,'X'))
print('dressing tris',sum(tris(o) for o in D),'foliage',len(F),'balls',len(BALL),'bulbs',len(BULB))
pickle.dump(dict(D=cat([arrays(ensure_uv(o)) for o in D]),E=cat([arrays(ensure_uv(o)) for o in EM]),fol=dict(P=np.array(V),N=np.array(N),UV=np.array(UV),AO=np.array(AO),TIP=np.array(TP),T=np.array(F)),bulb=BULB,WC=WC),open(OUT+'/dress.pkl','wb'))
# =============================================================== toppers / decorations (z up, sits at origin, ~unit size .16)
T={}
def tp(name,obs,scale=1.0): 
    if scale!=1: xf(obs,Matrix.Scale(scale,4))
    T[name]=obs
R0='#b3202a'
# bows lie flat on a lid: rotate so front (-y) -> up (+z)
lay=Matrix.Rotation(-math.pi/2,4,'X')
def bow_flat(tails):
    L=xf(bow(1,R0,tails),lay); 
    return [tint(o) for o in L]
tp('bow',bow_flat(True))
L=[]
for ring,(n,r,h,w) in enumerate(((8,.085,.018,.036),(7,.066,.045,.034),(5,.045,.066,.030),(3,.022,.080,.026))):
    for k in range(n):
        a=k/n*6.283+ring*.4; c,s=math.cos(a),math.sin(a); pts=[(0,0,h*.35),(c*r*.55,s*r*.55,h+.024),(c*r,s*r,h+.018),(c*r*1.04,s*r*1.04,h),(c*r*.6,s*r*.6,h*.55),(0,0,h*.3)]
        P=[Vector(p) for p in pts]; q=[]
        for i in range(len(P)-1):
            for j in range(3):
                t=j/3; p0=P[max(i-1,0)];p1=P[i];p2=P[i+1];p3=P[min(i+2,len(P)-1)]; q.append(tuple(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3)))
        q.append(pts[-1]); L.append(tint(ribbon(q,w,(-s,c,0),R0,crease=.05,rough=.32)))
tp('rosette',L)
L=[]
for k in range(10): # curly ribbon burst
    a=k/10*6.283; n=26; pts=[]; 
    for i in range(n):
        t=i/(n-1); r=.02+.115*t; ph=t*13+k; pts.append((math.cos(a)*r+.014*math.cos(ph)*-math.sin(a),math.sin(a)*r+.014*math.cos(ph)*math.cos(a),.015+.05*math.sin(t*math.pi)*(1+.3*(k%3))+.014*math.sin(ph)))
    L.append(tint(ribbon(pts,.011,(0,0,1),R0,crease=.05,rough=.3)))
L.append(tint(sphere('c',(0,0,.02),.018,10,7,R0,.35))); tp('curls',L)
# satin rose
L=[]
for k in range(13):
    a=k*2.4; r=.012+.0052*k; h=.075-.0035*k; w=.030+.0035*k; vs=[];fs=[]
    for i in range(6):
        for j in range(4):
            u=(i/5-.5)*2; t=j/3; rr=r*(.55+.6*t+.25*t*t)+.002*k*t*t; an=a+u*(.95-.02*k); vs.append((rr*math.cos(an),rr*math.sin(an),h*t*(1-.18*u*u)+.004-(.012*t**3 if k>7 else 0)))
    for i in range(5):
        for j in range(3): q=i*4+j; fs.append((q,q+4,q+5,q+1))
    o=mesh('p',vs,fs); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.0012; apply_mods(o); L.append(tint(paint(o,R0,.45)))
for k in range(3):
    a=k*2.1+.5; L.append(mesh('lf',[(0,0,.004),(.05*math.cos(a-.35),.05*math.sin(a-.35),.014),(.105*math.cos(a),.105*math.sin(a),.004),(.05*math.cos(a+.35),.05*math.sin(a+.35),.014),(.055*math.cos(a),.055*math.sin(a),.008)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)])); paint(L[-1],'#2f5a3a',.5)
tp('rose',L)
# holly
def hollyleaf(a,Lh=.095,W=.050,z=.012,col='#1f4d2e'):
    out=[]; n=13; vs=[(0,0,z)];fs=[]
    for side in (1,-1):
        for i in range(n):
            t=i/(n-1); w=W/2*math.sin(math.pi*t**.85)*(1.0 if i%3==1 else .62)+.001; vs.append((t*Lh,side*w,z+.018*math.sin(t*math.pi)-.012*(1 if i%3==1 else 0)*0+.010*(w/(W/2))**2))
    for i in range(n): vs.append((i/(n-1)*Lh,0,z+.020*math.sin(i/(n-1)*math.pi)))
    for i in range(n-1): fs+= [(1+2*n+i,1+2*n+i+1,1+i+1,1+i),(1+n+i,1+n+i+1,1+2*n+i+1,1+2*n+i)]
    o=mesh('h',vs,fs); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.0015; apply_mods(o); o.data.transform(Matrix.Rotation(a,4,'Z')); return paint(o,col,.28)
L=[hollyleaf(.3),hollyleaf(2.5,.09),hollyleaf(4.4,.10,.05,.008,'#2a5e37')]+[sphere('b',(.018*math.cos(a),.018*math.sin(a),.026+.006*(k%2)),.0135,12,8,'#b3141c',.18) for k,a in enumerate((0,2.1,4.2))]+[sphere('b',(0,0,.040),.0125,12,8,'#c21a22',.18)]; tp('holly',L)
# pinecone
def cone(M,h=.11,col='#6b4a30',snow=True):
    L=[sphere('c',(0,0,h*.48),h*.30,10,8,'#3a2517',.9,scale=(1,1,1.55))]
    for k in range(52):
        t=k/52; a=k*2.39996; r=h*.34*math.sin(math.pi*(.10+.86*t)**.8)+.002; z=h*(.04+.94*t); c,s=math.cos(a),math.sin(a); w=h*.13*(1-.55*t); l=h*.17*(1-.45*t)
        o=mesh('s',[(c*r*.6-s*w*.5,s*r*.6+c*w*.5,z),(c*r*.6+s*w*.5,s*r*.6-c*w*.5,z),(c*(r+l*.8)+s*w*.7,s*(r+l*.8)-c*w*.7,z+l*.45),(c*(r+l),s*(r+l),z+l*.62),(c*(r+l*.8)-s*w*.7,s*(r+l*.8)+c*w*.7,z+l*.45),(c*(r+l*.55),s*(r+l*.55),z+l*.05)],[(0,1,2,3,4),(1,0,5),(1,5,2),(2,5,3),(3,5,4),(4,5,0)],smooth=False); paint(o,col,.8)
        if snow: 
            ca=o.data.color_attributes['Col']; 
            for i in (2,3,4): ca.data[i].color=(*srgb('#e9e4da' if i==3 else '#b89a78'),1)
        L.append(o)
    return xf(L,M)
tp('pinecone',cone(Matrix.Translation((.0,.028,.034))@Matrix.Rotation(1.35,4,'X')@Matrix.Rotation(.6,4,'Z')@Matrix.Translation((0,0,-.02)),.115))
def star(R,r,th,n=5,col=GO,rough=.25,metal=1):
    vs=[(0,-th,0),(0,th,0)]
    for i in range(2*n): a=math.pi/2+i*math.pi/n; q=R if i%2==0 else r; vs.append((q*math.cos(a),0,q*math.sin(a)))
    fs=[]
    for i in range(2*n): a=2+i;b=2+(i+1)%(2*n); fs+=[(0,a,b),(1,b,a)]
    o=mesh('st',vs,fs,smooth=False); recalc(o); return paint(o,col,rough,metal)
s=star(.085,.036,.022); s.data.transform(Matrix.Translation((0,0,.076))); tp('star',[tint(s)])
# snowflake standing
L=[]
for k in range(6):
    a=k*math.pi/3+math.pi/2; c,s=math.cos(a),math.sin(a); P=lambda r,o=0:(r*c-o*s,0,r*s+o*c+.088)
    L.append(tube('f',[P(0),P(.084)],.0042,6,'#e4eef2',.12,.4))
    for r,o in ((.036,.022),(.058,.017)):
        for q in (-1,1): L.append(tube('f',[P(r),P(r+o*.75,q*o)],.0034,5,'#e4eef2',.12,.4))
    L.append(sphere('f',P(.084),.0062,8,6,'#e4eef2',.12,.4))
tp('snowflake',[tint(o,.0) for o in L])
# bells
def bell(M,s=1): return xf([lathe('b',[(0,.078),(.010,.078),(.020,.070),(.026,.052),(.029,.030),(.038,.010),(.044,.004),(.042,.0),(.034,.006),(.024,.030),(0,.06)],20,(0,0,0),GO,.22,1),sphere('k',(0,0,.0),.009,10,7,GO,.25,1),lathe('l',[(.010,.078),(.010,.090),(.004,.090),(.004,.078)],8,(0,0,0),GO,.3,1)],M@Matrix.Scale(s,4))
tp('bells',bell(Matrix.Translation((-.030,-.012,.036))@Matrix.Rotation(1.25,4,'Y')@Matrix.Rotation(.3,4,'X'))+bell(Matrix.Translation((.040,.004,.038))@Matrix.Rotation(-1.15,4,'Y'))+[tint(o) for o in xf(bow(.55,R0),Matrix.Translation((.0,.02,.052))@lay)])
# candy canes
def cane(M):
    n=44; pts=[(0,0,z) for z in np.linspace(0,.115,28)]+[(.026-.026*math.cos(a),0,.115+.026*math.sin(a)) for a in np.linspace(.15,2.9,16)]; o=tube('c',pts,.0098,10,'#f6efe6',.22); ca=o.data.color_attributes['Col']; red=srgb('#c01a24')
    for i in range(len(pts)):
        for k in range(10):
            if ((i/4.0+k/10*1.0)%1.0)<.45: ca.data[i*10+k].color=(*red,1)
    return xf([o],M)
tp('cane',cane(Matrix.Translation((-.062,-.02,.016))@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Rotation(.0,4,'Z')@Matrix.Rotation(math.pi/2,4,'Z'))+cane(Matrix.Translation((.062,-.02,.024))@Matrix.Rotation(-math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'Z')) +[hollyleaf(.6,.06,.034,.03),hollyleaf(2.7,.06,.034,.03),sphere('b',(0,-.012,.044),.011,10,7,'#b3141c',.18),sphere('b',(.012,.006,.044),.010,10,7,'#b3141c',.18)])
# gingerbread man
L=[]; e=lambda c,r,s=(1,1,1):L.append(sphere('g',c,r,14,10,None,scale=s))
e((0,0,.128),.033,(1,.42,1)); e((0,0,.075),.034,(1,.42,1.2)); L.append(tube('a',[(-.062,0,.092),(0,0,.088),(.062,0,.092)],.0155,8)); L.append(tube('l',[(-.032,0,.016),(-.012,0,.060)],.0175,8)); L.append(tube('l',[(.032,0,.016),(.012,0,.060)],.0175,8))
g=remesh_union(L,'gb',.0032,4,.20); 
for v in g.data.vertices: v.co.y=max(-.0125,min(.0125,v.co.y))
paint(g,'#a5642f',.75); ic='#fbf3e6'; L=[g]
for x in (-.012,.012): L.append(sphere('i',(x,-.013,.136),.0042,8,6,ic,.4))
L.append(tube('i',[(-.013,-.0135,.119),(0,-.014,.113),(.013,-.0135,.119)],.0022,5,ic,.4))
for z in (.092,.076,.060): L.append(tint(sphere('i',(0,-.0135,z),.0055,8,6,R0,.25)))
for s in (-1,1):
    for z0 in (0,): L.append(tube('i',[(s*(.052),-.013,.080+i*.0045+0) if False else (s*(.050+.004*(i%2)),-.0135,.080+i*.0048) for i in range(6)],.0018,4,ic,.4)); L.append(tube('i',[(s*(.018+.0055*i),-.0135,.020+.004*(i%2)) for i in range(6)],.0018,4,ic,.4))
tp('ginger',L)
# snowman
L=[sphere('s',(0,0,.040),.044,20,13,'#f4f6f7',.75,scale=(1,1,.95)),sphere('s',(0,0,.098),.032,18,12,'#f4f6f7',.75),sphere('s',(0,0,.142),.0245,16,11,'#f4f6f7',.75)]
L+=[sphere('e',(x,-.0215,.149),.0032,6,5,'#15110e',.3) for x in (-.0085,.0085)]+[sphere('e',(0,-.0325,z),.0036,6,5,'#15110e',.4) for z in (.108,.092)]
L.append(tube('n',[(0,-.022,.142),(0,-.050,.139)],lambda t:.0050*(1-.85*t),7,'#e07a24',.5)); L.append(lathe('h',[(0,.0),(.032,0),(.032,.004),(.021,.005),(.020,.034),(0,.035)],18,(0,0,.160),'#1c1a1c',.55)); L.append(tint(lathe('hb',[(.0215,.006),(.0215,.013)],18,(0,0,.160),R0,.5)))
L.append(tint(tube('sc',[(.025*math.cos(a),.025*math.sin(a),.121) for a in np.linspace(0,6.283,18)],.0062,7,R0,.9))); L.append(tint(tube('sc',[(.012,-.026,.118),(.018,-.034,.098),(.017,-.035,.082)],.0058,6,R0,.9)))
for s in (-1,1): L.append(tube('ar',[(s*.030,0,.102),(s*.055,-.004,.116),(s*.072,-.004,.132)],.0024,5,'#4a2f1c',.9)); L.append(tube('ar',[(s*.060,-.004,.120),(s*.074,-.008,.120)],.0018,4,'#4a2f1c',.9))
tp('snowman',L)
# teddy
L=[]; TB='#a8733f'; e=lambda c,r,s=(1,1,1),col=TB:L.append(sphere('t',c,r,16,11,col,.95,scale=s))
e((0,.004,.052),.040,(1,.88,1.05)); e((0,-.026,.052),.026,(1,.55,1.05),'#d9b27c'); e((0,0,.112),.034,(1.06,.95,.95)); e((0,-.028,.104),.0155,(1.1,.9,.85),'#e2c292'); L.append(sphere('t',(0,-.0415,.109),.0052,8,6,'#20140d',.25))
for s in (-1,1): e((s*.028,.004,.140),.0125,(1,.6,1)); e((s*.028,-.003,.140),.0075,(1,.5,1),'#d9b27c'); L.append(sphere('t',(s*.0125,-.0305,.118),.0040,8,6,'#140d08',.15)); L.append(tube('t',[(s*.034,-.004,.078),(s*.052,-.026,.058),(s*.040,-.044,.046)],lambda t:.0145-.001*t,9,TB,.95)); L.append(tube('t',[(s*.022,-.010,.020),(s*.040,-.048,.017)],.0175,9,TB,.95)); e((s*.043,-.060,.018),.0165,(1,.55,1)); e((s*.043,-.068,.018),.0095,(1,.4,1),'#d9b27c')
L+= [tint(o) for o in xf(bow(.34,R0,False),Matrix.Translation((0,-.036,.084)))]; tp('teddy',L)
# santa hat
L=[]; pts=bez((0,0,.018),(0,0,.105),(.012,0,.150),(.075,-.01,.092),14); L.append(tint(tube('h',pts,lambda t:.056*(1-t)**.75+.006,20,'#b3161f',.92)))
fur=tube('f',[(.057*math.cos(a),.057*math.sin(a),.016+.002*math.sin(a*5)) for a in np.linspace(0,6.283,30)],.0165,9,'#f8f4ec',.98)
for v in fur.data.vertices: v.co+=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-1,1)))*.0022
p=sphere('p',(.078,-.012,.086),.018,14,10,'#f8f4ec',.98)
for v in p.data.vertices: v.co+=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-1,1)))*.0024
tp('hat',L+[fur,p])
# crown
vs=[];fs=[];n=40
for i in range(n):
    a=i/n*6.283; pk=abs(((i/n*8)%1)-.5)*2; 
    for (r,z) in ((.056,.0),(.058,.016),(.060,.034),(.068,.046+.044*(1-pk)**1.0)): vs.append((r*math.cos(a),r*math.sin(a),z))
for i in range(n):
    for j in range(3): a=i*4+j;b=((i+1)%n)*4+j; fs.append((a,b,b+1,a+1))
o=mesh('cr',vs,fs); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.003; apply_mods(o); smooth_angle(o,40); L=[paint(o,'#d9a53f',.2,1)]
for k in range(8): a=(k+.5)/8*6.283; q=(k)/8*6.283+.0; L.append(sphere('j',(.069*math.cos(a),.069*math.sin(a),.094),.0062,10,7,'#f3ead8',.15)); L.append(tint(sphere('j',(.0615*math.cos(q),.0615*math.sin(q),.022),.0085,8,5,R0,.06,.1,scale=(1,1,1))))
L.append(tint(sphere('v',(0,0,.028),.053,20,10,R0,.95,scale=(1,1,.75)))); tp('crown',L)
# heart
vs=[];fs=[];n=28;m=7
hx=lambda a:16*math.sin(a)**3; hz=lambda a:13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a)
for j in range(m):
    b=-math.pi/2+math.pi*j/(m-1); k=math.cos(b)**.6 if abs(math.cos(b))>1e-6 else 0
    for i in range(n): a=i/n*6.283; vs.append((hx(a)*.0048*(.25+.75*k)*(1 if k>0 else .02),.028*math.sin(b),(hz(a)+2)*.0048*(.25+.75*k)*(1 if k>0 else .02)+.082))
for j in range(m-1):
    for i in range(n): fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
fs+= [tuple(range(n)),tuple(range(n*(m-1),n*m))]; o=mesh('ht',vs,fs); recalc(o); tp('heart',[tint(paint(o,R0,.12,.1))])
# angel wings
L=[]
for s in (-1,1):
    for row,(n,l0,w) in enumerate(((7,.115,.024),(6,.080,.022),(5,.050,.020))):
        for k in range(n):
            t=k/(n-1); a=1.25-1.75*t; l=l0*(1-.35*t); bx=s*(.012+.020*(1-t)); bz=.075+.035*(1-t)-.035*t; dx,dz=s*math.cos(a),math.sin(a); vs=[];fs=[]; yy=-.004*row-.001*k
            for i in range(6):
                q=i/5; ww=w*.5*math.sin(math.pi*(.12+.80*q)**.9)
                for u in (-1,0,1): vs.append((bx+dx*l*q-dz*u*ww,yy-.004*(1-abs(u))-.012*q*q,bz+dz*l*q+dx*u*ww))
            for i in range(5):
                for j in range(2): c=i*3+j; fs.append((c,c+1,c+4,c+3))
            o=mesh('w',vs,fs); mm=o.modifiers.new('s','SOLIDIFY'); mm.thickness=.0016; apply_mods(o); L.append(paint(o,['#f7f2e8','#f1e6d2','#ecd9b4'][row],.55))
L.append(tube('hl',[(.024*math.cos(a),.024*math.sin(a),.168) for a in np.linspace(0,6.283,24)],.0028,6,GO,.2,1)); tp('wings',L)
# antlers + red nose
L=[]
for s in (-1,1):
    m=bez((s*.018,0,.0),(s*.030,0,.055),(s*.085,0,.060),(s*.070,0,.135),10); L.append(tube('a',m,lambda t:.0082*(1-.55*t),8,'#7a5330',.8))
    for (b,e) in ((3,(s*.030,-.012,.080)),(5,(s*.092,-.010,.078)),(7,(s*.050,-.004,.122))): L.append(tube('a',[tuple(m[b]),((m[b][0]+e[0])/2,e[1]*.6,(m[b][2]+e[2])/2-.004),e],lambda t:.0060*(1-.6*t),7,'#7a5330',.8))
    L.append(hollyleaf(0 if s>0 else math.pi,.045,.026,.010))
L.append(sphere('n',(0,-.012,.020),.0145,14,10,'#c81a22',.12)); tp('antlers',L)
# mini fir
L=[]
for k in range(6):
    z=.022+.022*k; r=.056*(1-k/6.6); n=18; vs=[(0,0,z+.040)];fs=[]
    for i in range(n): a=i/n*6.283+k*.2; q=r*(1 if i%2==0 else .80); vs.append((q*math.cos(a),q*math.sin(a),z-(.006 if i%2==0 else 0)))
    for i in range(n): fs.append((0,1+i,1+(i+1)%n))
    fs.append(tuple(range(n,0,-1))); o=mesh('t',vs,fs,smooth=False); paint(o,['#1e4a2f','#245637'][k%2],.8); ca=o.data.color_attributes['Col']
    for i in range(0,n,2): ca.data[1+i].color=(*srgb('#dfe9e6'),1)
    L.append(o)
L.append(tube('tr',[(0,0,0),(0,0,.03)],.009,8,'#5a3620',.8)); s=star(.018,.008,.005); s.data.transform(Matrix.Translation((0,0,.182))); L.append(s)
for k in range(12): a=k*2.4; z=.03+.0095*k; r=.054*(1-(z-.02)/.15); L.append(tint(sphere('o',(r*math.cos(a),r*math.sin(a),z),.0052,8,6,R0,.2,.4)))
tp('fir',L)
# toadstools
def mush(M,s): return xf([lathe('st',[(0,0),(.017,0),(.014,.02),(.011,.05),(.012,.062),(0,.062)],14,(0,0,0),'#f1e7d4',.7),tint(lathe('cp',[(.010,.058),(.040,.056),(.044,.062),(.038,.080),(.022,.094),(0,.099)],20,(0,0,0),'#b81c22',.25))]+[sphere('d',(r*math.cos(a),r*math.sin(a),z),q,8,5,'#fbf5ea',.6,scale=(1,1,.6)) for a,r,z,q in ((.3,.027,.090,.006),(1.9,.030,.088,.005),(3.3,.026,.091,.0065),(4.8,.031,.087,.005),(0,0,.099,.006),(2.6,.039,.072,.0045),(5.6,.038,.074,.005))],M@Matrix.Scale(s,4))
tp('toadstool',mush(Matrix.Translation((-.018,.0,0)),1.15)+mush(Matrix.Translation((.045,-.018,0))@Matrix.Rotation(.18,4,'Y'),.72)+mush(Matrix.Translation((.030,.040,0))@Matrix.Rotation(-.1,4,'X'),.52))
# robin
L=[]; rb=[sphere('b',(0,0,.045),.034,16,11,None,scale=(.92,1.25,1)),sphere('b',(0,-.026,.082),.0245,14,10,None),tube('t',[(0,.034,.050),(0,.082,.066)],lambda t:.013-.005*t,8)]; b=remesh_union(rb,'rb',.0030,5,.22); paint(b,'#6e5238',.85); ca=b.data.color_attributes['Col']
for v in b.data.vertices:
    c=v.co; f=c.y<-.018 and c.z<.092 and c.z>.034; w=(c.z<.036 and c.y<.02); 
    if f and abs(c.x)<.026: ca.data[v.index].color=(*srgb('#d2501f'),1)
    elif w: ca.data[v.index].color=(*srgb('#efe3cd'),1)
L=[b,tube('bk',[(0,-.048,.082),(0,-.062,.079)],lambda t:.0045*(1-.85*t),6,'#2a2018',.4)]+[sphere('e',(s*.0135,-.044,.089),.0036,8,6,'#0c0806',.1) for s in (-1,1)]+[tube('lg',[(s*.010,-.002,.018),(s*.011,-.006,0)],.0018,4,'#3a2a1c',.8) for s in (-1,1)]
for s in (-1,1): L.append(sphere('wg',(s*.030,.010,.050),.026,12,8,'#574029',.85,scale=(.28,1.25,.72)))
tp('robin',L)
# crystals
L=[]
for k,(x,y,h,r,ta,tb) in enumerate(((0,0,.135,.020,0,0),(.026,.006,.092,.015,.35,.1),(-.026,.004,.100,.015,-.32,.05),(.006,-.024,.074,.013,.05,-.4),(-.008,.026,.084,.014,-.1,.42),(.030,-.022,.052,.010,.5,-.35))):
    o=lathe('c',[(0,0),(r*.8,0),(r,h*.72),(0,h)],6,(0,0,0),'#cfe6f2',.05,.1); o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons)); xf([o],Matrix.Translation((x,y,0))@Matrix.Rotation(ta,4,'Y')@Matrix.Rotation(-tb,4,'X')); L.append(tint(o,.6))
tp('crystal',L)
# lantern
L=[box('l',(0,0,.006),(.070,.070,.012),.002,1,'#1f1b18',.4,.8),box('l',(0,0,.108),(.074,.074,.008),.002,1,'#1f1b18',.4,.8),lathe('l',[(.040,.112),(.018,.134),(.008,.138),(0,.14)],4,(0,0,0),'#1f1b18',.4,.8),tube('l',[(-.012,0,.138),(-.012,0,.152),(0,0,.162),(.012,0,.152),(.012,0,.138)],.0022,6,'#1f1b18',.4,.8)]
for x in (-1,1):
    for y in (-1,1): L.append(box('l',(x*.030,y*.030,.057),(.006,.006,.096),0,1,'#1f1b18',.4,.8))
L.append(lathe('c',[(0,0),(.015,0),(.015,.045),(0,.044)],12,(0,0,.012),WAX,.5)); g=sphere('fl',(0,0,.074),.0085,8,7,'#ffb347',.5,scale=(.8,.8,1.7)); 
p=g.data.attributes['_PBR']
for q in p.data: q.vector=(.5,0,-1)   # -1 -> emissive flag
L.append(g); tp('lantern',L)
G_=GLB(); tot=0
for k,obs in T.items():
    a=cat([arrays(ensure_uv(o)) for o in obs]); tot+=len(a['T']); M=a['M']; ex=np.c_[M[:,0],M[:,1],np.clip(M[:,2],0,1),(M[:,2]<0)*1.0]
    G_.node(k,[G_.prim(yup(a['P']),yup(a['N']),a['T'],None,None,a['C'],{'_PBR':ex},'vc')]); print(k,len(a['T']),end='; ')
G_.save(OUT+'/props.glb'); print('total',tot)
