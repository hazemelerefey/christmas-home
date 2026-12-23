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
if name.startswith('trousers'):
    fast = len(sys.argv) > 3
    P, R, F, W, T = ready(legs(thigh=.136, knee=.108, hemr=.088, hem=.112, long=1.12), [bvh(V, noarms(BODY))]); keys = keyline([(10, 'cut', 'cut'), (22, 'cut', 'stand'), (22, 'stand', 'stand'), (46, 'stand', 'sit'), (22, 'sit', 'sit')][:3 if fast else 5]); S = Sim(P, F, W, [(nofeet(noarms(BODY)), body, .004), (SF, shoes, .003)], keys, pins=ringpin(P, F), rest=R, mass=.3, bend=float(sys.argv[3]) if fast else 4, stiff=35); r = S.run({54: 'stand', 122: 'sit'}, say=18); np.savez(OUT + f'{name}{LV}' + (sys.argv[3] if fast else '') + '.npz', F=F, W=W, T=T, cut=P, rest=R, **r)
if name.startswith('shirt'):
    t = np.load(OUT + f'trousers1.npz'); tk = {'stand': t['stand'], 'sit': t['sit']}; P, R, F, W, T = ready(top(split=.90), [bvh(V, BODY)]); tw = t['W']; tp = RIG.unskin(t['stand'], tw, frame_pose(('stand', 'stand', 0))); ts = RIG.unskin(t['sit'], tw, frame_pose(('sit', 'sit', 0)))
    trs = lambda M: RIG.skin(tp + (ts - tp) * np.clip(-(M['hips'][1, 3]) / .46, 0, 1), tw, M)
    so = [(BODY, body, .004), (t['F'], trs, .003)]; opt = dict(mass=.22, bend=1.2, stiff=20, bone='chest'); neck = ringpin(P, F, w=(.8, .3)); part = sys.argv[3] if len(sys.argv) > 3 else 'stand'
    if part == 'stand': S = Sim(P, F, W, so, keyline([(8, 'cut', 'cut'), (22, 'cut', 'stand'), (24, 'stand', 'stand'), (30, 'stand', 'sit'), (22, 'sit', 'sit')]), pins=neck, rest=R, **opt); r = S.run({54: 'stand', 106: 'sit'}, say=15)
    else: # hands go to the pockets while the hem is held up, then it falls over the wrists
        U = P.copy(); lo = (P[:, 1] < 1.07) & (T_vert(F, T, len(P)) < 2); U[lo, 1] = 1.07 + (P[lo, 1] - 1.07) * .16; k = np.clip((1.07 - P[lo, 1]) / .08, 0, 1); U[lo, 0] *= 1 - .16 * k; hold = neck.copy(); hold[lo & (P[:, 1] < 1.04)] = 1
        S = Sim(U, F, W, so, keyline([(6, 'cut', 'cut'), (26, 'cut', 'pockets'), (6, 'pockets', 'pockets')]), pins=hold, rest=R, **opt); q = S.run({38: 'a'}, say=19)['a']; M = frame_pose(('pockets', 'pockets', 0))
        S = Sim(q, F, W, so, [(1, M), (60, M)], pins=neck, rest=R, **{**opt, 'ramp': 3}); r = {'pockets': S.run({60: 'pockets'}, say=20)['pockets'], 'held': q}
    np.savez(OUT + f'{name}{LV}_{part}.npz', F=F, W=W, T=T, cut=P, rest=R, **r)
