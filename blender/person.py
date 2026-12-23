# Puts the whole person together and writes it out for the app: skin, eyes, hands, shoes and every piece of clothing, in three poses.
import json, struct
from head import *; from cloth import *; import shoes as SH
ST, SI, PO = (frame_pose((p, p, 0)) for p in ('stand', 'sit', 'pockets')); MP = {'stand': ST, 'sit': SI, 'pockets': PO}; pieces = []
def bones4(W): i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w = w / w.sum(1, keepdims=True); b = np.round(w * 255).astype(int); b[:, 0] += 255 - b.sum(1); return i.astype(np.uint8), b.astype(np.uint8)
def lim(W): i, b = bones4(W); o = np.zeros_like(W); np.put_along_axis(o, i.astype(int), b / 255., 1); return o
def tri(F): 
    o = []
    for f in F: f = [int(i) for i in f if i >= 0]; o += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]
    return np.array(o)
def add(name, P, F, W, uv=None, extra=None, sit=None, pock=None, ao=None, info=None, m1=None, m2=None, m3=None, N=None):
    """P and the poses are given in the cutting pose; extra: four bytes per point for the drawing code"""
    n = len(P); F3 = tri(F); g = lambda Q: normals(Q, F3) if N is None else N(Q); e = np.zeros((n, 4)) if extra is None else np.asarray(extra); a = np.full((n, 4), 1.) if ao is None else np.asarray(ao); bi, bw = bones4(W); P = np.asarray(P); pieces.append(dict(name=name, P=P, N=g(P), sit=np.zeros((n, 3)) if sit is None else sit - P, Ns=g(P if sit is None else sit), pock=np.zeros((n, 3)) if pock is None else pock - P, Np=g(P if pock is None else pock), uv=np.zeros((n, 2)) if uv is None else uv, e=e, ao=a, bi=bi, bw=bw, F=F3, morph=None if m1 is None else np.stack([m1, m2, m3], 1), info=info or {})); print('\npiece', name, n, len(F3), info or '', flush=True)
def back(P, W, pose): return RIG.unskin(P, lim(W), MP[pose])
def body_piece(name, sel, extra=None): # some of the skin, without texture
    f = np.array(sel); u, i = np.unique(f, return_inverse=True); i = i.reshape(f.shape); add(name, V[u], i, RIG.W[u], np.full((len(u), 2), .5), None if extra is None else extra[u], ao=np.tile(np.clip(verts_ao(V[u], i, (), 40, .05) * 1.1, 0, 1)[:, None], 4))
FACES = {'blink': {'LeftUpperLidClosed': 1., 'RightUpperLidClosed': 1., 'LeftLowerLidUp': .15, 'RightLowerLidUp': .15}, 'jaw': {'JawDrop': .32, 'lowerLipDown': .1}, 'smile': {'MouthLeftPullUp': .55, 'MouthRightPullUp': .55, 'LeftCheekUp': .5, 'RightCheekUp': .5, 'LeftLowerLidUp': .4, 'RightLowerLidUp': .4}}
import human
def pull(): d = np.zeros_like(V); i, x = human.target('expression/units/caucasian/mouth-corner-puller'); d[i] = x * .1; d[:, 0] = np.where(np.abs(V[:, 0]) < 1e-4, 0, d[:, 0]); return d # the corners of the mouth, up and out
def skins():
    d = np.load(OUT + 'headuv.npz'); c, uv, ao = d['c'], d['uv'], d['ao']; U = units(); key, src, tuv, G = {}, [], [], np.zeros_like(c)
    for k in range(len(c)):
        for i in range(4):
            a = (int(c[k, i]), *np.round(uv[k, i], 3))
            if a not in key: key[a] = len(src); src.append(int(c[k, i])); tuv.append(uv[k, i])
            G[k, i] = key[a]
    PULL = pull(); src = np.array(src); S = face({'MouthLeftPullUp': .22, 'MouthRightPullUp': .22, 'LeftCheekUp': .12, 'RightCheekUp': .12}, U) + PULL * .38; B = V + S; nm = lambda Q: vn_body(Q, src)
    dl = {k: face(q, U) for k, q in FACES.items()}; dl['smile'] = dl['smile'] + PULL * .9; W = RIG.W
    full = B; add('head', B[src], G, W[src], np.array(tuv), ao=np.tile(ao[src][:, None], 4), m1=dl['blink'][src], m2=dl['jaw'][src], m3=dl['smile'][src], N=lambda Q: vnormals(full, BODY)[src], info={'eye': H['J']['l-eye'].round(4).tolist()})
    for s, n in ((1, 'l'), (-1, 'r')): # eyeballs turn about their centre in the drawing code
        f = faces(f'helper-{n}-eye'); u, i = np.unique(f, return_inverse=True); q = V[u]; e = np.zeros((len(u), 4)); e[:, 0] = s > 0; add('eye' + n, q, i.reshape(f.shape), W[u], (q[:, :2] - H['J'][f'{n}-eye'][:2]) * 20 + .5, e)
        la, lf, lw, lu, m = [], [], [], [], []
        for j in (1, 2):
            f = [x for x in H['F'][f'helper-{n}-eyelashes-{j}']]; c_ = np.array([[a[0] for a in x] for x in f]); t_ = np.array([[a[1] for a in x] for x in f]); u, i = np.unique(c_, return_inverse=True)
            if B[u][:, 1].mean() < H['J'][f'{n}-eye'][1]: continue
            tt = np.zeros((len(u), 2)); tt[i.reshape(-1)] = T[t_.ravel()]; o = len(np.vstack(la)) if la else 0; la.append(B[u]); lf.append(i.reshape(c_.shape) + o); lw.append(W[u]); from_ = np.min(np.linalg.norm(B[u][:, None] - B[np.unique(BODY)][None][:, np.linalg.norm(B[np.unique(BODY)] - B[u].mean(0), axis=1) < .03], axis=2), axis=1); lu.append(np.c_[np.abs(B[u][:, 0]) * 6, np.clip(from_ / np.quantile(from_, .92), 0, 1) * (.52 if j == 1 else 1) + (.48 if j == 1 else 0)]); m.append(u)
        u = np.concatenate(m); add('lash' + n, np.vstack(la), np.vstack(lf), np.vstack(lw), np.vstack(lu), m1=dl['blink'][u], m2=dl['jaw'][u], m3=dl['smile'][u])
    f = np.vstack([faces('helper-upper-teeth'), faces('helper-lower-teeth')]); u, i = np.unique(f, return_inverse=True); add('teeth', V[u], i.reshape(f.shape), W[u], m1=dl['blink'][u] * 0, m2=dl['jaw'][u], m3=dl['blink'][u] * 0)
    hw = W[:, [RIG.ix[b + d] for b in ('hand', 'thumb', 'thumb2', 'fing', 'fing2') for d in ('.L', '.R')]].sum(1); fw = W[:, [RIG.ix[b + d] for b in ('fore', 'twist') for d in ('.L', '.R')]].sum(1); lw = W[:, [RIG.ix['shin' + d] for d in ('.L', '.R')]].sum(1); ftw = W[:, [RIG.ix[b + d] for b in ('foot', 'toe') for d in ('.L', '.R')]].sum(1); ex = hands_paint(); wr = np.array([min(np.linalg.norm(p - RIG.J['hand.L']), np.linalg.norm(p - RIG.J['hand.R'])) for p in V])
    hand = [q for q in BODY if hw[q].max() > .02 or fw[q].min() > .5 and wr[q].min() < .06]; hs = {tuple(q) for q in hand}; body_piece('hands', hand, ex); aw = W[:, [RIG.ix['arm' + d] for d in ('.L', '.R')]].sum(1)
    body_piece('arms', [q for q in BODY if (fw[q] + aw[q]).min() > .5 and tuple(q) not in hs], ex); body_piece('legs', [q for q in BODY if V[q][:, 1].max() < .80 and ftw[q].max() < .95], ex)
def vn_body(Q, src): return None
def hands_paint(): # blood at the knuckles and finger tips, nails
    e = np.zeros((len(V), 4)); e[:, 0] = .30
    for d in '.L', '.R':
        for k in range(1, 6):
            hd, tl, _ = H['bones'][f'finger{k}-3{d}']; r = np.linalg.norm(V - tl, axis=1); e[:, 0] = np.maximum(e[:, 0], .30 + .28 * np.exp(-(r / .014) ** 2)); d_ = (tl - hd) / np.linalg.norm(tl - hd); kn = H['bones'][f'finger{k}-2{d}'][0]; e[:, 0] = np.maximum(e[:, 0], .30 + .18 * np.exp(-(np.linalg.norm(V - kn, axis=1) / .011) ** 2)); kn = H['bones'][f'finger{k}-1{d}'][0]; e[:, 0] = np.maximum(e[:, 0], .30 + .16 * np.exp(-(np.linalg.norm(V - kn, axis=1) / .014) ** 2))
    for d in '.L', '.R': ax = RIG.J['fing' + d] - RIG.J['hand' + d]; ax /= np.linalg.norm(ax); m = V[:, 0] * (1 if d == '.L' else -1) > 0; e[m, 1] = np.clip(((V[m] - RIG.J['hand' + d]) @ ax) / .1 * .5 + .5, 0, 1)
    return np.clip(e, 0, 1)
def shoe_piece(kind='derby'):
    d = np.load(OUT + f'shoe_{kind}.npz'); P, F, M = d['P'], [[i for i in f if i >= 0] for f in d['F'].tolist()], d['M']; key, src, mat, G = {}, [], [], []
    for f, m in zip(F, M):
        g = []
        for v in f:
            k = (v, int(m)); 
            if k not in key: key[k] = len(src); src.append(v); mat.append(int(m))
            g.append(key[k])
        G.append(g)
    P = P[src]; mat = np.array(mat); jt = RIG.J['toe.L']; ax = RIG.J['toe.L'] - RIG.J['foot.L']; ax[1] = 0; ax /= np.linalg.norm(ax); t = sm(-.03, .02, (P - jt) @ ax); ao = np.clip(verts_ao(P, G, (), 40, .04) * 1.1, 0, 1)
    A, GG, W, E, Q = [], [], [], [], []
    for s, n in ((1, '.L'), (-1, '.R')): w = np.zeros((len(P), len(BONES))); w[:, RIG.ix['foot' + n]] = 1 - t; w[:, RIG.ix['toe' + n]] = t; o = len(A) * len(P); A.append(P * [s, 1, 1]); GG += [[i + o for i in (g if s > 0 else g[::-1])] for g in G]; W.append(w); E.append(np.c_[mat / 8., np.zeros((len(P), 3))]); Q.append(ao)
    add('shoe_' + kind, np.vstack(A), GG, np.vstack(W), np.vstack(A)[:, [0, 2]], np.vstack(E), ao=np.tile(np.concatenate(Q)[:, None], 4))
# ---- clothes with their trimmings. extra bytes: distance to the nearest seam, distance to the hem, kind of part, spare
SD, HD = .032, .064; KIND = dict(fur=8, cloth=0, collar=1, placket=2, pocket=3, button=4, cuff=5, rib=6, band=7)
def ext(n, seam, hem, kind, tag=0): return np.c_[np.clip(np.broadcast_to(seam, n) / SD, 0, 1), np.clip(np.broadcast_to(hem, n) / HD, 0, 1), np.broadcast_to(kind, n) / 16., np.broadcast_to(tag, n) / 16.]
def others(p, *names): return [(o[p], o['F']) for o in names]
def wear(name, C, occ, parts=(), kinds=None):
    """C: the cloth; parts: extra pieces as dicts with points per pose, faces, weights, pattern coordinates and bytes; occ: what else is near, per pose"""
    k = np.zeros(len(C.src)); 
    for t, v in (kinds or {}).items(): k[C.tag == t] = v
    P = {p: C.pos(p) for p in C.poses}; F = C.F; W = C.W; info = {'panels': {int(t): np.round([*C.uv[C.tag == t].min(0), *C.uv[C.tag == t].max(0)], 4).tolist() for t in np.unique(C.tag)}}; uv = C.uv + np.c_[C.tag * 0., np.zeros(len(C.uv))]; E = ext(len(C.src), C.seam[C.src], C.hem[C.src], k, C.tag)
    for q in parts:
        o = len(W); F = np.vstack([F, np.array([list(f) + [f[-1]] * (4 - len(f)) for f in q['F']]) + o]); W = np.vstack([W, q['W']]); uv = np.vstack([uv, q['uv']]); E = np.vstack([E, q['e']]); P = {p: np.vstack([P[p], q['P'][p]]) for p in P}
    for p in ('sit', 'pockets'): P.setdefault(p, None)
    ao = np.ones((len(W), 4)); 
    for j, p in enumerate(('stand', 'sit', 'pockets')): ao[:, j] = ao[:, 0] if P[p] is None else np.clip(verts_ao(P[p], F, occ(p), 44, .14) * 1.12, 0, 1)
    B = {p: back(P[p], W, p) if P[p] is not None else None for p in P}; tri_ = [[a for a in dict.fromkeys(int(i) for i in f)] for f in F]; add(name, B['stand'], tri_, W, uv, E, B['sit'], B['pockets'], ao, info)
def patch(C, tag, U, V_, off, kind, bevel=.0035, seam=None): # a second layer sewn on the cloth: a grid over the pattern
    g = np.array([[u, v] for v in V_ for u in U]); at = C.locate(g, tag); nx, ny = len(U), len(V_); d = np.minimum.reduce([g[:, 0] - U[0], U[-1] - g[:, 0], g[:, 1] - V_[0], V_[-1] - g[:, 1]]); lift = np.where(d < 1e-6, .0002, off); F = grid(nx, ny); q = C.on(at, 'stand', lift)[0]; n = np.cross(q[F[0][1]] - q[F[0][0]], q[F[0][2]] - q[F[0][0]]); 
    if n @ C.on(at, 'stand')[1][0] < 0: F = F[:, ::-1]
    return dict(P={p: C.on(at, p, lift)[0] for p in C.poses}, F=F, W=C.weights(at), uv=g, e=ext(len(g), np.maximum(d, .0), 9, kind))
def buttons(C, tag, pts, r=.0056): # little discs with a rim
    P, F, W, U, E = {p: [] for p in C.poses}, [], [], [], []; n = 10; prof = [(1., 0.), (1., .0022), (.72, .0030), (.60, .0021), (0, .0021)]; at = C.locate(pts, tag); o = 0
    for p in C.poses:
        c, N = C.on(at, p, .0022)
        for a, m in zip(c, N):
            x = np.cross([0, 1., 0], m); x /= np.linalg.norm(x); y = np.cross(m, x)
            for s, h in prof: P[p] += [a + (x * math.cos(k) + y * math.sin(k)) * r * s + m * h for k in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for b, w in zip(range(len(pts)), C.weights(at)):
        for j in range(len(prof) - 1): F += [[o + j * n + k, o + j * n + (k + 1) % n, o + (j + 1) * n + (k + 1) % n, o + (j + 1) * n + k] for k in range(n)]
        o += n * len(prof); W += [w] * (n * len(prof)); U += [[math.cos(k) * s, math.sin(k) * s] for s, h in prof for k in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    return dict(P={p: np.array(P[p]) for p in P}, F=np.array(F), W=np.array(W), uv=np.array(U), e=ext(len(U), 9, 9, KIND['button']))
def neckline(C): # the neck edge of the cloth from one side of the opening round the back to the other
    P = C.d['cut']; l = max(loops(C.F0), key=lambda l: P[l, 1].max()); top_ = max(P[i, 1] for i in l if P[i, 2] > .06 and abs(P[i, 0]) < .05); ok = [not (abs(P[i, 0]) < .075 and P[i, 2] > .04 and P[i, 1] < 1.5035) and P[i, 1] > 1.46 for i in l]
    if all(ok): f = min(range(len(l)), key=lambda k: abs(P[l[k], 0]) * 9 - P[l[k], 2]); l = l[f:] + l[:f]
    else: k = next(k for k in range(len(l)) if not ok[k - 1] and ok[k]); l = l[k:] + l[:k]; n = next((k for k in range(len(l)) if not ok[(k + l_off(ok)) % len(l)]), len(l)); l = l[:n]
    print('neck edge', len(l), P[l[0]].round(3), P[l[-1]].round(3)); return l[::-1] if P[l[2], 0] < P[l[-3], 0] else l
def l_off(ok): return next(k for k in range(len(ok)) if not ok[k - 1] and ok[k])
def hemfold(C, off=.0028): # the cloth turns in at every open edge, so an edge has thickness
    nk = {i for i in max(loops(C.F0), key=lambda l: C.d['cut'][l, 1].max()) if C.d['cut'][i, 1] > 1.43}; b = {e for e in map(tuple, borders(C.F0))}; ks = [k for k, q in enumerate(C.F0) if any(tuple(sorted((int(q[i]), int(q[(i + 1) % 4])))) in b for i in range(4)) and not set(map(int, q)) & nk]; edge = {i for e in b for i in e}
    f = C.F[ks]; u, i = np.unique(f, return_inverse=True); i = i.reshape(f.shape); src = C.src[u]; free = np.array([0. if int(v) in edge else 1. for v in src]); P = {}
    for p in C.poses: P[p] = C.pos(p)[u] - vnormals(C.d[p], C.F0)[src] * (off * (free * .9 + .1))[:, None]
    return dict(P=P, F=i[:, ::-1], W=C.W[u], uv=C.uv[u], e=ext(len(u), C.seam[src], C.hem[src], 0, C.tag[u]))
def collar(C): # a shirt collar: a band that hugs the neck and a leaf that folds over it and ends in two points
    l = neckline(C); out = {}; m = len(l); s = np.linspace(0, 1, 57); side = np.minimum(s, 1 - s) * 2; pt = np.clip(1 - side / .34, 0, 1) ** 1.5; hug = sm(.0, .30, side); n = len(s); T_ = [0, .18, .4, .62, .82, 1.]
    for p in C.poses:
        q = C.d[p][l]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; d /= d[-1]; cu = np.stack([np.interp(s, d, q[:, k]) for k in range(3)], 1)
        for _ in range(8): cu[1:-1] = cu[1:-1] * .5 + (cu[2:] + cu[:-2]) * .25
        J = RIG.joints(MP[p]); ax = J['head'] - J['neck']; ax /= np.linalg.norm(ax); c0 = J['neck'] + ax * -.01 + [0, 0, .004]; o = cu - c0; o -= (o @ ax)[:, None] * ax; o /= np.linalg.norm(o, axis=1, keepdims=True); tan = np.gradient(cu, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True); B_ = bvh(bodyin(p), BODY); S_ = bvh(C.d[p], C.F0)
        h = .026 + .014 * sm(0, .5, side); top = cu + ax * h[:, None] - o * .010
        for i in range(n):
            a, nn, k, dd = B_.find_nearest(Vector(top[i]), .12); a, nn = np.array(a), np.array(nn); r = (top[i] - a) @ nn; w = hug[i]; nn = nn - (nn @ ax) * ax; nn /= np.linalg.norm(nn); top[i] += nn * ((.0190 + .010 * (1 - w)) - r)
        for _ in range(3): top[1:-1] = top[1:-1] * .5 + (top[2:] + top[:-2]) * .25
        th = np.radians(np.interp(side, [0, .25, .55, 1], [20, 30, 34, 24])); L = .048 + .034 * pt; rows = [cu, cu * .45 + top * .55 + o * .0012, top, top + ax * .0032 + o * .0022, top + ax * .0030 + o * .0062]; f0 = top + o * .0082; away = np.where(s < .5, 1, -1)[:, None] * tan
        for t in T_: rows.append(f0 + o * (t * L * np.sin(th) + .004 * math.sin(t * math.pi))[:, None] - ax * (t * L * np.cos(th))[:, None] + away * (pt * t * .024)[:, None])
        r = np.array(rows)
        for i in range(5, len(rows)):
            for k in range(n):
                a, nn, _, dd = S_.find_nearest(Vector(r[i, k]), .08)
                if a is None: continue
                e_ = (Vector(r[i, k]) - a).dot(nn); g_ = .0050
                if e_ < g_: r[i, k] = np.array(Vector(r[i, k]) + nn * (g_ - e_))
        for i in range(6, len(rows)):
            for _ in range(2): r[i, 1:-1] = r[i, 1:-1] * .5 + (r[i, 2:] + r[i, :-2]) * .25
        u_ = r[-1] - r[-2]; under = [r[-1] - o * .0024, r[-3] - o * .0030]; out[p] = np.array([*r, *under]).reshape(-1, 3); nr = len(rows) + 2
    F = grid(n, nr); at = np.array([l[int(round(x * (m - 1)))] for x in s]); W = np.tile(C.d['W'][at], (nr, 1)); W = np.tile(np.mean(C.d['W'][at], 0), (len(W), 1)) * .6 + W * .4; R3 = out['stand'].reshape(nr, n, 3); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R3[2], axis=0), axis=1))]; hh = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R3.mean(1), axis=0), axis=1))]; e = np.array([min(abs(hh[nr - 3] - hh[b]) if b > 3 else 9, a, ln[-1] - a) for b in range(nr) for a in ln]); uv = np.array([[a - ln[-1] / 2, b] for b in hh for a in ln])
    q = out['stand']; f = F[(n - 1) * 7 + n // 2]; nn = np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]]); c = q[f].mean(0) - RIG.joints(ST)['neck']; c[1] = 0
    if nn @ c < 0: F = F[:, ::-1]
    return dict(P=out, F=F, W=W, uv=uv, e=ext(len(uv), np.minimum(e, 9), 9, KIND['collar']))
def neckband(C, w=.021, th=.0016, rib=True): # the ribbed band round the neck of a T-shirt or jumper
    l = neckline(C); m = len(l); n = 49; s = np.linspace(0, 1, n); out = {}; rows = [(-.22, .0010), (-.20, th * 1.6), (0, th * 2.0), (.45, th * 2.1), (.85, th * 1.7), (1., th * .8), (.96, -th * .3), (.40, -th * .4)]
    for p in C.poses:
        q = C.d[p][l + [l[0]]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; d /= d[-1]; cu = np.stack([np.interp(s, d, q[:, k]) for k in range(3)], 1)
        for _ in range(6): cu = cu * .5 + (np.vstack([cu[1:], cu[1:2]]) + np.vstack([cu[-2:-1], cu[:-1]])) * .25
        J = RIG.joints(MP[p]); ax = J['head'] - J['neck']; ax /= np.linalg.norm(ax); o = cu - J['neck'] - [0, 0, .012]; o -= (o @ ax)[:, None] * ax; o /= np.linalg.norm(o, axis=1, keepdims=True); up = ax * .80 - o * .60; nn = ax * .60 + o * .80; B_ = bvh(bodyin(p), BODY); r = []
        for a, h in rows: r.append(cu + up * (a * w) + nn * h)
        r = np.array(r)
        for i in range(len(rows)):
            for k in range(n):
                a, u, _, dd = B_.find_nearest(Vector(r[i, k]), .06)
                if a is not None: e_ = (Vector(r[i, k]) - a).dot(u); g_ = .0058 + rows[i][1]; r[i, k] = np.array(Vector(r[i, k]) + u * max(0, g_ - e_))
        out[p] = r.reshape(-1, 3)
    F = grid(n, len(rows)); at = np.array([l[int(round(x * m)) % m] for x in s]); W = np.tile(C.d['W'][at], (len(rows), 1)); q = out['stand']; f = F[n * 2 + n // 2]; nn = np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]]); c = q[f].mean(0) - RIG.joints(ST)['neck']
    if nn @ c < 0: F = F[:, ::-1]
    ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[n * 2:n * 3], axis=0), axis=1))]; return dict(P=out, F=F, W=W, uv=np.array([[a, b * w] for b, _ in rows for a in ln]), e=ext(n * len(rows), np.repeat([9, 9, .004, 9, 9, 9, 9, 9], n), 9, KIND['band']))
def rollneck(): # the thin jumper under the shirt: only what shows, the folded neck and a little chest
    R_ = [sorted(NECK[k], key=lambda i: math.atan2(V[i, 0], V[i, 2] - V[list(NECK[k])][:, 2].mean())) for k in range(0, 7)]; n = 40; th = np.linspace(-math.pi, math.pi, n, endpoint=False); ring = []
    for l in R_: q = V[l]; c = q.mean(0); a = np.arctan2(q[:, 0], q[:, 2] - c[2]); o = np.argsort(a); a, q = a[o], q[o]; a3 = np.r_[a - 2 * math.pi, a, a + 2 * math.pi]; q3 = np.vstack([q, q, q]); ring.append((np.stack([np.interp(th, a3, q3[:, k]) for k in range(3)], 1), c))
    def at(k, off): i = min(int(k), 5); t = k - i; p = ring[i][0] * (1 - t) + ring[i + 1][0] * t; c = ring[i][1] * (1 - t) + ring[i + 1][1] * t; o = p - c; o[:, 1] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True); return p + o * off + 0
    rows = [(6, .006), (5, .0062), (4, .0065), (3, .007), (1.8, .0072), (.6, .0074), (-.1, .0082), (-.35, .0102), (-.1, .0125), (.5, .0140), (1.2, .0146), (1.9, .0148), (2.6, .0142), (2.95, .0118)]; P = []; hh = [0.]
    for k, o in rows: P.append(at(max(k, 0), o) + [0, max(-k, 0) * .016, 0])
    P = np.array(P); wr = np.sin(th * 3 + 1) * .0016 + np.sin(th * 7) * .0008
    for j in range(8, 13): P[j, :, 1] += wr * (1 - abs(j - 10) / 3) * 1.4; q = P[j] - P[j].mean(0); P[j] += q / np.linalg.norm(q, axis=1, keepdims=True) * (np.sin(th * 5 + j * 1.3) * .0011)[:, None]
    for a, b in zip(P, P[1:]): hh.append(hh[-1] + np.linalg.norm(b - a, axis=1).mean())
    F = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(len(rows) - 1) for i in range(n)]; ne = [v for k in range(5, 7) for v in NECK[k]]; low = V[ne]; pts = P.reshape(-1, 3); Ws = []; al = np.concatenate([list(NECK[k]) for k in range(0, 9)]); 
    for p in pts: d = np.linalg.norm(V[al] - p, axis=1); j = np.argsort(d)[:5]; w = 1 / (d[j] + 1e-3); Ws.append((TW[al[j]] * w[:, None]).sum(0) / w.sum())
    # chest: the skin a few millimetres out
    ch = [q for q in BODY if V[q][:, 1].max() < 1.535 and V[q][:, 1].min() > 1.33 and np.abs(V[q][:, 0]).max() < .17 and TW[q][:, [RIG.ix['arm.L'], RIG.ix['arm.R']]].sum(1).max() < .25]; ch = np.array(ch); u, i = np.unique(ch, return_inverse=True); i = i.reshape(ch.shape); N = normals(V, [tuple(q) for q in BODY]); cp = V[u] + N[u] * .0045; o = len(pts); f = np.vstack([np.array(F), i + o]); nn = np.cross(pts[F[200][1]] - pts[F[200][0]], pts[F[200][2]] - pts[F[200][0]]); c = pts[F[200]].mean(0); c[1] = 0
    if nn @ c < 0: f[:len(F)] = f[:len(F), ::-1]
    P_ = np.vstack([pts, cp]); W_ = np.vstack([np.array(Ws), TW[u]]); uv = np.vstack([np.array([[a * .06, b] for b in hh for a in th]), V[u][:, :2]]); e = ext(len(P_), 9, 9, np.r_[np.full(o, KIND['rib']), np.full(len(u), 0.)]); ao = np.clip(verts_ao(P_, f, [(V, BODY)], 40, .05) * 1.2, 0, 1); add('rollneck', P_, f, W_, uv, e, ao=np.tile(ao[:, None], 4))
def bodyin(p): return RIG.skin(V, RIG.W, MP[p])
def glasses():
    import specs
    for n, fn in specs.KINDS.items(): P, F, e = fn(); W = np.zeros((len(P), len(BONES))); W[:, RIG.ix['head']] = 1; add(n, P, F, W, P[:, :2] * [1, 1] - [0, 1.7], np.c_[e, np.zeros((len(e), 3))])
import re
def drape(P): # things on the head that hang down follow the neck and chest lower down
    W = np.zeros((len(P), len(BONES))); y = P[:, 1]; c = sm(1.565, 1.47, y); n = sm(1.66, 1.57, y) * (1 - c); W[:, RIG.ix['chest']] = c; W[:, RIG.ix['neck']] = n * .6; W[:, RIG.ix['head']] = 1 - c - n * .6; return W
def hairs():
    import hair; S = face({'MouthLeftPullUp': .22, 'MouthRightPullUp': .22, 'LeftCheekUp': .12, 'RightCheekUp': .12}, units()); B = V + S; N = vnormals(B, BODY); H_ = hair.Wide(B, BODY, N); d2 = {k: face(q, units()) for k, q in FACES.items()}; from scipy.spatial import cKDTree; K = cKDTree(B[np.unique(BODY)]); ub = np.unique(BODY)
    for n, fn in hair.STYLES.items():
        g = fn(H_); W = np.zeros((len(g['P']), len(BONES))); W[:] = drape(g['P'] if re.search('long|pony|bob', n) else g['P'] * 0 + 9); ao = np.clip(hair.occl(g, H_), .15, 1); mo = {}
        if n.startswith('beard'): j = ub[K.query(g['P'])[1]]; W = RIG.W[j]; mo = dict(m1=d2['blink'][j], m2=d2['jaw'][j], m3=d2['smile'][j])
        add(n, g['P'], g['F'], W, g['uv'], g['e'], ao=np.tile(ao[:, None], 4), N=lambda Q, g=g: g['N'], **mo)
_s = np.load(OUT + 'shoe_derby.npz'); _P = np.vstack([_s['P'], _s['P'] * [-1, 1, 1]]); SF_ = [[int(i) for i in q if i >= 0] for q in np.vstack([_s['F'], np.where(_s['F'][:, ::-1] >= 0, _s['F'][:, ::-1] + len(_s['P']), -1)])]; _W = np.zeros((len(_P), len(BONES))); _W[:len(_s['P']), RIG.ix['foot.L']] = 1; _W[len(_s['P']):, RIG.ix['foot.R']] = 1; SHOE = lambda M: RIG.skin(_P, _W, M)
def calm(C, reach=.05, it=7): # takes the crumple out of the open edges, as a pressed hem would
    F = C.F0; b = borders(F); nb = collections.defaultdict(set); lp = collections.defaultdict(set); nk = {i for i in max(loops(F), key=lambda l: C.d['cut'][l, 1].max()) if C.d['cut'][i, 1] > 1.43}
    for q in F:
        for i in range(4): x, y = int(q[i]), int(q[(i + 1) % 4]); nb[x].add(y); nb[y].add(x)
    for x, y in b: lp[x].add(y); lp[y].add(x)
    ids = [i for i in range(len(C.hem)) if C.hem[i] < reach and i not in nk]; w = np.array([(1 - C.hem[i] / reach) ** .7 for i in ids]) * .85; ns = [list(lp[i]) if i in lp else list(nb[i]) for i in ids]
    for p in C.poses:
        P = C.d[p].astype(float)
        for _ in range(it): P[ids] += (np.array([P[n].mean(0) for n in ns]) - P[ids]) * w[:, None]
        C.d[p] = P
def noarms_(F): a = [RIG.ix[b + d] for b in ('arm', 'fore', 'twist', 'hand', 'thumb', 'thumb2', 'fing', 'fing2') for d in ('.L', '.R')]; w = TW[:, a].sum(1); return np.array([q for q in F if w[q].max() < .5])
def straighten(C, reach=.17, it=160): # long waves out of a hanging front edge, and the cloth beside it follows
    from scipy.spatial import cKDTree
    F = C.F0; lp = collections.defaultdict(set); cut = C.d['cut']; b = borders(F); [(lp[x].add(y), lp[y].add(x)) for x, y in b]; ed = [i for i in lp if abs(cut[i, 0]) < .06 and cut[i, 2] > 0 and cut[i, 1] < 1.47]; ns = [list(lp[i]) for i in ed]; fixed = np.array([1. if len(lp[i]) != 2 or cut[i, 1] > 1.44 or any(n not in set(ed) for n in lp[i]) else 0. for i in ed]); K = cKDTree(cut[ed]); d, j = K.query(cut); w = np.clip(1 - d / reach, 0, 1); w = (w * w * (3 - 2 * w)) * (cut[:, 2] > -.02) * (np.sign(cut[:, 0] + 1e-9) == np.sign(cut[ed][j][:, 0] + 1e-9))
    for p in C.poses:
        if p == 'sit': continue
        P = C.d[p].astype(float); E = P[ed].copy(); Q = P.copy()
        for _ in range(it): m = np.array([Q[n].mean(0) for n in ns]); Q[ed] = np.where(fixed[:, None] > 0, Q[ed], Q[ed] * .4 + m * .6)
        C.d[p] = P + (Q[ed] - E)[j] * w[:, None]
def basetop(): # a plain fitted T-shirt for under open jackets
    a = [RIG.ix[b + d] for b in ('arm', 'fore', 'twist', 'hand', 'thumb', 'thumb2', 'fing', 'fing2') for d in ('.L', '.R')]; w = TW[:, a].sum(1); f = np.array([q for q in BODY if V[q][:, 1].min() > .90 and V[q][:, 1].max() < 1.555 and w[q].max() < .7 and (V[q][:, 1].max() < 1.50 or np.abs(V[q][:, 0]).min() > .075 or V[q][:, 2].max() < .02)]); u, i = np.unique(f, return_inverse=True); i = i.reshape(f.shape); N = normals(V, [tuple(q) for q in BODY]); s = np.zeros(len(V)); P = V[u] + N[u] * .0058; add('base', P, i, TW[u], np.c_[P[:, 0], P[:, 1]], ext(len(u), 9, 9, 0.), ao=np.tile(np.clip(verts_ao(P, i, [], 32, .06) * 1.1, 0, 1)[:, None], 4))
def bottoms(n):
    tr = Cloth(OUT + n + '1.npz'); tr.poses = ['stand', 'sit']; calm(tr, .10 if n == 'trousers' else .04, 16 if n == 'trousers' else 4)
    for p in tr.poses: M = MP[p]; C_ = tr.d[p]; k = C_[:, 1] < .30; C_[k] = outside(C_[k], [bvh(SHOE(M), SF_)], .0075); C_ = tr.d[p]
    tr.d['pockets'] = tr.d['stand']; return tr
def tops(n):
    sh = Cloth(OUT + n + '1_stand.npz'); sh.d['pockets'] = np.load(OUT + n + '1_pockets.npz')['pockets']; sh.poses = ['stand', 'sit', 'pockets']; calm(sh, .03, 3); g = .0125 if n in ('shirt', 'jacket') else .008
    if n == 'jacket': straighten(sh)
    for p in sh.poses: C_ = sh.d[p]; k = (sh.d['cut'][:, 1] > 1.33) & (np.abs(sh.d['cut'][:, 0]) < .17); C_[k] = outside(C_[k], [bvh(bodyin(p), BODY)], g)
    return sh
def dress():
    T = {n: bottoms(n) for n in ('trousers', 'joggers', 'shorts')}; S = {n: tops(n) for n in ('shirt', 'tee', 'sweater', 'jacket')}; tr, sh = T['trousers'], S['shirt']; g = lambda p: tr.d[p]
    for n, c in T.items(): wear(n, c, lambda p: [(bodyin(p), noarms_(BODY))] + ([(sh.d[p], sh.F0)] if p != 'pockets' else []), [hemfold(c)])
    for n, c in S.items():
        parts = []; U = c.uv[c.tag == 0]; hi = U[np.abs(U[:, 0]) < .05][:, 1].max(); lo = U[np.abs(U[:, 0]) < .05][:, 1].min(); print(n, 'front', lo, hi)
        if n == 'shirt':
            vs = np.linspace(lo + .001, hi - .001, 40); parts = [patch(c, 0, np.array([.0005, .0025, .0175, .0325, .0345]), vs, .0016, KIND['placket'])]; py = 1.335; px = np.array([.062, .064, .084, .105, .126, .147, .168, .170]); parts.append(patch(c, 0, px, np.r_[py - .138, py - .136, np.linspace(py - .115, py - .02, 5), py - .002, py], .0022, KIND['pocket'])); b = np.arange(hi - .012, lo + .10, -.092); parts.append(buttons(c, 0, np.c_[np.full(len(b), .0175), b])); parts.append(collar(c))
        if n == 'jacket':
            for sx in (-1, 1):
                for py, h, x0, x1 in ((1.34, .135, .085, .205), (1.075, .185, .080, .235)): px = np.r_[x0, x0 + .002, np.linspace(x0 + .02, x1 - .02, 4), x1 - .002, x1] * sx; px = np.sort(px); parts.append(patch(c, 0, px, np.r_[py - h, py - h + .002, np.linspace(py - h + .02, py - .02, 5), py - .002, py], .0030, KIND['pocket'])); parts.append(buttons(c, 0, np.array([[(x0 + x1) / 2 * sx, py - .018]])))
            parts.append(collar(c))
        if n in ('tee', 'sweater'): parts.append(neckband(c, *((.021, .0016) if n == 'tee' else (.030, .0030))))
        parts.append(hemfold(c)); wear(n, c, lambda p: [(bodyin(p), BODY), (g(p), tr.F0)], parts, {4: KIND['band' if n == 'sweater' else 'cuff'], 5: KIND['band' if n == 'sweater' else 'cuff']} if n != 'tee' else None)
    basetop(); rollneck()
def hats():
    import hats as HT, hair; S = face({'MouthLeftPullUp': .22, 'MouthRightPullUp': .22, 'LeftCheekUp': .12, 'RightCheekUp': .12}, units()); B = V + S; H_ = hair.Wide(B, BODY, vnormals(B, BODY))
    for n, fn in HT.KINDS.items(): P, F, uv, k = fn(H_); W = drape(P if n == 'hat_scarf' else P * 0 + 9); add(n, P, F, W, uv, np.c_[np.ones(len(P)), np.ones(len(P)), k, np.zeros(len(P))], ao=np.tile(np.clip(verts_ao(P, F, [(B, BODY)], 32, .04) * 1.2, 0, 1)[:, None], 4))
def enc(p): # one tight block of bytes per point
    n = len(p['P']); sc = 16000.; oct_ = lambda N: (np.where((N[:, 2:] >= 0), (N / np.abs(N).sum(1, keepdims=True))[:, :2], (1 - np.abs((N / np.abs(N).sum(1, keepdims=True))[:, [1, 0]])) * np.where((N[:, :2]) >= 0, 1, -1)) * 127).round().astype(np.int8); i16 = lambda a: np.clip(np.round(a * sc), -32767, 32767).astype('<i2'); pad = np.zeros((n, 1), '<i2')
    a = np.empty(n, dtype=[('p', '<i2', 4), ('s', '<i2', 4), ('k', '<i2', 4), ('n', 'i1', 4), ('n2', 'i1', 4), ('uv', '<i2', 2), ('bi', 'u1', 4), ('bw', 'u1', 4), ('e', 'u1', 4), ('ao', 'u1', 4)]); a['p'] = np.hstack([i16(p['P']), pad]); a['s'] = np.hstack([i16(p['sit']), pad]); a['k'] = np.hstack([i16(p['pock']), pad]); a['n'] = np.hstack([oct_(p['N']), oct_(p['Ns'])]); a['n2'] = np.hstack([oct_(p['Np']), np.zeros((n, 2), np.int8)]); a['uv'] = i16(p['uv']); a['bi'] = p['bi']; a['bw'] = p['bw']; a['e'] = np.round(np.clip(p['e'], 0, 1) * 255); a['ao'] = np.round(np.clip(p['ao'], 0, 1) * 255); m = b''
    if p['morph'] is not None: q = np.clip(np.round(p['morph'] / .03 * 127), -127, 127).astype(np.int8); z = np.zeros((n, 3, 4), np.int8); z[:, :, :3] = q; m = z.tobytes()
    return a.tobytes(), m
def save(name):
    out = b''; J = []
    for p in pieces:
        v, m = enc(p); ix = p['F'].astype('<u4').tobytes(); J.append(dict(name=p['name'], n=len(p['P']), t=len(p['F']), v=len(out), stride=len(v) // len(p['P']), morph=len(out) + len(v) if m else 0, i=len(out) + len(v) + len(m), info=p['info'])); out += v + m + ix
    json.dump(dict(pieces=J, bones=BONES, par=[BONES.index(PAR[b]) if PAR[b] else -1 for b in BONES], joints=[RIG.J[b].round(5).tolist() for b in BONES], poses={k: {b: np.round(m, 5).ravel().tolist() for b, m in POSES[k].items()} for k in ('stand', 'pockets', 'sit')}, sit=MOVE['sit'][1]), open(OUT + name + '.json', 'w')); open(OUT + name + '.raw', 'wb').write(out); print('saved', len(out) // 1024, 'KB')
if __name__ == '__main__' and len(sys.argv) > 1: # one garment, to look at the messages
    c = tops(sys.argv[1]); print({int(t): (c.uv[c.tag == t].min(0).round(3).tolist(), c.uv[c.tag == t].max(0).round(3).tolist()) for t in np.unique(c.tag)}); neckline(c)
elif __name__ == '__main__': skins(); shoe_piece('derby'); shoe_piece('runner'); hairs(); glasses(); hats(); dress(); save('man')
