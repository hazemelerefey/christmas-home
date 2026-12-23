import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
import pickle
from glb import arrays,cat
random.seed(4); np.random.seed(4)
import lib; lib.SUBDIV=.30
sc=reset()
X0,X1,Y0,Y1,HH=-2.9,3.1,-3.6,2.8,2.95
CX=1.05; bx0,bx1=.2,1.9; YB=2.35
G={'vc':[], 'floor':[], 'stone':[], 'brick':[], 'knit':[], 'bark':[], 'rug':[], 'mo':[], 'st2':[]}   # lightmapped
D=[]     # dynamic, env lit (vertex colour)
def add(g,*o):
    for q in o: G[g].append(q)
    return o[0]
WALL=srgb('#bfb8a6'); PAN=srgb('#dccfb4'); CEIL=srgb('#e9e0cc'); TRIM=srgb('#e6dbc3')
def quad(name,a,b,c,d,col,rough=.85):
    o=mesh(name,[a,b,c,d],[(0,1,2,3)],smooth=False); 
    if col is not None: paint(o,col,rough)
    return o
def wallr(name,axis,k,a0,a1,z0,z1,holes,col,flip,g='vc',rough=.85):
    """wall at axis=k spanning a0..a1, holes [(a0,a1,z0,z1)]"""
    As=sorted({a0,a1,*[h[0] for h in holes],*[h[1] for h in holes]}); Zs=sorted({z0,z1,*[h[2] for h in holes],*[h[3] for h in holes]})
    for i in range(len(As)-1):
        for j in range(len(Zs)-1):
            am,zm=(As[i]+As[i+1])/2,(Zs[j]+Zs[j+1])/2
            if any(h[0]<am<h[1] and h[2]<zm<h[3] for h in holes): continue
            p=[(As[i],Zs[j]),(As[i+1],Zs[j]),(As[i+1],Zs[j+1]),(As[i],Zs[j+1])]
            q=[(k,u,z) if axis=='x' else (u,k,z) for u,z in p]
            if flip: q=q[::-1]
            add(g,quad(name,*q,col,rough))
DO=(-.4,.6,0,2.14); WI=(-1.55,.35,.80,2.46)
wallr('front','y',Y0,X0,X1,0,HH,[DO],WALL,True)
wallr('back','y',Y1,X0,X1,0,HH,[(bx0,bx1,0,HH)],WALL,False)
wallr('left','x',X0,Y0,Y1,0,HH,[WI],WALL,False)
wallr('right','x',X1,Y0,Y1,0,HH,[],WALL,True)
add('floor',quad('floor',(X0,Y0-.2,0),(X1,Y0-.2,0),(X1,Y1,0),(X0,Y1,0),None)); uvbox(G['floor'][0],1.6)
add('vc',quad('ceil',(X0,Y1,HH),(X1,Y1,HH),(X1,Y0,HH),(X0,Y0,HH),CEIL,.9))
# --- mouldings
right=[(DO[1]+.10,Y0),(X1,Y0),(X1,Y1),(bx1,Y1)]; left=[(bx0,Y1),(X0,Y1),(X0,Y0),(DO[0]-.10,Y0)]
full=[(X1,Y0),(X1,Y1),(bx1,Y1),(bx1,YB),(bx0,YB),(bx0,Y1),(X0,Y1),(X0,Y0)]
basep=[(0,0),(.022,0),(.022,.115),(.016,.135),(.008,.142),(.008,.150),(0,.152)]
railp=[(0,-.03),(.012,-.03),(.012,-.012),(.026,.0),(.036,.006),(.036,.022),(.026,.03),(.018,.042),(0,.046)]
crownp=[(0,-.15),(.012,-.15),(.012,-.132),(.022,-.125),(.05,-.095),(.085,-.045),(.098,-.03),(.098,-.018),(.112,-.012),(.112,0),(0,0)]
def mould(prof,path,z,closed=False,col=TRIM):
    o=sweep('mould',prof,[(x,y,z) for x,y in path],closed,col,.55,0,out=-1); recalc_out(o); return add('mo',o)
def recalc_out(o):
    # make faces look into the room: flip if the mean normal points to the nearest wall side
    me=o.data; me.update(); s=0
    for p in me.polygons:
        c=p.center; toc=Vector((.1-c.x,-.4-c.y,1.4-c.z)); s+=(1 if p.normal.dot(toc)>0 else -1)*p.area
    if s<0: me.flip_normals()
for p in (right,left): mould(basep,p,0); mould(railp,p,.90)
mould(crownp,full,HH,True)
fr=[(0,0),(.006,.012),(.016,.016),(.022,.010),(.030,.012),(.036,0)]
def frame(axis,k,sgn,a0,a1,z0,z1,g='mo',prof=fr,col=TRIM):
    q=[(a0,z0),(a1,z0),(a1,z1),(a0,z1)]; path=[(k,u,z) if axis=='x' else (u,k,z) for u,z in q]
    up=(sgn,0,0) if axis=='x' else (0,sgn,0)
    o=sweep('frm',prof,path,True,col,.55,0,up=up,out=-1); 
    me=o.data; me.update(); s=sum((1 if p.normal.dot(Vector(up))>0 else -1)*p.area for p in me.polygons)
    if s<0: me.flip_normals()
    if g: add(g,o)
    return o
def panels(axis,k,sgn,a0,a1,n,gap=.12,upper=True):
    w=(a1-a0-gap*(n+1))/n
    for i in range(n):
        s=a0+gap+i*(w+gap); frame(axis,k,sgn,s,s+w,.24,.80)
        if upper: frame(axis,k,sgn,s,s+w,1.08,2.68)
panels('y',Y1,-1,X0,bx0,2); panels('y',Y1,-1,bx1,X1,1)
panels('x',X1,-1,Y0,Y1,4); 
panels('x',X0,1,WI[1]+.18,Y1,2); panels('x',X0,1,Y0,WI[0]-.18,2); panels('x',X0,1,WI[0]-.18,WI[1]+.18,1,.1,False)
panels('y',Y0,1,DO[1]+.12,X1,2); panels('y',Y0,1,X0,DO[0]-.12,2)
# --- door casing, window
cas=[(0,0),(0,.02),(.02,.028),(.05,.024),(.07,.030),(.085,.030),(.095,.018),(.095,0)]
o=sweep('cas',cas,[(DO[1],Y0,0),(DO[1],Y0,DO[3]),(DO[0],Y0,DO[3]),(DO[0],Y0,0)],False,TRIM,.5,0,up=(0,1,0),out=1); o.data.update()
if sum(p.normal.y*p.area for p in o.data.polygons)<0: o.data.flip_normals()
add('mo',o)
for x in (DO[0]-.0,DO[1]+.0):
    s=1 if x<0 else -1; add('vc',box('jamb',(x-s*.012,Y0-.10,DO[3]/2),(.026,.20,DO[3]),.002,1,TRIM,.5))
add('vc',box('jambt',(.1,Y0-.10,DO[3]+.012),(1.05,.20,.026),.002,1,TRIM,.5))
wc=sweep('wcas',cas,[(X0,WI[0],WI[2]),(X0,WI[1],WI[2]),(X0,WI[1],WI[3]),(X0,WI[0],WI[3])],True,TRIM,.5,0,up=(1,0,0),out=1); wc.data.update()
if sum(p.normal.x*p.area for p in wc.data.polygons)<0: wc.data.flip_normals()
add('mo',wc)
add('vc',box('sill',(X0+.07,(WI[0]+WI[1])/2,WI[2]-.015),(.20,WI[1]-WI[0]+.24,.035),.008,2,TRIM,.45))
wy=(WI[0]+WI[1])/2; ww=WI[1]-WI[0]; wh=WI[3]-WI[2]; wz=(WI[2]+WI[3])/2
for q,s in (((X0-.07,WI[0]+.02,wz),(.14,.04,wh)),((X0-.07,WI[1]-.02,wz),(.14,.04,wh)),((X0-.07,wy,WI[3]-.02),(.14,ww,.04)),((X0-.07,wy,WI[2]+.02),(.14,ww,.04)),((X0-.09,wy,wz),(.05,.055,wh))): add('vc',box('wf',q,s,.004,1,TRIM,.45))
for i in (2,): add('vc',box('mun',(X0-.09,wy,WI[2]+wh*.70),(.03,ww,.022),.003,1,TRIM,.45))
for y in (wy-ww/4,wy+ww/4): add('vc',box('mun',(X0-.09,y,WI[2]+wh*.85),(.03,.022,wh*.30),.003,1,TRIM,.45))
# curtains
def curtain(y0,y1,seed,tie):
    r=random.Random(seed); nx,nz=72,16; vs=[];fs=[]; ph=r.random()*6
    for j in range(nz+1):
        t=j/nz; z=2.60*(1-t)+.04*t
        pinch=1-.62*math.exp(-((z-1.15)/.42)**2) if tie else 1
        a=y0 if tie>0 else y1
        for i in range(nx+1):
            s=i/nx; f=.030*(1+.4*math.sin(s*9+ph))*(.55+.45*pinch)*(.35+.65*min(1,t*4))
            y=(y0+(y1-y0)*s); y=a+(y-a)*pinch
            fold=math.sin(s*2*math.pi*8.5+ph+.5*math.sin(s*14+t*1.5)); vs.append((X0+.125+f*fold+.012*math.sin(t*5+s*4),y+.008*math.cos(s*2*math.pi*8.5+ph),z))
    for j in range(nz):
        for i in range(nx):
            k=j*(nx+1)+i; fs.append((k,k+1,k+nx+2,k+nx+1))
    o=mesh('curt',vs,fs); 
    if sum(p.normal.x*p.area for p in o.data.polygons)<0: o.data.flip_normals()
    m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.006; apply_mods(o)
    paint(o,srgb('#7d1d20'),.82); return add('vc',o)
curtain(WI[0]-.36,WI[0]+.24,1,1); curtain(WI[1]-.24,WI[1]+.36,2,-1)
D.append(tube('rod',[(X0+.125,WI[0]-.48,2.63),(X0+.125,WI[1]+.48,2.63)],.014,10,'#b8873f',.28,1))
for y in (WI[0]-.5,WI[1]+.5): D.append(sphere('fin',(X0+.125,y,2.63),.030,14,9,'#b8873f',.25,1))
for y in (WI[0]-.30,WI[1]+.30): D.append(tube('tie',[(X0+.125+.07*math.cos(a),y+(-.03 if y<wy else .03)+.095*math.sin(a),1.15+.02*math.sin(a)) for a in np.linspace(0,6.283,18)],.009,6,'#c79a4e',.4,.6))
# --- fireplace
OX0,OX1,OZ0,OZ1=.60,1.50,.15,.90
wallr('breast','y',YB,bx0,bx1,0,HH,[(OX0,OX1,OZ0,OZ1)],None,False,'stone')
for x,fl in ((bx0,True),(bx1,False)):
    q=[(x,YB,0),(x,Y1,0),(x,Y1,HH),(x,YB,HH)]; add('stone',quad('bs',*(q if not fl else q[::-1]),None))
sb=lambda c,s,b=.006,seg=2: add('stone',box('st',c,s,b,seg))
# hearth
sb((CX,1.885,.070),(2.32,.95,.14),.016,3); sb((CX,1.885,.012),(2.38,1.01,.026),.008,2)
# surround
sb((.345,2.285,.64),(.49,.13,1.0),.006); sb((1.755,2.285,.64),(.49,.13,1.0),.006); sb((CX,2.285,1.02),(.93,.13,.24),.006)
frame('y',2.22,-1,OX0-.005,OX1+.005,OZ0,OZ1+.0,'st2',[(-.0,0),(-.0,.02),(-.014,.026),(-.03,.022),(-.044,.026),(-.056,.016),(-.056,0)],None)
# lintel panel + centre ornament
frame('y',2.22,-1,.72,1.38,.965,1.085,'st2',[(0,0),(.004,.008),(.012,.010),(.018,.004),(.02,0)],None)
def leaf(c,ang,L,W,th=.016):
    vs=[];fs=[];n=9;m=5
    for i in range(n):
        t=i/(n-1); w=W*math.sin(math.pi*t**.75)*.5+.0005
        for j in range(m):
            u=(j/(m-1)-.5)*2; x=t*L; y=u*w; h=th*(math.sin(math.pi*min(1,t*1.05)))*(1-u*u*.75)+.006*(1-abs(u))
            vs.append((c[0]+x*math.cos(ang)-y*math.sin(ang),c[1]-h,c[2]+x*math.sin(ang)+y*math.cos(ang)))
    for i in range(n-1):
        for j in range(m-1): a=i*m+j; fs.append((a,a+1,a+m+1,a+m))
    o=mesh('leaf',vs,fs); 
    if sum(p.normal.y*p.area for p in o.data.polygons)>0: o.data.flip_normals()
    return add('st2',o)
for k in range(5): leaf((CX,2.215,1.005),math.pi*(k+.5)/5*1.0,.055,.026)
for s in (-1,1):
    for k in range(3): leaf((CX+s*(.045+.065*k),2.216,1.02),(.35 if s>0 else math.pi-.35)*(1 if k%2==0 else -.6 if s>0 else 1.18),.075-.01*k,.024)
# corbels
def corbel(cx,w=.20):
    prof=[];P=[]
    # front S curve (y out from 2.22, z)
    ctrl=bez((.075,0,.15),(.02,0,.36),(.055,0,.52),(.085,0,.66),12)+bez((.085,0,.66),(.125,0,.84),(.24,0,.90),(.235,0,1.02),14)[1:]+bez((.235,0,1.02),(.23,0,1.10),(.205,0,1.13),(.17,0,1.135),6)[1:]
    n=len(ctrl);m=21;vs=[];fs=[]
    for i,p in enumerate(ctrl):
        t=i/(n-1); ww=w*(.80+.20*t+.05*math.sin(t*math.pi*2))
        for j in range(m):
            u=j/(m-1); fl=.5+.5*math.cos(u*2*math.pi*3); edge=min(1,min(u,1-u)*14)
            d=p.x-(.016*(1-fl)*edge)*(.5+.6*math.sin(min(1,t*1.15)*math.pi))-(1-edge)*.010
            vs.append((cx+(u-.5)*ww,2.222-d,p.z))
        # back edge ring
    for i in range(n-1):
        for j in range(m-1): a=i*m+j; fs.append((a,a+1,a+m+1,a+m))
    o0=len(vs)
    for i,p in enumerate(ctrl):
        vs.append((vs[i*m][0],2.222,p.z)); vs.append((vs[i*m+m-1][0],2.222,p.z))
    for i in range(n-1):
        fs.append((o0+2*i,i*m,(i+1)*m,o0+2*i+2)); fs.append((i*m+m-1,o0+2*i+1,o0+2*i+3,(i+1)*m+m-1))
    o=mesh('corbel',vs,fs); recalc(o); 
    if sum(p.normal.y*p.area for p in o.data.polygons)>0: o.data.flip_normals()
    smooth_angle(o,40); add('st2',o)
    for s in (-1,1):
        for (yy,zz,r0,tn) in ((.155,1.035,.078,1.7),(.048,.245,.042,1.5)):
            pts=[]
            for k in range(34):
                a=k/33*tn*2*math.pi+.6; r=r0*(1-k/33*.86); pts.append((cx+s*(w*.5+.002),2.222-yy-r*math.cos(a)*1.0,zz+r*math.sin(a)))
            add('st2',tube('vol',pts,lambda t,r0=r0:.0125*(1-.45*t)*(r0/.078)**.5,6))
            add('st2',sphere('eye',(cx+s*(w*.5+.002),2.222-yy,zz),r0*.24,10,7,scale=(.6,1,1)))
    # acanthus on the belly
    for k in range(5):
        a=math.pi/2+(k-2)*.42; L=.17-.03*abs(k-2)
        q=mesh('ac',[],[]) if False else None
    sb((cx,2.19,.165),(w*1.0,.17,.05),.008); 
corbel(.33); corbel(1.77)
# mantel shelf
shp=[(0,0),(.018,0),(.018,.018),(.030,.024),(.052,.040),(.075,.072),(.082,.084),(.10,.088),(.10,.105),(0,.105)]
yb=YB; sh=[( .06,yb,1.10),(.06,2.12,1.10),(2.04,2.12,1.10),(2.04,yb,1.10)]
o=sweep('shp',shp,sh,False,None,.4,0,out=1); o.data.update(); c=Vector((CX,2.3,1.15))
if sum((p.center-c).dot(p.normal)*p.area for p in o.data.polygons)<0: o.data.flip_normals()
add('st2',smooth_angle(o,30)); sb((CX,2.235,1.10),(1.96,.23,.02),.003)
sb((CX,2.165,1.232),(2.26,.41,.055),.012,3)
SH=1.26 # top of the shelf
frame('y',YB,-1,.38,1.72,1.52,2.70,'st2',fr,None)
# firebox
fbq=lambda a,b,c,d: uvbox(add('brick',quad('fb',a,b,c,d,None)),.62)
fy=2.72; ix0,ix1=.70,1.40; zt=.98
fbq((ix0,fy,.15),(ix1,fy,.15),(ix1,fy,zt),(ix0,fy,zt)); fbq((OX0,2.24,.15),(ix0,fy,.15),(ix0,fy,zt),(OX0,2.24,zt)); fbq((ix1,fy,.15),(OX1,2.24,.15),(OX1,2.24,zt),(ix1,fy,zt))
fbq((OX0,2.24,.151),(OX1,2.24,.151),(ix1,fy,.151),(ix0,fy,.151)); fbq((ix0,fy,zt),(ix1,fy,zt),(OX1,2.24,zt),(OX0,2.24,zt))
# grate and logs
IR='#17130f'
for x in np.linspace(.78,1.32,6): D.append(tube('gr',[(x,2.33,.27),(x,2.36,.235),(x,2.60,.235)],.010,6,IR,.6,.8))
for y in (2.37,2.59): D.append(tube('gr',[(.74,y,.225),(1.36,y,.225)],.010,6,IR,.6,.8))
for x in (.78,1.32):
    for y in (2.37,2.59): D.append(tube('gr',[(x,y,.225),(x,y,.152)],.010,6,IR,.6,.8))
D.append(tube('gr',[(.74,2.335,.31),(1.36,2.335,.31)],.007,6,IR,.6,.8))
def log(a,b,r,seed,g='bark',char=0):
    rr=random.Random(seed); n=9; A,B=Vector(a),Vector(b); pts=[A.lerp(B,i/(n-1))+Vector((rr.uniform(-1,1),rr.uniform(-1,1),rr.uniform(-1,1)))*r*.10 for i in range(n)]
    ph=[rr.random()*6 for _ in range(4)]
    o=tube('log',pts,r,14,None,cap=False); me=o.data
    ax=(B-A).normalized()
    for v in me.vertices:
        t=(v.co-A).dot(ax); c=A+ax*t; d=v.co-c; an=math.atan2(d.z,(d.x if abs(ax.y)>.5 else d.y)); 
        v.co=c+d*(1+.10*math.sin(an*2+ph[0]+t*4)+.05*math.sin(an*5+ph[1]+t*9))
    ul=me.uv_layers['UVMap']; 
    for q in ul.data: q.uv=(q.uv[0]*max(1,round(r*2*math.pi/.24)),q.uv[1]/.42+ph[2])
    add(g,o)
    if char: paint(o,(.10,.07,.06),.95)
    else: paint(o,(1,1,1),.9)
    # end grain discs
    for end,s in ((0,-1),(n-1,1)):
        ring=[me.vertices[end*14+k].co.copy() for k in range(14)]; c=sum(ring,Vector())/14
        vs=[c]+ [c+(p-c)*.35 for p in ring]+[c+(p-c)*.88 for p in ring]+ring; fs=[(0,1+(k+1)%14,1+k) for k in range(14)]
        for L in (0,1): 
            for k in range(14): a0=1+L*14+k;a1=1+L*14+(k+1)%14; fs.append((a0,a1,a1+14,a0+14))
        e=mesh('end',vs,fs,smooth=False); e.data.update()
        if sum(p.normal.dot(ax)*s for p in e.data.polygons)<0: e.data.flip_normals()
        paint(e,srgb('#c79a63'),.85); ca=e.data.color_attributes['Col']
        for i in range(1+0,15): ca.data[i].color=(*[x*.82 for x in srgb('#c79a63')],1)
        ca.data[0].color=(*srgb('#9a6b3d'),1)
        for i in range(29,43): ca.data[i].color=(*srgb('#4a2f1c'),1)
        if char:
            for q in ca.data: q.color=tuple(x*.12 for x in q.color[:3])+(1,)
        add('vc',e)
log((.76,2.42,.295),(1.33,2.40,.30),.050,1,char=1); log((.80,2.54,.29),(1.36,2.55,.30),.047,2,char=1); log((.80,2.46,.385),(1.27,2.52,.375),.043,3,char=1)
# --- basket of logs
bc=(2.52,2.33)
for k in range(9):
    a=(k%4-1.5)*.10+(.05 if k//4%2 else 0); z=.13+ (k//4)*.088
    log((bc[0]+a,bc[1]-.24,z),(bc[0]+a+random.uniform(-.02,.02),bc[1]+.22,z+random.uniform(-.01,.01)),.046+random.random()*.010,20+k)
for y in (bc[1]-.17,bc[1]+.15):
    pts=[(bc[0]+.27*math.cos(a),y,.32+.29*math.sin(a)) for a in np.linspace(math.pi*.94,math.pi*2.06,20)]; D.append(tube('bk',pts,.008,6,IR,.5,.9))
    for s in (-1,1): D.append(tube('ft',[(bc[0]+s*.17,y,.10),(bc[0]+s*.21,y,.0)],.009,6,IR,.5,.9))
D.append(tube('bh',[(bc[0]-.28,bc[1]-.01,.40)]+[(bc[0]+.27*math.cos(a),bc[1]-.01,.40+.30*math.sin(a)) for a in np.linspace(math.pi,0,20)],.009,6,IR,.5,.9))
for s in (-1,1): D.append(tube('br',[(bc[0]+s*.27,bc[1]-.17,.36),(bc[0]+s*.27,bc[1]+.15,.36)],.007,6,IR,.5,.9)); D.append(tube('br',[(bc[0]+s*.14,bc[1]-.17,.062),(bc[0]+s*.14,bc[1]+.15,.062)],.007,6,IR,.5,.9))
# --- rug
RX,RY,RW,RH=1.10,.26,3.1,2.06
nx,ny=62,42; vs=[];fs=[];uv=[]
for j in range(ny+1):
    for i in range(nx+1):
        x=RX+(i/nx-.5)*RW;y=RY+(j/ny-.5)*RH; vs.append((x,y,.012+.004*noise.noise(Vector((x*2.2,y*2.2,1))))); uv.append((i/nx,j/ny))
for j in range(ny):
    for i in range(nx): k=j*(nx+1)+i; fs.append((k,k+1,k+nx+2,k+nx+1))
o=mesh('rug',vs,fs,uv); add('rug',o)
# --- floor cushions
def cushion(c,s,th,rot,tilt,col,g='knit',seed=0):
    n=18; vs=[];fs=[];uv=[]
    for side in (1,-1):
        for j in range(n+1):
            for i in range(n+1):
                u=i/n*2-1;v=j/n*2-1; pu=1-.10*(v*v); 
                e=(1-abs(u)**2.6)*(1-abs(v)**2.6); h=th*max(0,e)**.52
                x=u*s/2*(1-.07*(1-abs(v))**1.0*0+(-.055)*(1-v*v)); y=v*s/2*(1+(-.055)*(1-u*u))
                w=.10*th*noise.noise(Vector((u*1.7+seed,v*1.7,side)))
                vs.append((x,y,side*(h*.5+w*e))); uv.append((x/.52+.5,y/.52+.5))
        o0=0 if side==1 else (n+1)**2
        for j in range(n):
            for i in range(n):
                k=o0+j*(n+1)+i; q=(k,k+1,k+n+2,k+n+1); fs.append(q if side==1 else q[::-1])
    o=mesh('cush',vs,fs,uv); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0004); bm.to_mesh(o.data); bm.free()
    paint(o,col,.95); o.rotation_euler=(tilt[0],tilt[1],rot); o.location=c; bake_xf(o); add(g,o)
    m=o.data
    zmin=min(v.co.z for v in m.vertices)
    for v in m.vertices:
        if v.co.z<.018: v.co.z=.018+(v.co.z-.018)*.15
    pts=[]
    for a in range(48):
        t=a/48*4; k=int(t); f=(t-k)*2-1; u,v=[(f,-1),(1,f),(-f,1),(-1,-f)][k]
        x=u*s/2*(1-.055*(1-v*v)); y=v*s/2*(1-.055*(1-u*u)); pts.append((x,y,0))
    p=tube('pipe',pts,.0065,5,col,.9,closed=True); p.rotation_euler=(tilt[0],tilt[1],rot); p.location=c; bake_xf(p)
    for v in p.data.vertices: v.co.z=max(v.co.z,.02)
    add(g,p)
CUSHION=cushion # the seats are separate models now, see seats.py
# --- armchair (faces local -y), at right front, turned to the fire
AC=[]
CH=srgb('#4c5a3f'); 
def ab(c,s,b,seg=4,col=CH,rough=.78):
    o=box('ac',c,s,b,seg,col,rough); 
    AC.append(o); return o
ab((0,0,.27),(.80,.76,.20),.045); ab((0,-.03,.42),(.56,.66,.17),.065,5); 
bk=ab((0,.33,.72),(.74,.18,.86),.075,5); 
for v in bk.data.vertices: v.co.y+=(v.co.z-.4)*.20; 
bk2=ab((0,.235,.70),(.54,.13,.60),.06,5)
for v in bk2.data.vertices: v.co.y+=(v.co.z-.4)*.20
for s in (-1,1):
    ab((s*.37,-.03,.46),(.14,.72,.32),.05,4)
    AC.append(tube('arm',[(s*.375,-.42,.615),(s*.375,-.2,.62),(s*.375,.10,.62),(s*.375,.30,.62)],.085,14,CH,.78)); 
    wing=ab((s*.355,.25,.86),(.10,.26,.52),.045,4)
    for v in wing.data.vertices: v.co.y+=(v.co.z-.4)*.18
    AC.append(tube('pip',[(s*.375+.086*math.cos(a),-.422,.615+.086*math.sin(a)) for a in np.linspace(0,6.283,20)],.007,5,srgb('#35402c'),.7))
    for y in (-.30,.30): AC.append(lathe('leg',[(.0,.17),(.030,.17),(.026,.12),(.016,.03),(.018,.0),(0,0)],10,(s*.33,y,0),srgb('#3a2214'),.4))
for x in (-.13,.13):
    for z in (.62,.82): AC.append(sphere('btn',(x,.165+(z-.4)*.20,z),.014,8,6,srgb('#35402c'),.6))
# throw over the arm
vs=[];fs=[];uv=[]
path=[(.27,.46),(.285,.60),(.31,.695),(.375,.722),(.44,.695),(.468,.60),(.474,.45),(.478,.32),(.486,.24)]
for i,(x,z) in enumerate(path):
    for j in range(13):
        y=-.36+j/12*.44; w=.006*math.sin(j*1.9+i*.7)+.004*math.sin(j*3.3)
        vs.append((x+w*(1 if i>4 else .4),y+.012*math.sin(i*.9),z+w*.5)); uv.append((y/.40,i*.12/.40))
for i in range(len(path)-1):
    for j in range(12): a=i*13+j; fs.append((a,a+1,a+14,a+13))
t=mesh('throw',vs,fs,uv); t.data.update()
if sum(p.normal.z*p.area+p.normal.x*p.area for p in t.data.polygons)<0: t.data.flip_normals()
paint(t,srgb('#e0d2b6'),.95)
TH=[t]
for j in range(26):
    y=-.355+j/25*.43; TH.append(tube('fr',[(.486,y,.245),(.489+.003*math.sin(j*2),y+.004*math.sin(j),.215),(.488,y+.006*math.sin(j*1.7),.185)],.0045,4,srgb('#e0d2b6'),.95))
M=Matrix.Translation((2.14,-1.24,0))@Matrix.Rotation(math.pi+.30,4,'Z')
for o in AC+TH: o.data.transform(M)
add('vc',*AC); add('knit',*TH)
# side table with cocoa, books, reading lamp
tx,ty=2.80,-.92; WD=srgb('#5a3620')
add('vc',lathe('tt',[(0,.545),(.22,.545),(.236,.552),(.24,.562),(.236,.574),(.225,.578),(0,.578)],32,(tx,ty,0),WD,.32)); add('vc',lathe('ts',[(.028,.545),(.022,.50),(.034,.42),(.040,.36),(.026,.28),(.022,.18),(.034,.13),(.030,.10),(0,.10)],14,(tx,ty,0),WD,.35))
for k in range(3):
    a=k*2.094+.4; add('vc',tube('tl',[(tx,ty,.13),(tx+.09*math.cos(a),ty+.09*math.sin(a),.115),(tx+.19*math.cos(a),ty+.19*math.sin(a),.016)],lambda t:.017*(1-.25*t),8,WD,.35))
def book(c,s,rot,col):
    o=box('bk',(0,0,0),s,.003,1,col,.6); q=box('pg',(s[0]*.02,0,0),(s[0]*.985,s[1]*.95,s[2]*.74),0,1,'#e9dfc6',.9); 
    for w in (o,q): w.rotation_euler=(0,0,rot); w.location=c; bake_xf(w)
    add('vc',o,q)
book((tx+.06,ty+.09,.594),(.13,.19,.030),.3,'#3d5a4a'); book((tx+.055,ty+.09,.621),(.12,.175,.024),.05,'#8a2b2b')
D.append(lathe('mug',[(0,.580),(.030,.580),(.036,.588),(.039,.62),(.040,.668),(.0375,.670),(.036,.662),(.035,.655)],22,(tx-.09,ty-.05,0),'#efe6d4',.25)); D.append(lathe('coc',[(0,.655),(.036,.655)],22,(tx-.09,ty-.05,0),'#4b2a18',.3)); 
D.append(tube('hdl',[(tx-.09-.038,ty-.05,.655),(tx-.09-.064,ty-.05,.650),(tx-.09-.068,ty-.05,.625),(tx-.09-.038,ty-.05,.600)],.0055,7,'#efe6d4',.25))
for a,r in ((0.4,.013),(2.2,.012),(4.1,.014)): D.append(box('mm',(tx-.09+.018*math.cos(a),ty-.05+.018*math.sin(a),.662),(r*1.4,r*1.4,r*1.2),.004,2,'#fbf4e8',.8))
# floor lamp behind the chair
lx,ly=2.80,-1.80
D.append(lathe('lb',[(0,0),(.15,0),(.152,.014),(.13,.026),(.03,.036),(.012,.05),(.011,1.42),(.02,1.44),(0,1.45)],24,(lx,ly,0),'#a87b3a',.3,1))
sh=lathe('shade',[(.215,1.36),(.150,1.66)],32,(lx,ly,0),'#f0dcb4',.9); D.append(sh)
# --- leaderboard frame on the right wall
LB=(.62,1.62,1.36,.98) # y centre, z centre, w, h
fr2=[(0,0),(0,.030),(.012,.042),(.030,.044),(.044,.036),(.056,.040),(.072,.028),(.080,.010),(.080,0)]
f=frame('x',X1,-1,LB[0]-LB[2]/2,LB[0]+LB[2]/2,LB[1]-LB[3]/2,LB[1]+LB[3]/2,None,fr2); paint(f,srgb('#b07d3a'),.34,1); D.append(f)
D.append(tube('pl',[(X1,LB[0],2.30),(X1-.10,LB[0],2.34),(X1-.17,LB[0],2.31)],.008,8,'#a87b3a',.3,1)); D.append(tube('pl2',[(X1-.17,LB[0]-.28,2.30),(X1-.17,LB[0]+.28,2.30)],.022,12,'#a87b3a',.3,1))
# --- bookshelf on the front wall (left of door)
sx0,sx1,sy,sd=-2.62,-1.30,Y0+.02,.30; SW=srgb('#4d2f1c'); ym=sy+sd/2
bxs=[((sx0,ym,1.02),(.035,sd,2.04)),((sx1,ym,1.02),(.035,sd,2.04)),(((sx0+sx1)/2,sy+.008,1.02),(sx1-sx0,.016,2.0)),(((sx0+sx1)/2,ym+.01,2.055),(sx1-sx0+.10,sd+.05,.045)),(((sx0+sx1)/2,ym,.05),(sx1-sx0,sd,.10))]
zs=[.115,.52,.90,1.28,1.66]
for z in zs: bxs.append((((sx0+sx1)/2,ym,z),(sx1-sx0-.03,sd-.01,.026)))
for c,s in bxs: add('vc',box('sf',c,s,.004,1,SW,.42))
pal=['#7a2326','#2f4a3c','#b08a4a','#23344d','#8c5a34','#d8c8a6','#5b2a3a','#3d3a34','#9a4a2c','#50663f','#c9b283','#1f3a38']
for zi,z in enumerate(zs):
    x=sx0+.03; top=(zs+[2.03])[zi+1]-z-.05
    while x<sx1-.09:
        if random.random()<.10: x+=random.uniform(.05,.16); continue
        w=random.uniform(.018,.046); h=min(top,random.uniform(.19,.30)); d=random.uniform(.15,.21); col=srgb(random.choice(pal)); 
        if x+w>sx1-.03: break
        o=box('b',(x+w/2,sy+.03+d/2,z+.013+h/2),(w*.96,d,h),.0025,1,col,.55,rot=(0,random.choice([0,0,0,0,.05,-.04]),0)); add('vc',o)
        if random.random()<.6: 
            for q in (.2,.78): add('vc',box('g',(x+w/2,sy+.03+d,z+.013+h*q),(w*.9,.0022,.007),0,1,'#c89b4b',.35,1))
        x+=w+.001
# --- two framed winter prints right of the door
for (cx,cz,w,h,kind) in ((1.45,1.72,.46,.60,0),(2.28,1.72,.46,.60,1)):
    f=frame('y',Y0,1,cx-w/2,cx+w/2,cz-h/2,cz+h/2,None,[(0,0),(0,.022),(.010,.028),(.026,.024),(.03,0)]); paint(f,srgb('#a57a3c'),.35,1); D.append(f)
    add('vc',quad('mat',(cx+w/2,Y0+.006,cz-h/2),(cx-w/2,Y0+.006,cz-h/2),(cx-w/2,Y0+.006,cz+h/2),(cx+w/2,Y0+.006,cz+h/2),srgb('#efe7d6')))
    sk=quad('sky',(cx+w*.37,Y0+.008,cz-h*.38),(cx-w*.37,Y0+.008,cz-h*.38),(cx-w*.37,Y0+.008,cz+h*.38),(cx+w*.37,Y0+.008,cz+h*.38),srgb('#7f95a3')); ca=sk.data.color_attributes['Col']
    for i,cc in enumerate(('#dfe3df','#dfe3df','#4e6a80','#4e6a80')): ca.data[i].color=(*srgb(cc),1)
    add('vc',sk)
    r=random.Random(kind+3)
    for k in range(7):
        xx=cx+(-.32+.64*k/6)*w+r.uniform(-.01,.01); hh=h*r.uniform(.22,.44); zb=cz-h*.38
        for t in range(3): 
            zz=zb+hh*(.12+t*.26); ww=hh*(.30-.08*t); add('vc',mesh('pt',[(xx+ww/2,Y0+.010+.001*k,zz),(xx-ww/2,Y0+.010+.001*k,zz),(xx,Y0+.010+.001*k,zz+hh*.40)],[(0,1,2)],smooth=False)); paint(G['vc'][-1],srgb(['#27403a','#35524a','#1f342f'][k%3]),.9)
# coat hooks bench? keep the entry clear: door mat
add('knit',paint(box('mat',(.1,Y0+.36,.008),(.86,.46,.014),.004,1),srgb('#6b5236'),.95)); uvbox(G['knit'][-1],.35)
# ---- stockings
def stocking(x,z,seed,col,flip=1,scale=1.0):
    out=[(0,0),(.062,0),(.066,-.10),(.070,-.17),(.082,-.215),(.112,-.236),(.140,-.262),(.146,-.292),(.128,-.318),(.090,-.322),(.045,-.310),(.004,-.288),(-.018,-.245),(-.014,-.18),(-.006,-.10)]
    out=[(a*scale*flip,b*scale) for a,b in out]; n=len(out)
    cx=sum(p[0] for p in out)/n; cz=sum(p[1] for p in out)/n
    # medial inflate
    rings=6; vs=[];fs=[];uv=[]
    mid=[(.031*flip*scale,-.0),(.031*flip*scale,-.0),(.030*flip*scale,-.10*scale),(.031*flip*scale,-.17*scale),(.035*flip*scale,-.225*scale),(.075*flip*scale,-.268*scale),(.09*flip*scale,-.28*scale),(.095*flip*scale,-.29*scale),(.09*flip*scale,-.29*scale),(.08*flip*scale,-.285*scale),(.05*flip*scale,-.27*scale),(.032*flip*scale,-.24*scale),(.030*flip*scale,-.225*scale),(.029*flip*scale,-.17*scale),(.029*flip*scale,-.10*scale)]
    for side in (1,-1):
        for k in range(rings+1):
            t=k/rings
            for i in range(n):
                px=out[i][0]*(1-t)+mid[i][0]*t; pz=out[i][1]*(1-t)+mid[i][1]*t; h=.026*scale*math.sqrt(1-(1-t)**2)
                vs.append((x+px,2.0-side*h-.012,z+pz)); uv.append((px/.26,pz/.26))
        o0=0 if side==1 else (rings+1)*n
        for k in range(rings):
            for i in range(n):
                if i==0: pass
                a=o0+k*n+i;b=o0+k*n+(i+1)%n; q=(a,b,b+n,a+n); fs.append(q if side==1 else q[::-1])
    o=mesh('sock',vs,fs,uv); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    paint(o,srgb(col),.95); add('knit',o)
    c=[]
    for a in range(24):
        an=a/24*2*math.pi; c.append((x+(.031+.040*math.cos(an))*scale*flip,1.988+.030*scale*math.sin(an)))
    vs=[];fs=[];uv=[]; pr=[(0,.018),(.010,.022),(.015,.005),(.015,-.040),(.010,-.056),(0,-.050)]
    for a in range(24):
        an=a/24*2*math.pi
        for (r,zz) in pr: vs.append((c[a][0]+r*scale*math.cos(an)*flip,c[a][1]+r*scale*math.sin(an),z+zz*scale)); uv.append((a/24*1.0,zz/.2))
    m=len(pr)
    for a in range(24):
        for j in range(m-1): fs.append((a*m+j,((a+1)%24)*m+j,((a+1)%24)*m+j+1,a*m+j+1))
    q=mesh('cuff',vs,fs,uv); recalc(q); paint(q,srgb('#efe6d6'),.95); add('knit',q)
    D.append(tube('lp',[(x+.0*flip,1.985,z+.02),(x+.0*flip-.01,1.985,z+.055),(x+.012*flip,1.985,z+.05),(x+.010*flip,1.985,z+.02)],.004,5,'#efe6d6',.8))
stocking(.10,1.085,1,'#a3191f',1,1.08); stocking(1.97,1.085,2,'#a3191f',-1,1.08)
print({k:(len(v),sum(tris(o) for o in v)) for k,v in G.items()},'dyn',len(D),sum(tris(o) for o in D))
bpy.context.view_layer.update()
A={k:cat([arrays(ensure_uv(o)) for o in v]) for k,v in G.items() if v}
# stone uv in metres
for k in ('stone','st2'):
    for o in G[k]: uvbox(o,1.15)
    A[k]=cat([arrays(o) for o in G[k]])
pickle.dump(dict(A=A,D=cat([arrays(ensure_uv(o)) for o in D])),open(OUT+'/room.pkl','wb'))
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/room_geo.blend')
