# Hangs each garment on the body in every pose and keeps the results. sew.py <piece> [level]
import sys; from tailor import *
OUT = '/home/user/xmas/build/person/'; name = sys.argv[1]; LV = int(sys.argv[2]) if len(sys.argv) > 2 else 1; body = lambda M: RIG.skin(V, RIG.W, M)
def ready(cut, solids0, gap=.006):
    P, R, F, W, T = cut; Q = outside(P, solids0, gap); R = R + (Q - P); T0 = T
    for _ in range(LV): R_, _, _, _ = subdivide(R, F, W, T); Q, F, W, T = subdivide(Q, F, W, T); R = R_
    return Q, R, F, W, T
def noarms(F): a = [RIG.ix[b + d] for b in ('arm', 'fore', 'twist', 'hand', 'thumb', 'thumb2', 'fing', 'fing2') for d in ('.L', '.R')]; w = TW[:, a].sum(1); return np.array([q for q in F if w[q].max() < .5])
sh = np.load(OUT + 'shoe_derby.npz'); SP = np.vstack([sh['P'], sh['P'] * [-1, 1, 1]]); SF = np.vstack([sh['F'], np.where(sh['F'][:, ::-1] >= 0, sh['F'][:, ::-1] + len(sh['P']), -1)]); SF = [[i for i in q if i >= 0] for q in SF.tolist()]; SW = np.zeros((len(SP), len(BONES))); SW[:len(sh['P']), RIG.ix['foot.L']] = 1; SW[len(sh['P']):, RIG.ix['foot.R']] = 1; shoes = lambda M: RIG.skin(SP, SW, M)
def nofeet(F): w = TW[:, [RIG.ix[b + d] for b in ('foot', 'toe') for d in ('.L', '.R')]].sum(1); return np.array([q for q in F if w[q].max() < .9])
def T_vert(F, T, n): t = np.zeros(n, int); t[F.ravel()] = np.repeat(T, 4); return t
def ringpin(P, F, top=True, w=(1, .6)):
    l = max(loops(F), key=lambda l: P[l, 1].mean()); p = np.zeros(len(P)); p[l] = w[0]; nb = np.array([q for q in F if set(q) & set(l)]).ravel(); p[nb] = np.maximum(p[nb], w[1]); return p
BOT = dict(trousers=dict(cut=dict(thigh=.156, knee=.128, hemr=.108, hem=.110, long=1.13, seat=(.222, .168))), shorts=dict(cut=dict(thigh=.160, knee=.150, hemr=.150, hem=.440, long=1.06, seat=(.222, .168), low=.47)), joggers=dict(cut=dict(thigh=.150, knee=.122, hemr=.060, hem=.125, long=1.16, seat=(.222, .168)), rib=(.165, .74)))
FULL = dict(hem=((0, 22, 60, 95, 130, 180), (.750, .742, .800, .848, .780, .728)))
TOP = dict(shirt=dict(cut=dict(neck=4, chest=(.292, .212), arm=(.124, .100), cuff=.043, long=1.15, drop=.15, gather=.06, split=.965, open_=1.435, **FULL)),
           tee=dict(cut=dict(neck=4, sleeve=9, chest=(.288, .206), arm=(.122, .122), cuff=0, long=1.04, drop=.13, gather=0, hem=((0, 180), (.800, .780)))),
           sweater=dict(cut=dict(neck=4, chest=(.296, .214), arm=(.122, .104), cuff=.046, long=1.14, drop=.17, gather=.07, hem=((0, 180), (.850, .840))), rib=(.915, .86), sim=dict(mass=.42, bend=5., stiff=16)),
           jacket=dict(cut=dict(neck=4, chest=(.312, .228), arm=(.128, .108), cuff=.052, long=1.10, drop=.13, gather=.05, split=2., wide_=.0, hem=((0, 180), (.790, .780))), sim=dict(mass=.45, bend=7., stiff=26), apart=.035))
part = sys.argv[3] if len(sys.argv) > 3 else 'stand'
if name in BOT:
    B = BOT[name]; P, R, F, W, T = ready(legs(**B['cut']), [bvh(V, noarms(BODY))])
    if 'rib' in B: # the elastic at the ankle
        for s in (1, -1): m = (R[:, 0] * s > 0) & (P[:, 1] < B['rib'][0]); c = R[m].mean(0); R[m] = np.where([True, False, True], c + (R[m] - c) * B['rib'][1], R[m])
    keys = keyline([(10, 'cut', 'cut'), (22, 'cut', 'stand'), (22, 'stand', 'stand'), (46, 'stand', 'sit'), (22, 'sit', 'sit')]); S = Sim(P, F, W, [(nofeet(noarms(BODY)), body, .004), (SF, shoes, .003)], keys, pins=ringpin(P, F), rest=R, mass=.3, bend=4, stiff=35); r = S.run({54: 'stand', 122: 'sit'}, say=18); np.savez(OUT + f'{name}{LV}.npz', F=F, W=W, T=T, cut=P, rest=R, **r)
else:
    G = TOP[name]; t = np.load(OUT + 'trousers1.npz'); P, R, F, W, T = ready(top(**G['cut']), [bvh(V, BODY)]); tw = t['W']; tp = RIG.unskin(t['stand'], tw, frame_pose(('stand', 'stand', 0))); ts = RIG.unskin(t['sit'], tw, frame_pose(('sit', 'sit', 0)))
    if 'apart' in G: # an open front hangs a little apart
        for Q in (P, R): m = (abs(Q[:, 0]) < .10) & (Q[:, 2] > .02) & (Q[:, 1] < 1.52); x = Q[m, 0]; Q[m, 0] = np.where(x >= 0, 1, -1) * (np.abs(x) + G['apart'] * (1 - np.abs(x) / .10) * np.clip((1.53 - Q[m, 1]) / .2, .25, 1))
    if 'rib' in G: m = (P[:, 1] < G['rib'][0]) & (np.abs(P[:, 0]) < .33); c = np.array([0, 0, -.008]); R[m] = np.where([True, False, True], c + (R[m] - c) * G['rib'][1], R[m])
    trs = lambda M: RIG.skin(tp + (ts - tp) * np.clip(-(M['hips'][1, 3]) / .46, 0, 1), tw, M)
    so = [(BODY, body, .004 if 'apart' not in G else .009), (t['F'], trs, .003)]; opt = {**dict(mass=.24, bend=1.0, stiff=22, bone='chest'), **G.get('sim', {})}; nk = max(loops(F), key=lambda l: P[l, 1].mean()); neck = np.zeros(len(P)); nk = [i for i in nk if P[i, 1] > 1.46]; neck[nk] = .8; nb = np.array([q for q in F if set(q) & set(nk)]).ravel(); neck[nb] = np.maximum(neck[nb], .3)
    if part == 'stand': S = Sim(P, F, W, so, keyline([(8, 'cut', 'cut'), (22, 'cut', 'stand'), (24, 'stand', 'stand'), (30, 'stand', 'sit'), (22, 'sit', 'sit')]), pins=neck, rest=R, **opt); r = S.run({54: 'stand', 106: 'sit'}, say=15)
    else: # hands go to the pockets while the hem is held up, then it falls over the wrists
        U = P.copy(); lo = (P[:, 1] < 1.07) & (np.abs(P[:, 0]) < .34) & (T_vert(F, T, len(P)) < 2); U[lo, 1] = 1.07 + (P[lo, 1] - 1.07) * .16; k = np.clip((1.07 - P[lo, 1]) / .08, 0, 1); U[lo, 0] *= 1 - .16 * k; hold = neck.copy(); hold[lo & (P[:, 1] < 1.04)] = 1
        S = Sim(U, F, W, so, keyline([(6, 'cut', 'cut'), (26, 'cut', 'pockets'), (6, 'pockets', 'pockets')]), pins=hold, rest=R, **opt); q = S.run({38: 'a'}, say=19)['a']; M = frame_pose(('pockets', 'pockets', 0))
        S = Sim(q, F, W, so, [(1, M), (60, M)], pins=neck, rest=R, **{**opt, 'ramp': 3}); r = {'pockets': S.run({60: 'pockets'}, say=20)['pockets'], 'held': q}
    np.savez(OUT + f'{name}{LV}_{part}.npz', F=F, W=W, T=T, cut=P, rest=R, **r)
