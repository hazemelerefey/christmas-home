# Hats made to the head: rays from inside the skull find its surface, then a profile gives every hat its body.
import numpy as np, math
from mathutils import Vector
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
C = np.array([0, 1.725, .030]); M = 44; TH = np.linspace(-math.pi, math.pi, M + 1)
def edge(th, front=1.757, back=1.688): return back + (front - back) * (.5 + .5 * np.cos(th)) ** .9 # hat line; th 0 looks forward
def head(S, d): # distance from the centre to the skin
    h = S.bvh.ray_cast(Vector(C + d * .4), Vector(-d)); return .4 - h[3] if h[0] is not None else .095
def dome(S, rows, front=1.757, back=1.688, ribs=None): # rows: (t from edge 0 to crown 1, how far out, kind)
    P, U, E = [], [], []; al0 = []
    for th in TH: # the polar angle at which the skin crosses the hat line
        e = edge(th, front, back); lo, hi = .2, 2.4
        for _ in range(18): a = (lo + hi) / 2; d = np.array([math.sin(a) * math.sin(th), math.cos(a), math.sin(a) * math.cos(th)]); y = C[1] + d[1] * head(S, d); lo, hi = (a, hi) if y > e else (lo, a)
        al0.append((lo + hi) / 2)
    al0 = np.array(al0); al0 = al0 * .5 + (np.roll(al0[:-1], 1).tolist() + [al0[-2]] + 0 * al0 if False else np.r_[np.roll(al0[:-1], 1), al0[-2]]) * .25 + np.r_[al0[1:], al0[1]] * .25; R = {}
    for j, (t, off, k) in enumerate(rows):
        for i, th in enumerate(TH): a = al0[i] * (1 - t); d = np.array([math.sin(a) * math.sin(th), math.cos(a), math.sin(a) * math.cos(th)]); r = head(S, d) * (1 if t < .02 else 1); P.append((d, r, off)); U.append([th * .088, t * .15]); E.append(k)
    r = np.array([p[1] for p in P]).reshape(len(rows), -1)
    for _ in range(4): r[:, 1:-1] = r[:, 1:-1] * .5 + (r[:, 2:] + r[:, :-2]) * .25; r[:, 0] = r[:, -1] = (r[:, 0] * 2 + r[:, 1] + r[:, -2]) / 4
    Q = np.array([C + p[0] * (q + p[2]) for p, q in zip(P, r.ravel())]); n = M + 1; F = np.array([[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(rows) - 1) for i in range(M)]); return Q, F, np.array(U), np.array(E, float)
def ball(c, r, k=9, m=14):
    P = np.array([[math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b)] for a in np.linspace(0, math.pi, k) for b in np.linspace(0, 2 * math.pi, m + 1)]); n = m + 1; F = np.array([[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(k - 1) for i in range(m)]); rnd = np.random.RandomState(2); return c + P * r * (1 + .05 * rnd.rand(len(P), 1)), F[:, ::-1], P[:, :2] * r
def put(parts): o = 0; F = []; [F.append(np.asarray(p[1]) + sum(len(q[0]) for q in parts[:i])) for i, p in enumerate(parts)]; return np.vstack([p[0] for p in parts]), np.vstack(F), np.vstack([p[2] for p in parts]), np.concatenate([np.broadcast_to(p[3], len(p[0])) for p in parts])
RIB, FUR, PLAIN = 7 / 16., 8 / 16., 0. # drawing kinds: ribbed knit band, fluffy trim, the cloth itself
def beanie(S): return put([dome(S, [(.0, .004, RIB), (-.01, .009, RIB), (.0, .0125, RIB), (.15, .0135, RIB), (.31, .0130, RIB), (.335, .0105, RIB), (.325, .0085, PLAIN), (.42, .0120, PLAIN), (.55, .0135, PLAIN), (.68, .0145, PLAIN), (.80, .0160, PLAIN), (.90, .0175, PLAIN), (.965, .0170, PLAIN), (.9999, .0130, PLAIN)])])
def cone(S, tip, base=.26):
    d = dome(S, [(base, .010, PLAIN), (.44, .0135, PLAIN), (.62, .022, PLAIN)]); P, F, U, E = d; n = M + 1; last = P[-n:]; c0 = last.mean(0); X = last - c0; path = np.array([c0, c0 + [.004, .045, -.012], c0 + [.030, .085, -.034], c0 + [.075, .092, -.052], c0 + [.112, .055, -.058], c0 + [.128, .005, -.052], tip]); sc = [1, .86, .66, .46, .30, .18, .10]; t = np.linspace(0, 1, 17); q = np.stack([np.interp(t, np.linspace(0, 1, 7), path[:, k]) for k in range(3)], 1); s = np.interp(t, np.linspace(0, 1, 7), sc)
    for _ in range(2): q[1:-1] = q[1:-1] * .5 + (q[2:] + q[:-2]) * .25
    T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); rows = []; up = T[0]
    for i in range(1, 17):
        a = np.cross(up, T[i]); l = np.linalg.norm(a); a = a / l if l > 1e-6 else np.array([1., 0, 0]); g = math.atan2(l, up @ T[i]); Y = X * math.cos(g) + np.cross(a, X) * math.sin(g) + a * (X @ a)[:, None] * (1 - math.cos(g)); rows.append(q[i] + Y * s[i] * (1 + .05 * math.sin(i * 1.7)))
    Q = np.vstack([P, *rows]); k = 3 + 16; F = np.array([[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(k - 1) for i in range(M)]); U = np.vstack([U, *[np.c_[TH * .088 * s[i], np.full(n, .1 + i * .018)] for i in range(1, 17)]]); return Q, F, U, np.zeros(len(Q))
def santa(S): tip = C + np.array([.128, .045, -.02]); b = dome(S, [(-.02, .006, FUR), (-.05, .016, FUR), (-.02, .026, FUR), (.10, .031, FUR), (.22, .027, FUR), (.27, .016, FUR), (.25, .008, FUR)]); c = cone(S, tip); return put([c, b, (*ball(c[0][-(M + 1):].mean(0) + [.004, -.014, 0], .024), FUR)])
def cap(S):
    d = dome(S, [(.0, .003, PLAIN), (-.01, .0065, PLAIN), (.02, .0085, PLAIN), (.18, .0115, PLAIN), (.36, .0160, PLAIN), (.55, .0185, PLAIN), (.72, .0185, PLAIN), (.86, .0165, PLAIN), (.95, .0150, PLAIN), (.9999, .0145, PLAIN)], 1.752, 1.700); n = 19; a = np.linspace(-1.12, 1.12, n); rim = np.stack([np.interp(a, TH, d[0][2 * (M + 1):3 * (M + 1), k]) for k in range(3)], 1); P, U, E = [], [], []
    for lay in (0, 1):
        for j, t in enumerate(np.linspace(0, 1, 6)): L = .078 * np.cos(a / 1.12 * 1.35) ** .55; dn = np.stack([np.sin(a) * .30, -.20 - .10 * t + 0 * a, np.ones(n)], 1); p = rim + dn * (t * L)[:, None]; p[:, 1] += -.016 * (np.abs(a) / 1.12) ** 2 * t - lay * .0032; P.append(p); U.append(np.c_[a * .1, np.full(n, t * .07)]); E.append(np.zeros(n))
    F = [[l * 6 * n + j * n + i, l * 6 * n + j * n + i + 1, l * 6 * n + (j + 1) * n + i + 1, l * 6 * n + (j + 1) * n + i][:: 1 if l else -1] for l in (0, 1) for j in range(5) for i in range(n - 1)] + [[5 * n + i, 5 * n + i + 1, 11 * n + i + 1, 11 * n + i] for i in range(n - 1)]; b = ball(d[0][-1] + [0, .002, 0], .006, 5, 8); return put([d, (np.vstack(P), np.array(F), np.vstack(U), np.concatenate(E)), (*b, 0.)])
def scarf(S): # a headscarf: close round the face, falling over neck and shoulders
    n = 60; TH_ = np.linspace(-math.pi, math.pi, n + 1); ys = np.r_[np.full(13, 9.), np.linspace(1.70, 1.405, 17)]; al = np.radians(np.linspace(2, 88, 13)); R = []; Pp = []
    ax = lambda y: np.array([0, y, np.interp(y, [1.40, 1.50, 1.56, 1.62, 1.72], [-.010, -.008, .012, .028, .030])])
    for j in range(30):
        for th in TH_:
            if j < 13: c = C.copy(); d = np.array([math.sin(al[j]) * math.sin(th), math.cos(al[j]), math.sin(al[j]) * math.cos(th)])
            else: hem = 1.535 - .150 * max(0, math.cos(th)) ** 1.6 - .110 * max(0, -math.cos(th)) ** 1.6; yy = 1.70 + (hem - 1.70) * (j - 13) / 16.; c = ax(yy); d = np.array([math.sin(th), 0, math.cos(th)])
            h = S.big.ray_cast(Vector(c + d * .5), Vector(-d)); r = .5 - h[3] if h[0] is not None else 0; R.append(r); Pp.append((c, d))
    R = np.array(R).reshape(30, -1); pad = np.r_[np.full(13, .0095), np.interp(ys[13:], [1.40, 1.52, 1.60, 1.70], [.008, .020, .014, .0095])]; body_ = R + pad[:, None]; q = body_.copy()
    wdt = np.interp(ys[13:], [1.40, 1.47, 1.53, 1.60, 1.70], [.135, .118, .100, .092, .085]); q[13:] = np.maximum(q[13:], (wdt[:, None] * (.62 + .38 * np.abs(np.sin(TH_))[None])) * .94)
    for _ in range(26): m = q.copy(); m[1:-1] = q[1:-1] * .5 + (q[2:] + q[:-2]) * .25; m[:, 1:-1] = m[:, 1:-1] * .5 + (m[:, 2:] + m[:, :-2]) * .25; m[:, 0] = m[:, -1] = (m[:, 0] * 2 + m[:, 1] + m[:, -2]) / 4; q = np.maximum(m, body_)
    k = np.clip((np.arange(30) - 15) / 12., 0, 1)[:, None]; q += k * (.0060 * np.sin(TH_[None] * 9 + np.arange(30)[:, None] * .16) + .0042 * np.sin(TH_[None] * 17 - np.arange(30)[:, None] * .22)); q[:, -1] = q[:, 0]; P = np.array([c + d * r for (c, d), r in zip(Pp, q.ravel())])
    # the opening for the face
    ex, ey, cy = .0615, .0800, 1.6890; g = np.sqrt((P[:, 0] / ex) ** 2 + ((P[:, 1] - cy) / np.where(P[:, 1] > cy, ey * .92, ey)) ** 2) + 9. * (P[:, 2] < .05); w = n + 1; F = np.array([[j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i] for j in range(29) for i in range(n)]); keep = np.array([g[f].max() > 1.0 for f in F]); F = F[keep]; used = np.unique(F); inn = [v for v in used if g[v] < 1.0]
    for v in inn: s = 1 / g[v]; P[v, 0] *= s; P[v, 1] = cy + (P[v, 1] - cy) * s; h = S.big.ray_cast(Vector((P[v, 0], P[v, 1], .5)), Vector((0, 0, -1))); P[v, 2] = (h[0][2] if h[0] is not None else P[v, 2]) + .0085
    rim = np.zeros(len(P)); rim[inn] = 1; return P, F, np.c_[np.tile(TH_ * .10, 30), np.repeat(np.linspace(0, .5, 30), n + 1)], np.zeros(len(P))
KINDS = dict(hat_beanie=beanie, hat_santa=santa, hat_cap=cap, hat_scarf=scarf)
