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
def borders(F):
    b = collections.Counter(tuple(sorted((int(q[i]), int(q[(i + 1) % 4])))) for q in F for i in range(4)); return [e for e, n in b.items() if n == 1]
def loops(F):
    nb = collections.defaultdict(list); out = []; seen = set()
    for i, j in borders(F): nb[i].append(j); nb[j].append(i)
    for s0 in nb:
        if s0 in seen: continue
        r = [s0]; seen.add(s0)
        while True:
            nx = [v for v in nb[r[-1]] if v not in seen]
            if not nx: break
            r.append(nx[0]); seen.add(nx[0])
        out.append(r)
    return out
def orient(ring, Q): # going round so that quads hung below it face outwards
    c = Q[ring].mean(0); s = sum(np.cross(Q[ring[(i + 1) % len(ring)]] - Q[ring[i]], [0, -1, 0]) @ (Q[ring[i]] - c) for i in range(len(ring))); return ring if s > 0 else ring[::-1]
def arc(a, b, n=720): # arc length around an ellipse from its front (z+) by angle
    t = np.linspace(-np.pi, np.pi, n + 1); x, z = a * np.sin(t), b * np.cos(t); d = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]; return t, d - d[n // 2]
def top(neck=6, sleeve=0, hem=((0, 60, 95, 130, 180), (.76, .80, .84, .80, .74)), chest=(.250, .172), arm=(.092, .072), cuff=.040, long=1.10, drop=.10, split=0., open_=0., wide_=.016, gather=.055, cy=-.008):
    """a shirt: rings of neck left out, hem heights by angle, half width and depth of the body, sleeve radii, cuff radius, sleeve length factor, how far down the arm the sleeve seam sits, front opening up to a height"""
    out = set().union(*NECK[:neck]) | (set().union(*WL[:sleeve], *WR[:sleeve]) if sleeve else set()); AB = [RIG.ix[b + d] for b in ('arm', 'fore', 'twist', 'hand') for d in ('.L', '.R')]; arm_ = TW[:, AB].sum(1) > .5; y = V[TF][:, :, 1]
    keep = [k for k, q in enumerate(TF) if not (set(q) & out) and (y[k].min() > .925 or arm_[q].any() and abs(V[q][:, 0]).min() > .24)]; F, P, W, src = compact(TF[keep], V, TW); armw = W[:, AB].sum(1); bv = np.zeros(len(P), bool); bv[np.unique(borders(F))] = 1
    k = np.clip((1.52 - P[:, 1]) / .34, 0, 1); k = k * k * (3 - 2 * k); r = np.sqrt((P[:, 0] / chest[0]) ** 2 + ((P[:, 2] - cy) / chest[1]) ** 2) + 1e-6; g = np.minimum(1 / r, 2.2); tors = P.copy(); tors[:, 0] = P[:, 0] * (1 + (g - 1) * k); tors[:, 2] = cy + (P[:, 2] - cy) * (1 + (g - 1) * k)
    slv = P.copy(); dist = np.zeros(len(P)); axis = np.zeros((len(P), 3)); lmax = 0
    for s in (1, -1):
        m = P[:, 0] * s > .1; q, l = arm_axis(P[m], s); lmax = L = l.max(); v = P[m] - q; rr = np.linalg.norm(v, axis=1, keepdims=True); t = np.clip(l / L, 0, 1); want = arm[0] + (arm[1] - arm[0]) * t
        if cuff: want = np.where(l > L - gather, cuff, want)
        slv[m] = q + v / np.maximum(rr, 1e-6) * np.maximum(rr + .003, want[:, None]); dist[m] = l; f = '.L' if s > 0 else '.R'; d = RIG.J['hand' + f] - RIG.J['fore' + f]; axis[m] = d / np.linalg.norm(d)
    w = np.clip((armw - .15) / .7, 0, 1)[:, None]; w = w * w * (3 - 2 * w); Q = tors * (1 - w) + slv * w; soft = dist < lmax - gather - .03; Q = np.where(soft[:, None], smooth(Q, F, 5, bv), Q); L0 = .16; R = Q + axis * (np.clip(np.minimum(dist, lmax - gather) - L0, 0, 9) * (long - 1))[:, None] * w
    c = Q[F].mean(1); dd = dist[F].mean(1); aw = armw[F].mean(1); tag = np.where(aw * (dd > drop) > .5, np.where(c[:, 0] > 0, 2, 3), np.where(P[F].mean(1)[:, 2] > .004, 0, 1)); tag = np.where((tag > 1) & cuff_(dd, lmax, gather, cuff), tag + 2, tag); tag = columns(F, P, tag, 1.27, most=1)
    ring = orient(max((l for l in loops(F) if P[l, 1].mean() < 1.05), key=len), Q); t, d = arc(*chest); ang = np.arctan2(Q[ring, 0] / chest[0], (Q[ring, 2] - cy) / chest[1]); Q[ring, 0] = chest[0] * np.sin(ang); Q[ring, 2] = cy + chest[1] * np.cos(ang); R[ring] = Q[ring]
    own = {}; 
    for q, tg in zip(F, tag):
        for i in range(4): own[tuple(sorted((int(q[i]), int(q[(i + 1) % 4]))))] = tg
    n = len(ring); hy = np.interp(np.degrees(np.abs(ang)), *hem) if not np.isscalar(hem) else np.full(n, hem); nr = max(1, round((Q[ring, 1].mean() - hy.mean()) / .028)); prev = ring; Fs, Ts = [F], [tag]
    for r_ in range(1, nr + 1):
        p = Q[ring].copy(); p[:, 1] += (hy - p[:, 1]) * r_ / nr; Q = np.vstack([Q, p]); R = np.vstack([R, p]); W = np.vstack([W, W[ring]]); cur = list(range(len(Q) - n, len(Q))); Fs.append(np.array([[prev[i], prev[(i + 1) % n], cur[(i + 1) % n], cur[i]] for i in range(n)])); Ts.append(np.array([own[tuple(sorted((ring[i], ring[(i + 1) % n])))] for i in range(n)])); prev = cur
    F, tag = np.vstack(Fs), np.concatenate(Ts)
    for lo_, hi_ in ([(0, split)] if split else []) + ([(open_, 9)] if open_ else []):
        mid = {int(i) for i in np.where((abs(Q[:, 0]) < 1e-4) & (Q[:, 2] > 0) & (Q[:, 1] > lo_) & (Q[:, 1] < hi_))[0]}; new = {}
        for q in F:
            if Q[q].mean(0)[0] < 0 and Q[q].mean(0)[2] > 0:
                for i in range(4):
                    if int(q[i]) in mid:
                        if int(q[i]) not in new: new[int(q[i])] = len(Q) + len(new)
                        q[i] = new[int(q[i])]
        o = list(new); Q = np.vstack([Q, Q[o] - [.0015, 0, 0]]); R = np.vstack([R, R[o] - [.0015, 0, 0]]); W = np.vstack([W, W[o]])
        if lo_ > 0: # let the collar fall open a little
            for sg, ids in ((1, o), (-1, list(range(len(Q) - len(o), len(Q))))): Q[ids, 0] += sg * np.clip((Q[ids, 1] - open_) / .07, 0, 1) * wide_
    return Q, R, F, W, tag
def cuff_(dd, L, g, c): return (dd > L - g) if c else np.zeros(len(dd), bool)
def columns(F, P, tag, top, axis=(0, 1, 0), most=9): # below a height, strips of quads keep one panel all the way down, so that seams run straight
    e = collections.defaultdict(list); par = list(range(len(F))); ax = np.array(axis, float); c = P[F].mean(1)[:, 1]
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for k, q in enumerate(F):
        if c[k] > top or tag[k] > most: continue
        for i in range(4):
            a, b = int(q[i]), int(q[(i + 1) % 4]); d = P[a] - P[b]
            if abs(d @ ax) < .5 * np.linalg.norm(d): e[tuple(sorted((a, b)))].append(k)
    for l in e.values():
        if len(l) == 2: par[find(l[0])] = find(l[1])
    g = collections.defaultdict(list); [g[find(k)].append(k) for k in range(len(F)) if c[k] <= top and tag[k] <= most]; tag = tag.copy()
    for l in g.values(): v = np.bincount(tag[l]); tag[l] = v.argmax()
    return tag
def legs(waist=1.035, thigh=.118, knee=.090, hemr=.074, hem=.045, long=1.06, seat=(.205, .155), cy=-.012, low=.165):
    """trousers: waist height, radii down the leg, hem height, length factor"""
    y = V[TF][:, :, 1]; arm_ = TW[:, [RIG.ix[b + d] for b in ('arm', 'fore', 'twist', 'hand') for d in ('.L', '.R')]].sum(1) > .3; keep = [k for k, q in enumerate(TF) if y[k].max() < waist and y[k].min() > low and not arm_[q].any()]; F, P, W, src = compact(TF[keep], V, TW); Q = P.copy(); Kn, An = RIG.J['shin.L'][1], .09; bv = np.zeros(len(P), bool); bv[np.unique(borders(F))] = 1
    lt = P.copy(); 
    for s in (1, -1):
        m = P[:, 0] * s > 1e-4; q = leg_axis(P[m], s); v = P[m] - q; v[:, 1] = 0; rr = np.linalg.norm(v, axis=1, keepdims=True); yy = P[m, 1]; want = np.where(yy > Kn, knee + (thigh - knee) * np.clip((yy - Kn) / (.82 - Kn), 0, 1), hemr + (knee - hemr) * np.clip((yy - An) / (Kn - An), 0, 1))[:, None]; lt[m] = q + [0, 0, 0] + v / np.maximum(rr, 1e-6) * np.maximum(rr + .003, want); lt[m, 1] = yy; lt[m, 0] = s * np.maximum(s * lt[m, 0], .004)
    r = np.sqrt((P[:, 0] / seat[0]) ** 2 + ((P[:, 2] - cy) / seat[1]) ** 2) + 1e-6; g = np.clip(1 / r, 1.0, 1.5); up = P.copy(); up[:, 0] *= g; up[:, 2] = cy + (P[:, 2] - cy) * g; k = np.clip((P[:, 1] - .80) / .12, 0, 1)[:, None]; k = k * k * (3 - 2 * k); Q = lt * (1 - k) + up * k; Q = smooth(Q, F, 4, bv); wr = max(loops(F), key=lambda l: P[l, 1].mean()); a_ = np.arctan2(P[wr, 0] / seat[0], (P[wr, 2] - cy) / seat[1]); Q[wr] = np.c_[.182 * np.sin(a_), np.full(len(wr), waist - .01), cy + .008 + .128 * np.cos(a_)]; Q = smooth(Q, F, 2, bv); R = Q.copy(); c = Q[F].mean(1); ax_ = np.where(P[F].mean(1)[:, :1] > 0, leg_axis(P[F].mean(1), 1), leg_axis(P[F].mean(1), -1))[:, 2]; tag = np.where(P[F].mean(1)[:, 2] > ax_ * np.clip((.95 - c[:, 1]) / .1, 0, 1), np.where(c[:, 0] > 0, 0, 2), np.where(c[:, 0] > 0, 1, 3)); tag = columns(F, P, tag, .84)
    Fs, Ts = [F], [tag]
    for l in loops(F):
        if P[l, 1].mean() > .5: continue
        ring = orient(l, Q); own = {}
        for q, tg in zip(F, tag):
            for i in range(4): own[tuple(sorted((int(q[i]), int(q[(i + 1) % 4]))))] = tg
        n = len(ring); nr = max(1, round((Q[ring, 1].mean() - hem) / .03)); prev = ring; c = Q[ring].mean(0)
        for r_ in range(1, nr + 1):
            p = Q[ring].copy(); p[:, 1] += (hem - p[:, 1]) * r_ / nr; Q = np.vstack([Q, p]); W = np.vstack([W, W[ring]]); cur = list(range(len(Q) - n, len(Q))); Fs.append(np.array([[prev[i], prev[(i + 1) % n], cur[(i + 1) % n], cur[i]] for i in range(n)])); Ts.append(np.array([own[tuple(sorted((ring[i], ring[(i + 1) % n])))] for i in range(n)])); prev = cur
    F, tag = np.vstack(Fs), np.concatenate(Ts); R = Q.copy(); R[:, 1] = np.where(Q[:, 1] < .8, .8 - (.8 - Q[:, 1]) * long, Q[:, 1]); return Q, R, F, W, tag
def check(P, F): # all quads wind the same way, outwards
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); c = P[F].mean(1); return n, c

from mathutils import Vector
from mathutils.bvhtree import BVHTree
def bvh(P, F): return BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(i) for i in f) for f in F])
def outside(P, trees, gap): # nudges cloth points that start inside a body to just outside it
    P = P.copy()
    for _ in range(3):
        for i, p in enumerate(P):
            for t in trees:
                q, n, k, d = t.find_nearest(Vector(p), .12)
                if q is None: continue
                s = (Vector(p) - q).dot(n)
                if s < gap and d < .11: P[i] = np.array(q + n * gap); p = P[i]
    return P
def weld_split(P, F, W, T, cut): # opens the mesh along a chain of edges: faces on the right side get their own copies
    return P, F, W, T
def frame_at(keys, f):
    for (a, A), (b, B) in zip(keys, keys[1:]):
        if a <= f <= b: return A if f - a < b - f else B
    return keys[-1][1]
class Sim:
    """one garment on a moving body. solids: list of (faces, function(frame matrices) -> points)"""
    def __init__(s, P, F, W, solids, keys, pins=None, rest=None, mass=.18, bend=.4, stiff=18, quality=9, selfc=True, thick=.0035, gravity=-9.81, damp=4, fric=12, bone='hips', ramp=8):
        look.clean(); sc = bpy.context.scene; sc.gravity = (0, gravity, 0); s.F = F; s.keys = keys; end = keys[-1][0]; sc.frame_start = 1; sc.frame_end = end; sc.render.fps = 25
        for n, (sf, fn, th) in enumerate(solids):
            o = look.mesh(f'solid{n}', fn(keys[0][1]), sf); o.shape_key_add(name='Basis'); s.moves(o, keys, fn)
            m = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = th; o.collision.thickness_inner = .02; o.collision.cloth_friction = fric; o.collision.damping = .5; o.collision.use_culling = True
        g = s.o = look.mesh('cloth', P, F); 
        if pins is not None:
            vg = g.vertex_groups.new(name='pin'); [vg.add([int(i)], float(w), 'REPLACE') for i, w in enumerate(pins) if w > 0]
        c = g.modifiers.new('cloth', 'CLOTH'); t = c.settings; t.quality = quality; t.mass = mass; t.tension_stiffness = t.compression_stiffness = stiff; t.shear_stiffness = stiff * .45; t.bending_model = 'ANGULAR'; t.bending_stiffness = bend; t.tension_damping = t.compression_damping = damp; t.shear_damping = damp; t.bending_damping = .5; t.air_damping = 1.5
        # the wanted lengths of the cloth come from a resting copy that only moves stiffly with one bone
        g.shape_key_add(name='Basis'); rest = P if rest is None else rest; X = np.c_[rest, np.ones(len(rest))]; hold = np.zeros(len(P)) if pins is None else pins; stiffly = lambda k: (X @ k[bone].T)[:, :3]; ks = [(1, None)] + [(f, k) for f, k in keys if f >= ramp]
        if ks[1][0] > ramp + 3 and ramp > 1: ks.insert(1, (ramp, frame_at(keys, ramp)))
        s.moves(g, ks, lambda k: P if k is None else stiffly(k)); t.use_dynamic_mesh = True
        if pins is not None: t.vertex_group_mass = 'pin'; t.pin_stiffness = 1.
        k = c.collision_settings; k.collision_quality = 3; k.distance_min = thick; k.use_self_collision = selfc; k.self_distance_min = thick * .9; k.self_friction = 5; c.point_cache.frame_start = 1; c.point_cache.frame_end = end; s.sc = sc
    def moves(s, o, keys, fn):
        for i, (fr, k) in enumerate(keys):
            q = o.shape_key_add(name=f'k{i}', from_mix=False); q.data.foreach_set('co', fn(k).astype(np.float32).ravel()); q.value = 0
            for j in range(max(0, i - 1), min(len(keys), i + 2)): q.value = 1. if j == i else 0.; q.keyframe_insert('value', frame=keys[j][0])
        for fc in curves(o.data.shape_keys.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    def run(s, wanted, say=0):
        out = {}; t0 = time.time()
        for f in range(1, s.sc.frame_end + 1):
            s.sc.frame_set(f)
            if f in wanted or say and f % say == 0:
                d = s.o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; a = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
                if f in wanted: out[wanted[f]] = a.copy()
                if say and f % say == 0: print('frame', f, round(time.time() - t0, 1), 's  y', a[:, 1].min().round(3), a[:, 1].max().round(3), flush=True)
        return out
def curves(act):
    try: return list(act.fcurves)
    except AttributeError: return [f for l in act.layers for st in l.strips for b in st.channelbags for f in b.fcurves]
def keyline(parts, step=4): # parts: (frames, from, to) -> [(frame, matrices)]
    out = [(1, frame_pose((parts[0][1], parts[0][1], 0)))]; f = 1
    for n, a, b in parts:
        if a == b: f += n; out.append((f, frame_pose((b, b, 0)))); continue
        k = max(2, round(n / step))
        for i in range(1, k + 1): t = i / k; t = t * t * (3 - 2 * t); out.append((f + round(n * i / k), frame_pose((a, b, t))))
        f += n
    return out
if __name__ == '__main__': # look at the poses
    look.clean(); import os
    c = look.stage((360, 560), 8); c.data.lens = 50; o = None
    for i, n in enumerate(['cut', 'stand', 'pockets', 'sit']):
        if o: bpy.data.objects.remove(o)
        M = frame_pose((n, n, 0)); o = look.mesh('b', RIG.skin(V, RIG.W, M), BODY); look.shot(c, f'/tmp/p{i}.png', 25, (0, .95, 0), 3.4); look.shot(c, f'/tmp/p{i + 4}.png', 100, (0, .95, 0), 3.4)
