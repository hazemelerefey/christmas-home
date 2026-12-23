# room arrays + dressing + tree -> glb files (no blender needed)
import sys; sys.path.insert(0,'/home/user/xmas/blender')
import numpy as np, pickle, json
from glb import *
O='/home/user/xmas/build/'
R=pickle.load(open(O+'room_uv_2048.pkl','rb')); d=pickle.load(open(O+'room.pkl','rb'))
R.pop('mo'); R.pop('st2'); VL=pickle.load(open(O+'vlight.pkl','rb')); LR=json.load(open('/home/user/xmas/web/public/a/lm.json'))
q=pickle.load(open(O+'dress.pkl','rb'))
def smooth(a,v):
    # average the light over shared edges, twice, within the same facing
    P=a['P']; key=np.round(P*2000).astype(np.int64); _,inv=np.unique(np.c_[key,np.round(a['N']*3).astype(int)],axis=0,return_inverse=True); inv=inv.ravel(); n=inv.max()+1
    s=np.zeros((n,3)); c=np.zeros(n); np.add.at(s,inv,v); np.add.at(c,inv,1); s/=c[:,None]; T=inv[a['T']]
    for _ in range(2):
        q=s*2; w=np.full(n,2.)
        for i,j in((0,1),(1,2),(2,0)): np.add.at(q,T[:,i],s[T[:,j]]); np.add.at(q,T[:,j],s[T[:,i]]); np.add.at(w,T[:,i],1); np.add.at(w,T[:,j],1)
        s=q/w[:,None]
    return s[inv]
def vlight(k):
    a=d['A'][k]; S,F,T=[smooth(a,VL[(k,l)]) for l in('static','fire','tree')]; L=(S@np.array([.25,.6,.15]))[:,None]; S=S*.72+L*.28*np.array([1.06,1.,.92]); FC=np.array([1,.46,.13]); f=(F/FC).mean(1)*.5+F[:,0]*.5; e=lambda x,r:np.sqrt(np.clip(x/r,0,1))
    return np.c_[e(S,LR[0]),e(f,LR[1])],e(T.mean(1),LR[2])
g=GLB()
def clip01(M): return np.c_[M[:,0],M[:,1],np.clip(M[:,2],0,1),(M[:,2]<0)*1.0]
for k,a in R.items():
    uv=a['UV'] if k in('floor','stone','brick','knit','bark','rug') else None
    g.node(k,[g.prim(yup(a['P']),yup(a['N']),a['T'],uv,np.c_[a['L'][:,0],a['L'][:,1]],a['C'] if k not in('floor','stone','rug','brick') else None,{'_PBR':clip01(a['M'])} if k in('vc',) else None,k)])
for k,nm in(('mo','mould'),('st2','carved')):
    a=d['A'][k]; la,lt=vlight(k); M=np.c_[a['M'][:,0],a['M'][:,1],np.zeros(len(lt)),lt]; g.node(nm,[g.prim(yup(a['P']),yup(a['N']),a['T'],a['UV'] if k=='st2' else None,None,a['C'] if k=='mo' else None,{'_LV':la,'_PBR':M},nm)])
D=cat([d['D'],q['D']]); g.node('dyn',[g.prim(yup(D['P']),yup(D['N']),D['T'],None,None,D['C'],{'_PBR':clip01(D['M'])},'dyn')])
E=q['E']; g.node('lit',[g.prim(yup(E['P']),yup(E['N']),E['T'],None,None,E['C'],None,'lit')])
f=q['fol']; g.node('garland',[g.prim(yup(f['P']),yup(f['N']),f['T'],f['UV'],None,None,{'_AT':np.c_[f['AO'],f['TIP']]},'fol')])
g.save(O+'room.glb')
t=np.load(O+'tree_np.npz'); F=t['F']; T=np.concatenate([F[:,[0,1,2]],F[:,[0,2,3]]])
g=GLB(); g.node('foliage',[g.prim(yup(t['V']),yup(t['N']),T,t['UV'],None,None,{'_AT':np.c_[t['AO'],t['TIP']],'_GLOW':t['G']},'fol')])
# branches + wire as thin 3/4 sided tubes
def tubes(paths,r,seg):
    V=[];Nn=[];Tt=[];o=0
    for P in paths:
        P=np.array(P,float); n=len(P)
        for i in range(n):
            tt=P[min(i+1,n-1)]-P[max(0,i-1)]; tt/=np.linalg.norm(tt)+1e-9; a=np.cross(tt,[0,0,1.]); 
            if np.linalg.norm(a)<1e-3: a=np.array([1.,0,0])
            a/=np.linalg.norm(a); b=np.cross(tt,a); rr=r(P,i,n)
            for k in range(seg): an=k/seg*6.283; dd=a*math.cos(an)+b*math.sin(an); V.append(P[i]+dd*rr); Nn.append(dd)
        for i in range(n-1):
            for k in range(seg): x=o+i*seg+k;y=o+i*seg+(k+1)%seg; Tt+=[(x,y,y+seg),(x,y+seg,x+seg)]
        o+=n*seg
    return np.array(V),np.array(Nn),np.array(Tt)
import math
br=json.load(open(O+'branches.json')); V,N,Ti=tubes([b[:4] for b in br]+[[(0,0,z) for z in np.linspace(0,2.2,7)]],lambda P,i,n:(.010*(1-i/n)+.002) if n==4 else .048*(1-i/n)+.006,4)
g.node('wood',[g.prim(yup(V),yup(N),Ti,None,None,np.tile([.075,.045,.026,1],(len(V),1)),{'_PBR':np.tile([.9,0,0,0],(len(V),1))},'vc')])
W=t['W']; V,N,Ti=tubes([W],lambda P,i,n:.0021,3); g.node('wire',[g.prim(yup(V),yup(N),Ti,None,None,np.tile([.012,.035,.018,1],(len(V),1)),{'_PBR':np.tile([.5,0,0,0],(len(V),1))},'vc')])
g.save(O+'tree.glb')
fj=json.load(open(O+'flames.json')); y=lambda p:[round(p[0],4),round(p[2],4),round(-p[1],4)]
json.dump({'candles':[y(p) for p in fj['sconce']+fj['mantel']],'tea':[y(p) for p in fj['tea']],'bulbs':[y(p) for p in q['bulb']],'clock':y(q['WC'])},open(O+'points.json','w'))
