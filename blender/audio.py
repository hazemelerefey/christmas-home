# every sound is synthesised here, so there is nothing to license.
# rules of the mix: no hard attacks, nothing bright above 5 kHz, quiet beds that never repeat audibly (crackles are scattered live by the app)
import numpy as np, json, subprocess, os
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR=44100; rng=np.random.default_rng(11); O='/home/user/xmas/web/public/a/'
def bp(x,lo,hi,o=2): 
    s=butter(o,[lo/(SR/2),min(.99,hi/(SR/2))],'band',output='sos'); return sosfilt(s,x)
def lp(x,f,o=2): return sosfilt(butter(o,f/(SR/2),'low',output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f/(SR/2),'high',output='sos'),x)
def env(n,a,d,p=1): t=np.arange(n)/SR; return np.minimum(1,t/max(a,1e-5))*np.exp(-np.maximum(0,t-a)/d)**p
def N(s): return int(s*SR)
def noise(n): return rng.normal(size=n)
def st(x,pan=0.,w=0): # mono -> stereo with tiny ear delay
    a=(pan+1)*np.pi/4; d=int(abs(pan)*.0006*SR); L=x*np.cos(a)*1.414; R=x*np.sin(a)*1.414
    if d: 
        if pan>0: L=np.r_[np.zeros(d),L[:-d]]
        else: R=np.r_[np.zeros(d),R[:-d]]
    return np.stack([L,R],1)
def room(x,t=.35,mix=.12,dark=3500): # small warm room reverb
    n=N(t*2.2); ir=np.stack([lp(noise(n),dark) for _ in range(2)],1)*np.exp(-np.arange(n)/SR/t*3)[:,None]; ir[:N(.004)]=0; ir/=np.sqrt((ir**2).sum(0)); y=np.pad(x,((0,n),(0,0))); w=np.stack([fftconvolve(x[:,c],ir[:,c]) for c in (0,1)],1); w=w[:len(y)] if len(w)>=len(y) else np.pad(w,((0,len(y)-len(w)),(0,0))); return y+w*mix
def nrm(x,db): p=np.abs(x).max(); return x/p*10**(db/20)
def modes(fs,ds,am,n): t=np.arange(n)/SR; return sum(a*np.sin(2*np.pi*f*t+rng.random()*6)*np.exp(-t/d) for f,d,a in zip(fs,ds,am))
def loop(x,xf): # equal power crossfade so the loop has no seam
    k=N(xf); a,b=x[:k].copy(),x[-k:].copy(); t=np.linspace(0,np.pi/2,k)[:,None]; y=x[:-k].copy(); y[:k]=a*np.sin(t)+b*np.cos(t); return y
S={}
def g(n,c,s): t=np.arange(n)/SR; return np.exp(-.5*((t-c)/s)**2)           # smooth bump, no click
def soft(x,ms=4): k=N(ms/1000); x=x.copy(); sh=(-1,)+(1,)*(x.ndim-1); x[:k]*=(np.sin(np.linspace(0,np.pi/2,k))**2).reshape(sh); k=min(len(x),N(.03)); x[-k:]*=np.linspace(1,0,k).reshape(sh); return x
def tilt(n,db_oct,lo=40,hi=9000): # noise with a steady downward slope, the shape of calm natural sound
    X=np.fft.rfft(noise(n)); f=np.maximum(np.fft.rfftfreq(n,1/SR),1); X*=(f/500)**(db_oct/6.02); X[(f<lo)|(f>hi)]=0; x=np.fft.irfft(X,n); return x/np.sqrt((x**2).mean())
def slow(n,hz): x=lp(noise(n+N(2)),hz)[N(2):]; x-=x.min(); return x/x.max()
def rms(x,db): return x/np.sqrt((x**2).mean())*10**(db/20)
def cap(x,db): p=10**(db/20); return np.tanh(x/p*.9)*p/.9*.95              # rounds off rare peaks
# --- fire: a soft breathing glow of air. crackles are separate so they never loop
n=N(20); fl=.55+.45*slow(n,2.2)*(.6+.4*slow(n,7)); gl=.5+.5*slow(n,.35); mid=tilt(n,-5.2,60,5200); L=[]
for c in range(2): L.append((.72*mid+.5*tilt(n,-5.2,60,5200))*fl*gl+.10*bp(noise(n),900,3200)*fl**2*gl)
S['fire']=(rms(loop(np.stack(L,1),3.0),-27),1)
# --- crackles: small dry ticks of wood, rounded and far enough away
def tick1(f,amp):
    m=N(.03); x=np.zeros(m); x[:N(.0007)]=np.hanning(N(.0007))*rng.choice([-1,1]); y=np.zeros(m)
    for q in (1,1.62,.58): y+=fftconvolve(x,modes([f*q*rng.uniform(.9,1.1)],[rng.uniform(.0012,.004)],[1],m))[:m]*rng.uniform(.3,1)
    y+=bp(noise(m),f*.5,f*1.4)*env(m,.0008,.0022)*.05*np.abs(y).max(); return y/np.abs(y).max()*amp
for k in range(14):
    n=N(.42); x=np.zeros((n,2)); q=1+int(rng.integers(0,6)) if k<10 else int(rng.integers(6,12)); at=.004
    for j in range(q):
        i=N(at); y=tick1(rng.uniform(700,2900),(rng.random()**1.6*.8+.2)*(1-.6*j/q)); x[i:i+len(y)]+=st(y,rng.uniform(-.35,.35)); at=min(.30,at+rng.exponential(.026))
    x=np.stack([lp(x[:,c],4200) for c in (0,1)],1); S[f'crk{k}']=(nrm(soft(room(x,.22,.22,2600),1),-19),0)
# a log settling: low, woody, rare
for k in range(3):
    n=N(.8); x=modes([92+14*k,171,248,392],[.07,.05,.035,.02],[1,.7,.45,.25],n)*(1-np.exp(-np.arange(n)/SR/.006))+lp(noise(n),900)*g(n,.05,.03)*.25
    for j in range(7): y=tick1(rng.uniform(420,1300),.10*rng.random()); i=N(.05+rng.random()*.3); x[i:i+len(y)]+=y
    S[f'log{k}']=(nrm(soft(room(st(lp(x,1800),.1*(k-1)),.4,.25,1800),4),-20),0)
# --- wind: slow and dark, more like breath than weather
n=N(18); a,b=slow(n,.22),slow(n,.16); W=[]
for c in range(2): W.append(bp(tilt(n,-3,60,3000),110,380)*(.45+.8*a)+bp(tilt(n,-3,60,3000),300,820)*np.roll(b,N(.35)*c)**2*.8)
S['wind']=(rms(loop(np.stack(W,1),3.5),-29),1)
# --- the hush of a room at night
n=N(9); S['room']=(rms(loop(np.stack([tilt(n,-7,60,1800) for _ in range(2)],1),2),-44),1)
# --- clock: felted, only heard when you stand near it
for f,nm in ((980,'tick'),(760,'tock')):
    n=N(.16); x=modes([f,f*1.48,310],[.007,.004,.016],[.6,.25,.8],n)*(1-np.exp(-np.arange(n)/SR/.0012))+bp(noise(n),700,2600)*g(n,.003,.0016)*.35; S[nm]=(nrm(soft(room(st(lp(x,2600),.1),.25,.2,2200),1),-27),0)
# --- footsteps: soft soles. heel, roll and toe as rounded bumps of dark noise
def step(kind,k):
    r=lambda a,b: rng.uniform(a,b)
    if kind=='wood':
        n=N(.38); h=r(.020,.026); to=h+r(.085,.115)
        x=lp(noise(n),r(300,380))*g(n,h,r(.0075,.010))*2.4+modes([r(88,102),r(150,175),r(225,262)],[.030,.022,.014],[.55,.40,.22],n)*(1-np.exp(-np.arange(n)/SR/.010))*np.exp(-np.arange(n)/SR/.06)
        x+=lp(noise(n),r(420,520))*g(n,to,r(.011,.015))*1.0+bp(noise(n),500,1700)*g(n,(h+to)/2,.030)*.10
    elif kind=='rug':
        n=N(.40); h=r(.030,.038); to=h+r(.10,.13); x=lp(noise(n),r(170,220))*g(n,h,.016)*3+lp(noise(n),240)*g(n,to,.020)*1.6+bp(noise(n),600,2200)*g(n,(h+to)/2,.05)*.09
    else:
        n=N(.50); x=np.zeros(n)
        for c,s,a,q in ((.060,.026,1,150),(.205,.034,.75,170)):
            for j in range(q):
                i=int(np.clip(rng.normal(c,s),.002,.46)*SR); m=N(r(.003,.009)); x[i:i+m]+=(noise(m)*np.hanning(m)*r(.2,1)*a)[:max(0,n-i)]
        x=bp(x,350,2700)+.7*lp(noise(n),240)*(g(n,.060,.020)+.6*g(n,.205,.024))
    return x
for kd,db in (('wood',-24),('rug',-27),('snow',-24)):
    for k in range(6): S[f'{kd}{k}']=(nrm(soft(room(st(step(kd,k),(-.12 if k%2 else .12)),.26 if kd!='snow' else .05,.16 if kd!='snow' else .02,2200),5),db),0)
# --- cushions, chair, clothes
def cloth(sec,c,s,lo=350,hi=2400): n=N(sec); return bp(tilt(n,-3),lo,hi)*g(n,c,s)*(.7+.3*slow(n,18))
n=N(.95); S['cushion']=(nrm(soft(room(st(cloth(.95,.22,.10)+lp(noise(n),170)*g(n,.26,.055)*2.2+bp(noise(n),500,1500)*g(n,.52,.14)*.10),.25,.12,2200),6),-22),0)
n=N(1.3); t=np.arange(n)/SR; cr=sum(np.sin(2*np.pi*np.cumsum(f0*(1+.05*np.sin(t*7)))/SR)*a for f0,a in ((142,1),(286,.4),(431,.2)))*g(n,.50,.12)*(.5+.5*np.abs(np.sin(t*47)))
S['chair']=(nrm(soft(room(st(cloth(1.3,.26,.12,300,1900)+lp(noise(n),160)*g(n,.33,.07)*2.4+lp(cr,900)*.10),.3,.14,2000),6),-21),0)
S['rise']=(nrm(soft(room(st(cloth(.8,.20,.09)),.22,.12,2400),6),-26),0)
# --- wrapping paper and ribbon, close and light
def paper(sec,dens,k):
    n=N(sec); x=np.zeros(n+N(.05)); e=np.hanning(int(n*1.15))[:n]**.8*(.6+.4*slow(n,9))
    for j in range(int(dens*sec)): i=int(rng.random()*n); m=N(rng.uniform(.001,.006)); f=rng.uniform(1100,4300); q=np.sin(2*np.pi*f*np.arange(m)/SR+rng.random()*6)*np.hanning(m)*rng.random()**3*e[i]; x[i:i+m]+=q
    return lp(bp(x,600,5000),4600)+bp(np.pad(noise(n)*e,(0,N(.05))),1200,3600)*.05
for k,(s_,d) in enumerate(((.55,1100),(.42,1200),(.8,950),(.3,1300))): S[f'paper{k}']=(nrm(soft(room(st(paper(s_,d,k),rng.uniform(-.25,.25)),.12,.08,3500)),-24),0)
for k in range(2): n=N(.55); S[f'ribbon{k}']=(nrm(soft(room(st(bp(noise(n),1300+300*k,3600)*np.hanning(n)**1.4,.15-.3*k),.12,.08,3500)),-31),0)
# --- felt mallets on warm metal, for stars, lights and greetings
def felt(f,d,n): t=np.arange(n)/SR; return (np.sin(2*np.pi*f*t)*np.exp(-t/d)+.22*np.sin(2*np.pi*2*f*t+.4)*np.exp(-t/d*2.2)+.07*np.sin(2*np.pi*3.01*f*t)*np.exp(-t/d*4)+.02*np.sin(2*np.pi*5.4*f*t)*np.exp(-t/d*9))*(1-np.exp(-t/.007))
for k,f in enumerate((523.25,587.33,659.25,783.99,880.0)): n=N(2.0); S[f'star{k}']=(nrm(room(st(felt(f,.55,n),.08*(k-2)),.9,.30,2600),-23),0)
def run(notes,sec,d,db,pan=.15):
    n=N(sec); x=np.zeros((n,2))
    for k,(f,at) in enumerate(notes): i=N(at); x[i:]+=st(felt(f,d,n-i)*(1-.08*k),-.3+pan*k)
    return (nrm(room(x,1.1,.34,2600),db),0)
S['light']=run(((392,0),(523.25,.14),(659.25,.28),(783.99,.44)),3.0,.8,-21); S['hello']=run(((523.25,0),(783.99,.16)),2.2,.6,-24); S['bye']=run(((659.25,0),(440,.18)),2.0,.55,-27); S['msg']=run(((880,0),),1.2,.22,-29)
S['note']=(nrm(room(st(felt(523.25,1.1,N(3.2))),1.3,.36,2400),-22),0) # one key of the music box, pitched by the app
n=N(1.4); x=np.zeros((n,2))
for h_ in (0,.20,.40):
    for j in range(12): f=rng.uniform(1700,3300); i=N(h_+.01+abs(rng.normal(0,.014))); x[i:]+=st(modes([f,f*1.51],[.09,.04],[1,.3],n-i)*(1-np.exp(-np.arange(n-i)/SR/.002)),rng.uniform(-.5,.5))*(.5+.5*rng.random())
S['sleigh']=(nrm(room(np.stack([lp(x[:,c],4200) for c in (0,1)],1),.6,.25,3000),-27),0)
# a gift is set down
n=N(.7); x=lp(noise(n),380)*g(n,.018,.007)*2+modes([96,152,221],[.05,.035,.022],[.8,.6,.35],n)*(1-np.exp(-np.arange(n)/SR/.006))+bp(noise(n),900,3000)*g(n,.09,.05)*.05; S['land']=(nrm(soft(room(st(x),.35,.2,2200)),-19),0)
# --- door: a brass latch and a breath of cold air, no squeal
n=N(1.6); lat=modes([640,1010,1490],[.018,.012,.007],[.8,.5,.25],n)*(1-np.exp(-np.arange(n)/SR/.0015)); y=lat*.5; i=N(.11); y[i:]+=lat[:-i]*.35; y+=bp(tilt(n,-3),160,1100)*g(n,.75,.30)*.10+lp(noise(n),180)*g(n,.20,.05)*.6; S['open']=(nrm(soft(room(st(lp(y,3000),-.1),.4,.22,2200),2),-24),0)
n=N(1.0); x=lp(noise(n),240)*g(n,.030,.012)*2.6+modes([82,131,204],[.07,.05,.03],[.8,.6,.3],n)*(1-np.exp(-np.arange(n)/SR/.008)); i=N(.10); x[i:]+=lat[:n-i]*.22; S['close']=(nrm(soft(room(st(lp(x,2600)),.45,.25,2000)),-20),0)
# --- interface: fingertips on felt
for k,f in enumerate((330,415)): n=N(.12); S[f'tap{k}']=(nrm(soft(st((modes([f,f*2],[.016,.007],[1,.18],n)*(1-np.exp(-np.arange(n)/SR/.003))+lp(noise(n),900)*g(n,.006,.003)*.25)),2),-28),0)
n=N(.6); S['whoosh']=(nrm(st(bp(tilt(n,-3),180,900)*np.hanning(n)**2),-32),0)
n=N(1.0); S['match']=(nrm(soft(room(st(bp(tilt(n,-3),900,3800)*(g(n,.07,.03)+.5*g(n,.20,.09)+.12*np.exp(-np.maximum(0,np.arange(n)/SR-.25)/.25))*(.7+.3*slow(n,20)),.1),.25,.1,3000),8),-27),0)
# pack
gap=N(.06); buf=[np.zeros((N(.06),2))]; at=N(.06); J={}
for k,(x,lp_) in S.items(): J[k]=[round(at/SR,5),round(len(x)/SR,5),lp_]; buf+= [x,np.zeros((gap,2))]; at+=len(x)+gap
a=np.clip(np.concatenate(buf),-1,1); import wave
w=wave.open('/tmp/s.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a*32767).astype('<i2').tobytes()); w.close()
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/s.wav','-c:a','libmp3lame','-q:a','6','-joint_stereo','1',O+'sounds.mp3'],check=True)
# mp3 adds encoder delay: measure it so offsets stay exact
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',O+'sounds.mp3','-f','f32le','-ac','2','-ar',str(SR),'/tmp/d.raw'],check=True); d=np.fromfile('/tmp/d.raw','<f4').reshape(-1,2); m=min(len(d),len(a),N(25)); c=fftconvolve(d[:m,0],a[:m,0][::-1]); lag=int(np.argmax(c))-(m-1); print('lag',lag,'len',len(a)/SR,os.path.getsize(O+'sounds.mp3')//1024,'KB')
json.dump({'lag':lag/SR,'s':J},open(O+'sounds.json','w'))
