# From simulated cloth to finished clothes: pattern coordinates in metres, seam distances, pockets, plackets, buttons, collars.
from tailor import *
def parts_(F, T): # panels, with a front that is open from top to bottom counted as two
    for t in np.unique(T):
        k = np.where(T == t)[0]
        if t > 1: yield t, k; continue
        par = {int(v): int(v) for v in np.unique(F[k])}
        def find(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for q in F[k]:
            for v in q[1:]: par[find(int(v))] = find(int(q[0]))
        r = np.array([find(int(q[0])) for q in F[k]])
        for c in np.unique(r): yield t, k[r == c]
def pattern(R, F, T, W):
    """flattens every panel of the resting cloth without stretching it: metres across and along the thread"""
    look.clean(); P2, F2, own = [], [], []; uv = np.zeros((len(F), 4, 2))
    for t, ix_ in parts_(F, T):
        f = F[ix_]; u, inv = np.unique(f, return_inverse=True); inv = inv.reshape(f.shape); o = look.mesh(f'p{t}', R[u], inv); me = o.data; me.uv_layers.new(name='u'); bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        if t >= 2 and len(np.unique(T)) != 4 or t in (2, 3) and 4 in T: # sleeves are tubes: cut them open underneath
            e = {tuple(sorted(x.vertices[:])): x for x in me.edges}; c = R[u]; low = under(c, inv); 
            for a, b in zip(low, low[1:]):
                k = tuple(sorted((a, b)))
                if k in e: e[k].use_seam = True
        elif t in (4, 5) and len(np.unique(T)) > 4:
            e = {tuple(sorted(x.vertices[:])): x for x in me.edges}; low = under(R[u], inv)
            for a, b in zip(low, low[1:]):
                k = tuple(sorted((a, b)))
                if k in e: e[k].use_seam = True
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        try: bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=False, iterations=60, no_flip=True)
        except Exception as ex: print('slim', ex); bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=False)
        bpy.ops.object.mode_set(mode='OBJECT'); a = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', a); a = a.reshape(-1, 4, 2).astype(float); X = R[f]
        l3 = np.linalg.norm(X - np.roll(X, -1, 1), axis=-1); l2 = np.linalg.norm(a - np.roll(a, -1, 1), axis=-1); a *= np.median(l3 / np.maximum(l2, 1e-9)); vert = np.array([0, 1., 0]) if t < 2 or 4 not in T and len(np.unique(T)) == 4 else None
        if vert is None: s = 1 if t % 2 == 0 else -1; q = '.L' if s > 0 else '.R'; vert = RIG.J['arm' + q] - RIG.J['hand' + q]; vert /= np.linalg.norm(vert)
        A = (a - a.mean((0, 1))).reshape(-1, 2); h = (X @ vert).ravel(); h = h - h.mean(); g = np.linalg.lstsq(A, h, rcond=None)[0]; g /= np.linalg.norm(g); A = np.c_[A @ [g[1], -g[0]], A @ g]
        n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); d1, d2 = A.reshape(-1, 4, 2)[:, 1] - A.reshape(-1, 4, 2)[:, 0], A.reshape(-1, 4, 2)[:, 2] - A.reshape(-1, 4, 2)[:, 0]
        if np.median(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) < 0: A[:, 0] *= -1
        A[:, 1] += (X @ vert).mean(); x = X.reshape(-1, 3)
        if t < 2 and abs(x[:, 0].mean()) < .05: A[:, 0] -= np.median(A[np.abs(x[:, 0]) < .012, 0]) if (np.abs(x[:, 0]) < .012).any() else 0
        elif t < 2: m_ = np.abs(x[:, 0]) < np.abs(x[:, 0]).min() + .012; A[:, 0] -= np.median(A[m_, 0])
        uv[ix_] = A.reshape(-1, 4, 2)
    return uv
def under(P, F): # a line of edges along the bottom of a sleeve, from one end to the other
    L = loops(F); L = sorted(L, key=len)[-2:]; nb = collections.defaultdict(set); e = {}
    for q in F:
        for i in range(4): a, b = int(q[i]), int(q[(i + 1) % 4]); nb[a].add(b); nb[b].add(a)
    a = min(L[0], key=lambda i: P[i, 1]); ends = set(L[1]); import heapq; D = {a: 0}; pr = {}; h = [(0, a)]; c = {i: P[l].mean(0) for i, l in enumerate(L)}
    ax = c[1] - c[0]; ax /= np.linalg.norm(ax); dn = np.array([0, -1., 0]); dn -= (dn @ ax) * ax; dn /= np.linalg.norm(dn); mid = lambda p: np.linalg.norm(np.cross(p - c[0], ax)) - (p - c[0]) @ dn
    while h:
        d, v = heapq.heappop(h)
        if v in ends: break
        if d > D[v]: continue
        for w in nb[v]:
            n = d + np.linalg.norm(P[w] - P[v]) + 1.5 * max(0, mid(P[w]))
            if n < D.get(w, 1e9): D[w] = n; pr[w] = v; heapq.heappush(h, (n, w))
    out = [v]
    while out[-1] != a: out.append(pr[out[-1]])
    return out
def spread(n, edges, L, src): # shortest way over the cloth from a set of points
    import heapq; D = np.full(n, 9.); nb = collections.defaultdict(list)
    for (a, b), l in zip(edges, L): nb[a].append((b, l)); nb[b].append((a, l))
    h = [(0., int(s)) for s in src]; D[list(src)] = 0
    while h:
        d, v = heapq.heappop(h)
        if d > D[v] or d > .08: continue
        for w, l in nb[v]:
            if d + l < D[w]: D[w] = d + l; heapq.heappush(h, (d + l, w))
    return D
class Cloth:
    """a garment ready to finish: corners split where panels meet so that patterns break at the seams"""
    def __init__(s, file):
        d = np.load(file, allow_pickle=True); s.d = {k: d[k] for k in d.files}; F, T, W, R = d['F'], d['T'], d['W'], d['rest']; s.uv4 = pattern(R, F, T, W); E = sorted({tuple(sorted((int(q[i]), int(q[(i + 1) % 4])))) for q in F for i in range(4)}); L = [np.linalg.norm(R[a] - R[b]) for a, b in E]; vt = collections.defaultdict(set)
        for q, t in zip(F, T):
            for v in q: vt[int(v)].add(int(t))
        seam = [v for v, t in vt.items() if len(t) > 1]; bd = np.unique(borders(F)); s.seam = spread(len(R), E, L, seam); s.hem = spread(len(R), E, L, bd); key = {}; s.src = []; G = np.zeros_like(F); U = []
        for k, q in enumerate(F):
            for i in range(4):
                a = (int(q[i]), int(T[k]), *np.round(s.uv4[k, i], 4))
                if a not in key: key[a] = len(s.src); s.src.append(int(q[i])); U.append(s.uv4[k, i])
                G[k, i] = key[a]
        s.src = np.array(s.src); s.F = G; s.uv = np.array(U); s.T = T; s.W = W[s.src]; s.tag = np.zeros(len(s.src), int); s.tag[G.ravel()] = np.repeat(T, 4); s.F0 = F
        s.poses = [p for p in ('stand', 'sit', 'pockets') if p in d.files]
    def pos(s, p): return s.d[p][s.src]
    def locate(s, uv, tag): # where a point of the pattern sits in the mesh: corners and weights
        f = np.where(s.T == tag)[0]; q = s.uv[s.F[f]]; c = q.mean(1); out = []
        for p in np.atleast_2d(uv):
            best = None
            for k in np.argsort(((c - p) ** 2).sum(1))[:14]:
                for t in ((0, 1, 2), (0, 2, 3)):
                    a, b, d = q[k][list(t)]; m = np.array([b - a, d - a]).T
                    if abs(np.linalg.det(m)) < 1e-12: continue
                    x = np.linalg.solve(m, p - a); w = np.array([1 - x.sum(), *x]); e = -min(w.min(), 0)
                    if best is None or e < best[0]: best = (e, s.F[f[k]][list(t)], w)
                if best and best[0] <= 0: break
            out.append((best[1], best[2]))
        return np.array([o[0] for o in out]), np.array([o[1] for o in out])
    def on(s, at, p, off=0., N=None): # points of the pattern in one pose, lifted off the cloth
        i, w = at; P = s.pos(p); q = np.einsum('ij,ijk->ik', w, P[i])
        if N is None: n0 = vnormals(s.d[p], s.F0)[s.src]; N = np.einsum('ij,ijk->ik', w, n0[i]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        return q + N * (np.asarray(off).reshape(-1, 1) if np.ndim(off) else off), N
    def weights(s, at): i, w = at; return np.einsum('ij,ijk->ik', w, s.W[i])
def vnormals(P, F):
    N = np.zeros_like(P)
    for a, b, c in ((0, 1, 2), (0, 2, 3)): n = np.cross(P[F[:, b]] - P[F[:, a]], P[F[:, c]] - P[F[:, a]]); [np.add.at(N, F[:, k], n) for k in (a, b, c)]
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def grid(nx, ny): return np.array([[y * nx + x, y * nx + x + 1, (y + 1) * nx + x + 1, (y + 1) * nx + x] for y in range(ny - 1) for x in range(nx - 1)])
if __name__ == '__main__': # look at the flattened panels
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (1500, 700), (16, 16, 20)); d = ImageDraw.Draw(im); ox = 60
    for n in sys.argv[1:]:
        c = Cloth('/home/user/xmas/build/person/' + n + '.npz'); print(n, len(c.src), c.poses)
        for t in np.unique(c.T):
            q = c.uv4[c.T == t]; lo, hi = q.min((0, 1)), q.max((0, 1)); print(t, (hi - lo).round(3))
            for p in q[::1]: d.polygon([(ox + (a - lo[0]) * 420, 660 - (b - lo[1]) * 420) for a, b in p], outline=(230, 180, 120))
            ox += (hi[0] - lo[0]) * 420 + 25
    im.save('/tmp/pat.png')
