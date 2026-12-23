# Hair for the realistic people: strips that follow a combed direction field over the head, and short fuzz made of thin shells.
import numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from human import *
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def hairline(x, y, z): # how far above the edge of the hair, in metres; x is taken without its sign
    return y - np.where(z > .035, np.interp(x, [0, .03, .055, .068, .08], [1.777, 1.776, 1.762, 1.730, 1.700]), np.interp(z, [-.10, -.05, .0, .035], [1.615, 1.622, 1.68, 1.70]))
class Scalp:
    def __init__(s, V, F, N):
        s.V, s.N = V, N; s.F = np.array([q for q in F if V[q][:, 1].min() > 1.58 and np.abs(V[q][:, 0]).max() < .11]); s.T = np.vstack([s.F[:, [0, 1, 2]], s.F[:, [0, 2, 3]]]); s.bvh = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(int(i) for i in t) for t in s.T]); s.c = np.array([0, 1.735, .035])
        P = V[s.T]; h = hairline(np.abs(P[..., 0]), P[..., 1], P[..., 2]).min(1); a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; s.pick = a * (h > -.002); s.ear = V[[i for i in np.unique(s.F) if abs(V[i, 0]) > .082]] if True else None
    def roots(s, n, rnd, keep=lambda p: 1.): # evenly spread points on the scalp
        out, nn = [], []; p = s.pick / s.pick.sum(); tries = 0; r0 = math.sqrt(s.pick.sum() / n) * .78
        while len(out) < n and tries < n * 60:
            tries += 1; t = s.T[rnd.choice(len(p), p=p)]; a, b = rnd.rand(2); 
            if a + b > 1: a, b = 1 - a, 1 - b
            q = s.V[t[0]] * (1 - a - b) + s.V[t[1]] * a + s.V[t[2]] * b
            if rnd.rand() > keep(q) or out and np.min(np.linalg.norm(np.array(out) - q, axis=1)) < r0: continue
            m = s.N[t[0]] * (1 - a - b) + s.N[t[1]] * a + s.N[t[2]] * b; out.append(q); nn.append(m / np.linalg.norm(m))
        return np.array(out), np.array(nn)
    def near(s, p): h, n, i, d = s.bvh.find_nearest(Vector(p)); h, n = np.array(h), np.array(n); return h, n, (p - h) @ n
def cards(S, roots, comb, length, width, lift, seg=7, rnd=None, curl=None, stiff=.35):
    """comb(p, n) -> wanted direction; length, width, lift(p) in metres; every strip keeps its distance from the head"""
    P, F, UV, E, N = [], [], [], [], []; o = 0
    for k, (r, n) in enumerate(zip(*roots)):
        L, w0, hh = length(r), width(r), lift(r); d = comb(r, n); d = d - (d @ n) * n; d /= np.linalg.norm(d) + 1e-9; j = rnd.normal(size=3) * .16; pts = [r + n * .0008]; dr = n * .75 + d * .8 + j * .3; dr /= np.linalg.norm(dr); nm = [n]
        for i in range(1, seg + 1):
            p = pts[-1] + dr * L / seg; h, m, q = S.near(p); t = i / seg; want = hh * (math.sin(min(1, t * 1.25) * math.pi * .5) * (1 - .55 * max(0, t - .55) / .45)); f = comb(h, m); f = f - (f @ m) * m; f /= np.linalg.norm(f) + 1e-9
            if q < want or q > want * 1.0: p = p + m * (want - q) * (.62 if q > want else 1.)
            if curl is not None: p = p + curl(k, t, f, m) * L
            pts.append(p); nm.append(m); dr = dr * stiff + (f + j * .55) * (1 - stiff); dr = dr - m * max(0, dr @ m) * .4; dr /= np.linalg.norm(dr)
        pts = np.array(pts); nm = np.array(nm); tn = np.gradient(pts, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True); sd = np.cross(tn, nm); sd /= np.linalg.norm(sd, axis=1, keepdims=True); tw = rnd.normal() * .22; sd = sd * math.cos(tw) + nm * math.sin(tw); u0 = rnd.randint(0, 24); t = np.linspace(0, 1, seg + 1); w = w0 * (.72 + .5 * np.sin(np.clip(t * 1.3, 0, 1) * math.pi * .5)) * (1 - .55 * np.clip((t - .55) / .45, 0, 1) ** 1.5); lay = rnd.rand(); cup = -nm * (w * .20)[:, None]
        for i in range(seg + 1):
            for a in (-1, 0, 1): P.append(pts[i] + sd[i] * w[i] * .5 * a + (cup[i] if a else 0)); nn = nm[i] * .8 + sd[i] * a * .55; N.append(nn / np.linalg.norm(nn)); UV.append([(u0 + .5 + a * .42) / 16., t[i]]); E.append([lay, .0, 0, 0])
        for i in range(seg):
            for a in (0, 1): q = o + i * 3 + a; F.append([q, q + 1, q + 4, q + 3])
        o += (seg + 1) * 3
    return dict(P=np.array(P), F=np.array(F), N=np.array(N), uv=np.array(UV), e=np.array(E))
def cap(S, lift, over=-.004): # an even layer just above the skin, so nothing shines through
    f = [q for q in S.F if hairline(np.abs(S.V[q][:, 0]), S.V[q][:, 1], S.V[q][:, 2]).min() > over]; u, i = np.unique(np.array(f), return_inverse=True); i = i.reshape(-1, 4); p = S.V[u]; h = hairline(np.abs(p[:, 0]), p[:, 1], p[:, 2]); k = sm(over, .022, h); return dict(P=p + S.N[u] * (lift * k + .0006)[:, None], F=i, N=S.N[u], uv=np.c_[np.full(len(u), .5), np.full(len(u), .10)], e=np.c_[sm(-.003, .012, h), np.ones(len(u)), np.zeros((len(u), 2))])
def shells(S, n, top, mask, over=0.): # n thin layers up to a height; the drawing code keeps only the hairs
    P, F, N, U, E = [], [], [], [], []; f = np.array([q for q in S.F if mask(S.V[q]).max() > 0]); u, i = np.unique(f, return_inverse=True); i = i.reshape(-1, 4); m = np.clip(mask(S.V[u]), 0, 1)
    for k in range(n): t = (k + 1) / n; o = len(P) * len(u); P.append(S.V[u] + S.N[u] * (top * t * (.25 + .75 * m))[:, None]); F.append(i + o); N.append(S.N[u]); U.append(np.c_[np.full(len(u), t), m]); E.append(np.tile([t, 0, 1., 0], (len(u), 1)))
    return dict(P=np.vstack(P), F=np.vstack(F), N=np.vstack(N), uv=np.vstack(U), e=np.vstack(E))
def join(*g):
    o = 0; F = []
    for q in g: F.append(q['F'] + o); o += len(q['P'])
    return dict(P=np.vstack([q['P'] for q in g]), F=np.vstack(F), N=np.vstack([q['N'] for q in g]), uv=np.vstack([q['uv'] for q in g]), e=np.vstack([q['e'] for q in g]))
def occl(g, S): # darker near the skin and under other strips
    T = BVHTree.FromPolygons([tuple(p) for p in g['P']], [tuple(int(i) for i in f) for f in g['F']]); a = np.ones(len(g['P'])); r = np.random.RandomState(1); D = r.normal(size=(18, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True)
    for i, (p, n) in enumerate(zip(g['P'], g['N'])):
        h = 0; c = 0
        for d in D:
            d = d if d @ n > 0 else -d; c += 1
            q = T.ray_cast(Vector(p + n * .0025), Vector(d), .035); h += q[0] is not None
        a[i] = 1 - .85 * h / c
    return a
# ---------------------------------------------------------------- styles
def swept(S): # medium, wavy, pushed over from a side parting and back
    r = np.random.RandomState(4); part = lambda p: p[0] - (.034 + .10 * max(0, .06 - p[2])); up = lambda p: sm(1.735, 1.790, p[1])
    def comb(p, n):
        s = part(p); top = up(p); side = np.array([-1. if s < 0 else .85, .10, .28 if p[2] > .06 else -.35]); back = np.array([0, -.35, -1.]); down = np.array([.0, -1., -.42]); front = sm(.055, .11, p[2]); return (side * (.9 - .15 * front) + back * (.55 + .2 * (1 - front)) + np.array([0, .5, .35]) * front * .8) * top + down * (1 - top)
    L = lambda p: np.interp(up(p), [0, .35, 1], [.020, .042, .088]) * (1 + .22 * sm(.05, .11, p[2]) * up(p)); wd = lambda p: np.interp(up(p), [0, 1], [.0105, .0165]); lf = lambda p: np.interp(up(p), [0, .4, 1], [.0035, .011, .024]) * (1 + .45 * sm(.05, .11, p[2]) * up(p)); ph = r.rand(900) * 6.28; cu = lambda k, t, f, m: (np.cross(f, m) * math.sin(t * 5.2 + ph[k]) * .030 + m * math.cos(t * 5.2 + ph[k]) * .016) * t
    a = cards(S, S.roots(300, r), comb, L, wd, lf, 7, r, cu); return join(cap(S, .0035), a)
def crop(S): return shells(S, 6, .0065, lambda p: sm(-.004, .010, hairline(np.abs(p[:, 0]), p[:, 1], p[:, 2])))
def curls(S): 
    g = shells(S, 13, .030, lambda p: sm(-.004, .024, hairline(np.abs(p[:, 0]), p[:, 1], p[:, 2]))); g['e'][:, 2] = 2 / 4.; return g
class Wide(Scalp): # the head with neck and shoulders, padded where clothes will be, for hair that falls below the ears
    def __init__(s, V, F, N):
        super().__init__(V, F, N); f = np.array([q for q in F if V[q][:, 1].min() > 1.05 and np.abs(V[q][:, 0]).max() < .30]); P = V + N * (.034 * sm(1.60, 1.53, V[:, 1]))[:, None]; t = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); s.big = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(i) for i in a) for a in t])
    def near(s, p): h, n, i, d = s.big.find_nearest(Vector(p)); h, n = np.array(h), np.array(n); return h, n, (p - h) @ n
def falling(S, seed, length, count, width=.021, lift_=.010, seg=12, wave=.0, inward=0., part=.012): # hair from a parting, down past the face
    r = np.random.RandomState(seed); up = lambda p: sm(1.725, 1.785, p[1])
    def comb(p, n):
        s = 1. if p[0] > part else -1.; a = up(p); f = sm(.02, .10, p[2]); out = np.array([s * 1.0, -.10, -.42 - .3 * f]); k = sm(1.645, 1.57, p[1]); fr = 1. if p[2] > .035 else -1.; down = np.array([s * (.16 * f + .02) * (1 - k) - inward * s * k - k * np.clip(p[0] * 5., -.8, .8) * (.75 if fr < 0 else .35), -1., (-.32 * f - .08) * (1 - k) + k * fr * (.62 if p[1] > 1.47 else .12)]); return out * a + down * (1 - a)
    ph = r.rand(900) * 6.28; cu = (lambda k, t, f, m: (np.cross(f, m) * math.sin(t * 9. + ph[k]) * .020 + m * math.cos(t * 9. + ph[k]) * .010) * t * wave) if wave else None; L = lambda p: length * (1. + .10 * math.sin(p[0] * 60) + .12 * up(p)) - .4 * max(0, 1.70 - p[1]); lf = lambda p: lift_ * (.55 + .75 * up(p)); return cards(S, S.roots(count, r), comb, L, lambda p: width, lf, seg, r, cu, .30)
def long_(S): return join(cap(S, .0045), falling(S, 5, .37, 330, .019, .012, 11, .35))
def bob(S): return join(cap(S, .0045), falling(S, 6, .215, 320, .020, .015, 8, .08, .34))
def pony(S):
    r = np.random.RandomState(8); tie = np.array([0, 1.757, -.098]); comb = lambda p, n: tie - p + np.array([0, .25, 0]) * sm(.02, .10, p[2]) * .12; a = cards(S, S.roots(230, r), comb, lambda p: max(.03, np.linalg.norm(tie - p) * 1.02), lambda p: .017, lambda p: .0055, 7, r); P, F, UV, E, N = [], [], [], [], []; o = 0; seg = 9
    for k in range(46): # the tail
        an = r.rand() * 6.28; c, s_ = math.cos(an), math.sin(an); L = .27 * r.uniform(.8, 1.1); w0 = .017; u0 = r.randint(0, 24); q = tie + [c * .008, s_ * .008, 0]; d = np.array([c * .55, .35 + s_ * .5, -1.]); d /= np.linalg.norm(d); pts = [q]
        for i in range(seg): d = d * .62 + np.array([c * .10, -1., -.06 + .02 * s_]) * .38; d /= np.linalg.norm(d); q = pts[-1] + d * L / seg; h, m, e = S.near(q); q = q + m * max(0, .012 - e); pts.append(q)
        pts = np.array(pts); tn = np.gradient(pts, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True); nm = np.array([c * .8, s_ * .3, -.6]); nm = nm - tn * (tn @ nm)[:, None]; nm /= np.linalg.norm(nm, axis=1, keepdims=True); sd = np.cross(tn, nm); t = np.linspace(0, 1, seg + 1); w = w0 * (.7 + .6 * np.sin(t * 2.6)) * (1 - .4 * t)
        for i in range(seg + 1):
            for b in (-1, 0, 1): P.append(pts[i] + sd[i] * w[i] * .5 * b - (nm[i] * w[i] * .2 if b else 0)); x = nm[i] * .8 + sd[i] * b * .55; N.append(x / np.linalg.norm(x)); UV.append([(u0 + .5 + b * .42) / 16., .06 + .94 * t[i]]); E.append([r.rand(), 0, 0, 0])
        for i in range(seg):
            for b in (0, 1): z = o + i * 3 + b; F.append([z, z + 1, z + 4, z + 3])
        o += (seg + 1) * 3
    return join(cap(S, .0045), a, dict(P=np.array(P), F=np.array(F), N=np.array(N), uv=np.array(UV), e=np.array(E)))
def beardmask(p, full=1): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; line = np.interp(z, [.02, .06, .10, .14], [1.690, 1.664, 1.646, 1.646]); b = sm(.008, -.010, y - line) * sm(-.02, .02, z - .014) * sm(1.572, 1.592, y); lip = sm(.036, .027, x) * sm(1.671, 1.664, y) * (z > .12); mouth = ((x / .031) ** 2 + ((y - 1.6465) / .0125) ** 2 < 1) & (z > .11); return np.where(mouth, 0, np.maximum(b * full, lip))
STYLES = dict(hair_long=long_, hair_bob=bob, hair_pony=pony, hair_swept=swept, hair_crop=crop, hair_curls=curls, beard_full=lambda S: shells(S, 7, .0085, lambda p: beardmask(p)), beard_mous=lambda S: shells(S, 6, .0060, lambda p: beardmask(p, 0) * sm(1.650, 1.655, p[:, 1])))
