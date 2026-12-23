# Cuts oversized clothes from the clothing helper, hangs them on the body with a real cloth simulation, in three poses.
import bpy, numpy as np, collections, math, sys, time
import human, look
from pose import *
H = human.load(); V = H['V']; RIG = Rig(H)
faces = lambda g: np.array([[c[0] for c in q] for q in H['F'][g]])
TF = faces('helper-tights'); BODY = faces('body')
qf = collections.defaultdict(list)
for k, q in enumerate(TF):
    for v in q: qf[v].append(k)
def rings(start, n):
    seen = set(start); cur = list(start); out = [set(cur)]
    for _ in range(n): cur = sorted({y for x in cur for q in qf[x] for y in TF[q] if y not in seen}); seen |= set(cur); out.append(set(cur))
    return out
_e = collections.Counter(tuple(sorted((q[i], q[(i + 1) % 4]))) for q in TF for i in range(4)); _b = np.unique([e for e, n in _e.items() if n == 1])
NECK = rings([v for v in _b if V[v, 1] > 1.5], 30); WL = rings([v for v in _b if V[v, 0] > .4], 24); WR = rings([v for v in _b if V[v, 0] < -.4], 24)
# ---- poses: where each limb points
def limb(a, b): return RIG.J[b] - RIG.J[a]
def pose(arm, fore, hand, thigh, shin, toe=8, bend=0, curl=25, head=0, hips=0):
    P = {}; 
    if hips: P['hips'] = rot((1, 0, 0), hips)
    P['spine'] = rot((1, 0, 0), bend * .5); P['chest'] = rot((1, 0, 0), bend * .5); up = P.get('hips', np.eye(3)); top = up @ P['spine'] @ P['chest']; P['head'] = rot((1, 0, 0), head)
    for d, s in (('L', 1), ('R', -1)):
        m = lambda v: np.array([v[0] * s, v[1], v[2]]); f = '.' + d
        lift = max(0, math.degrees(math.atan2(arm[0], -arm[1])) - 20) * .25; C = rot((0, 0, 1), s * lift - s * 3); P['clav' + f] = C; G = top @ C
        ga = aimrot(limb('arm' + f, 'fore' + f), m(arm)); P['arm' + f] = G.T @ ga; gf = aimrot(ga @ limb('fore' + f, 'hand' + f), m(fore)) @ ga; P['fore' + f] = ga.T @ gf; axis = gf @ limb('fore' + f, 'hand' + f); tw = s * hand[1]
        gt = rot(axis, tw * .5) @ gf; P['twist' + f] = gf.T @ gt; gh = rot(axis, tw) @ gf; gh = aimrot(gh @ limb('hand' + f, 'fing' + f), m(hand[0])) @ gh; P['hand' + f] = gt.T @ gh; ax = np.cross(gh.T @ gh @ limb('hand' + f, 'fing' + f), RIG.J['thumb' + f] - RIG.J['hand' + f]) # the palm's own axes
        across = np.cross(limb('hand' + f, 'fing' + f), ax); q = curl * -s; P['fing' + f] = rot(across, curl if (across @ limb('hand' + f, 'thumb' + f)) * 0 + 1 > 0 else -curl); P['fing2' + f] = rot(across, curl * 1.2)
        gl = aimrot(limb('thigh' + f, 'shin' + f), m(thigh)); P['thigh' + f] = up.T @ gl; gs = aimrot(gl @ limb('shin' + f, 'foot' + f), m(shin)) @ gl; P['shin' + f] = gl.T @ gs; P['foot' + f] = gs.T @ rot((0, 1, 0), s * toe)
    return P
POSES = {
    'cut': {},
    'stand': pose((.20, -1, -.04), (.10, -.96, .28), ((.02, -.9, .22), 20), (.055, -1, .02), (.035, -1, -.05), 9),
    'pockets': pose((.46, -1, -.36), (-.22, -.90, .52), ((-.20, -.93, .26), 30), (.055, -1, .02), (.035, -1, -.05), 9, curl=10),
    'sit': pose((.20, -1, .16), (-.06, -.52, 1), ((-.10, -.25, 1), 50), (.13, -.10, 1), (.02, -1, .06), 7, bend=3, curl=28),
}
MOVE = {'sit': (0, -.46, 0)}
def frame_pose(k): # k like ('stand','pockets',.4)
    a, b, t = k; A, B = POSES[a], POSES[b]; out = {}; from mathutils import Matrix
    for n in set(A) | set(B): qa, qb = Matrix(A.get(n, np.eye(3)).tolist()).to_quaternion(), Matrix(B.get(n, np.eye(3)).tolist()).to_quaternion(); out[n] = np.array(qa.slerp(qb, t).to_matrix())
    return RIG.mats(out, np.array(MOVE.get(a, (0, 0, 0))) * (1 - t) + np.array(MOVE.get(b, (0, 0, 0))) * t)

# ---- cutting: a garment is a set of quads from the helper, blown up to the wanted width, then divided
def compact(F, P, W, extra=None):
    u, inv = np.unique(F, return_inverse=True); return inv.reshape(F.shape), P[u], W[u], u
def subdivide(P, F, W, tags): # Catmull-Clark without moving corners much: keeps shape, rounds edges
    n = len(P); E = {}; ef = collections.defaultdict(list)
    for k, q in enumerate(F):
        for i in range(4): e = tuple(sorted((int(q[i]), int(q[(i + 1) % 4])))); E.setdefault(e, len(E)); ef[E[e]].append(k)
    ev = np.array(list(E)); fc = P[F].mean(1); em = P[ev].mean(1); bord = np.array([len(ef[i]) == 1 for i in range(len(ev))]); ep = em.copy()
    for i in np.where(~bord)[0]: ep[i] = (em[i] * 2 + fc[ef[i]].sum(0)) / 4
    val = np.zeros(n); sf = np.zeros((n, 3)); se = np.zeros((n, 3)); ne = np.zeros(n); np.add.at(sf, F.ravel(), np.repeat(fc, 4, 0)); np.add.at(val, F.ravel(), 1); np.add.at(se, ev.ravel(), np.repeat(em, 2, 0)); np.add.at(ne, ev.ravel(), 1); isb = np.zeros(n, bool); isb[ev[bord].ravel()] = 1
    vp = P.copy(); m = ~isb; k = val[m][:, None]; vp[m] = (sf[m] / k + 2 * se[m] / ne[m][:, None] + (k - 3) * P[m]) / k; sb = np.zeros((n, 3)); np.add.at(sb, ev[bord].ravel(), np.repeat(em[bord], 2, 0)); vp[isb] = P[isb] * .5 + sb[isb] * .25
    NP = np.vstack([vp, ep, fc]); NW = np.vstack([W, W[ev].mean(1), W[F].mean(1)]); NF, NT = [], []
    for k, q in enumerate(F):
        c = n + len(ev) + k
        for i in range(4): a, b, z = int(q[i]), int(q[(i + 1) % 4]), int(q[i - 1]); NF.append([a, n + E[tuple(sorted((a, b)))], c, n + E[tuple(sorted((z, a)))]]); NT.append(tags[k])
    return NP, np.array(NF), NW, np.array(NT)
TW = RIG.W
def seg_axis(p, a, b): d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return a + t[:, None] * d, t
def arm_axis(p, s): # nearest point on the bent line shoulder, elbow, wrist, and how far down it is in metres
    f = '.L' if s > 0 else '.R'; A, B, C = RIG.J['arm' + f], RIG.J['fore' + f], RIG.J['hand' + f]; q1, t1 = seg_axis(p, A, B); q2, t2 = seg_axis(p, B, C + (C - B) * .3); d1, d2 = np.linalg.norm(p - q1, axis=1), np.linalg.norm(p - q2, axis=1); m = d1 < d2; l = np.linalg.norm(B - A); return np.where(m[:, None], q1, q2), np.where(m, t1 * l, l + t2 * np.linalg.norm(C - B) * 1.3)
def leg_axis(p, s):
    f = '.L' if s > 0 else '.R'; A, B, C = RIG.J['thigh' + f] + [0, .02, 0], RIG.J['shin' + f], RIG.J['foot' + f]; q1, t1 = seg_axis(p, A, B); q2, t2 = seg_axis(p, B, C + (C - B) * .25); m = np.linalg.norm(p - q1, axis=1) < np.linalg.norm(p - q2, axis=1); return np.where(m[:, None], q1, q2)
def smooth(P, F, it, keep=None, k=.5):
    n = len(P); e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e = np.vstack([e, e[:, ::-1]])
    for _ in range(it):
        s = np.zeros((n, 3)); c = np.zeros(n); np.add.at(s, e[:, 0], P[e[:, 1]]); np.add.at(c, e[:, 0], 1); Q = P + (s / c[:, None] - P) * k; P = Q if keep is None else np.where(keep[:, None], P, Q)
    return P
def top(neck=6, sleeve=1, hem=.74, chest=(.215, .175), arm=(.105, .078), flare=0, drop=.10, split=0, hemrows=None):
    """a shirt-like piece: neck ring, sleeve end ring, hem height, half width and half depth of the body, sleeve half height at shoulder and cuff"""
    out = set().union(*NECK[:neck]) | set().union(*WL[:sleeve], *WR[:sleeve]) if sleeve else set().union(*NECK[:neck]); y = V[TF][:, :, 1]; arm_ = (TW[:, [RIG.ix[b + d] for b in ('arm', 'fore', 'twist', 'hand') for d in ('.L', '.R')]].sum(1) > .5); keep = [k for k, q in enumerate(TF) if not (set(q) & out) and (y[k].min() > .925 or arm_[q].any() and y[k].mean() > .9 and abs(V[q][:, 0]).min() > .24)]
    F = TF[keep]; F, P, W, src = compact(F, V, TW); a = np.zeros(len(P)); armw = W[:, [RIG.ix[b + d] for b in ('arm', 'fore', 'twist', 'hand') for d in ('.L', '.R')]].sum(1); tag = np.zeros(len(F), int)
    Q = P.copy(); tors = P.copy(); k = np.clip((1.47 - P[:, 1]) / .16, 0, 1); k = k * k * (3 - 2 * k); cy = -.012; r = np.sqrt((P[:, 0] / chest[0]) ** 2 + ((P[:, 2] - cy) / chest[1]) ** 2) + 1e-6; g = np.maximum(1, (1 + flare * np.clip(1.35 - P[:, 1], 0, .5)) / r); tors[:, 0] = P[:, 0] * (1 + (g - 1) * k); tors[:, 2] = cy + (P[:, 2] - cy) * (1 + (g - 1) * k)
    slv = P.copy(); dist = np.zeros(len(P))
    for s in (1, -1):
        m = P[:, 0] * s > .1; q, l = arm_axis(P[m], s); v = P[m] - q; rr = np.linalg.norm(v, axis=1, keepdims=True); L = l.max(); want = arm[0] + (arm[1] - arm[0]) * np.clip(l / L, 0, 1)[:, None]; slv[m] = q + v / np.maximum(rr, 1e-6) * np.maximum(rr + .004, want); dist[m] = l
    w = np.clip((armw - .15) / .7, 0, 1)[:, None]; w = w * w * (3 - 2 * w); Q = tors * (1 - w) + slv * w; b = collections.Counter(tuple(sorted((int(q[i]), int(q[(i + 1) % 4])))) for q in F for i in range(4)); be = [e for e, n in b.items() if n == 1]; bv = np.zeros(len(P), bool); bv[np.unique(be)] = 1; Q = smooth(Q, F, 6, bv)
    # panels: 0 front, 1 back, 2 left sleeve, 3 right sleeve
    c = Q[F].mean(1); dd = dist[F].mean(1); aw = armw[F].mean(1); tag = np.where(aw * (dd > drop) > .5, np.where(c[:, 0] > 0, 2, 3), np.where(P[F].mean(1)[:, 2] > .004, 0, 1))
    # the body goes straight down from the hips to the hem
    low = [e for e in be if P[list(e), 1].max() < 1.05 and abs(P[list(e), 0]).max() < .23]; nb = collections.defaultdict(list)
    for i, j in low: nb[i].append(j); nb[j].append(i)
    ring = [low[0][0]]; 
    while True:
        nx = [v for v in nb[ring[-1]] if v not in ring[-2:]]; 
        if not nx or nx[0] == ring[0]: break
        ring.append(nx[0])
    if Q[ring[0]][0] * 0 + np.cross(Q[ring[1]] - Q[ring[0]], [0, -1, 0]) @ (Q[ring[0]] - [0, Q[ring[0]][1], 0]) < 0: ring = ring[::-1]
    y0 = Q[ring, 1].mean(); nr = hemrows or max(1, round((y0 - hem) / .028)); ids = [ring]; Fs, Ts = [F], [tag]; owner = {}
    for q, t in zip(F, tag):
        for i in range(4): owner[(int(q[i]), int(q[(i + 1) % 4]))] = t; owner[(int(q[(i + 1) % 4]), int(q[i]))] = t
    for r_ in range(1, nr + 1):
        t = r_ / nr; base = Q[ring]; p = base.copy(); p[:, 1] = base[:, 1] * (1 - t) + (hem if np.isscalar(hem) else np.interp(np.degrees(np.arctan2(np.abs(base[:, 0]), base[:, 2])), *hem)) * t; Q = np.vstack([Q, p]); ids.append(list(range(len(Q) - len(ring), len(Q)))); W = np.vstack([W, W[ring]]); n = len(ring); q = [[ids[-2][i], ids[-2][(i + 1) % n], ids[-1][(i + 1) % n], ids[-1][i]] for i in range(n)]; Fs.append(np.array(q)); Ts.append(np.array([owner[(ring[i], ring[(i + 1) % n])] for i in range(n)]))
    F, tag = np.vstack(Fs), np.concatenate(Ts); return Q, F, W, tag
def check(P, F): # all quads wind the same way, outwards
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); c = P[F].mean(1); return n, c
if __name__ == '__main__': # look at the poses
    look.clean(); import os
    c = look.stage((360, 560), 8); c.data.lens = 50; o = None
    for i, n in enumerate(['cut', 'stand', 'pockets', 'sit']):
        if o: bpy.data.objects.remove(o)
        M = frame_pose((n, n, 0)); o = look.mesh('b', RIG.skin(V, RIG.W, M), BODY); look.shot(c, f'/tmp/p{i}.png', 25, (0, .95, 0), 3.4); look.shot(c, f'/tmp/p{i + 4}.png', 100, (0, .95, 0), 3.4)
