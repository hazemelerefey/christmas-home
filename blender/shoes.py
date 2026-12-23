# Chunky lace-up shoes grown around the foot itself: upper from the inflated foot, thick rubber sole, welt, tongue, laces and seams.
from tailor import *
import bmesh
def footframe(): # the left foot flat on the floor: heel to toe direction and centre
    w = TW[:, [RIG.ix['foot.L'], RIG.ix['toe.L']]].sum(1); P = V[(w > .8)[:len(V)] & (np.arange(len(V)) < len(V))]; b = np.unique(BODY); m = b[(w[b] > .8)]; P = V[m]; c = P.mean(0); u, s_, vt = np.linalg.svd((P - c)[:, [0, 2]]); d = vt[0]; d = d if d[1] > 0 else -d; return np.array([d[0], 0, d[1]]), P
def poly(o): m = o.data; return np.array([v.co[:] for v in m.vertices]), [tuple(p.vertices) for p in m.polygons]
def build(kind='derby', tris=1500):
    look.clean(); d, FP = footframe(); side = np.cross([0, 1, 0], d); f = [q for q in BODY if (TW[q][:, [RIG.ix['foot.L'], RIG.ix['toe.L'], RIG.ix['shin.L']]].sum(1) > .5).all() and V[q][:, 1].max() < .16]; f = np.array(f); u, F = np.unique(f, return_inverse=True); F = F.reshape(f.shape); P = V[u].copy(); org = np.array([FP[:, 0].mean(), 0, FP[:, 2].mean()]); L = np.stack([side, [0, 1, 0], d]); Q = (P - org) @ L.T # x across, y up, z along the foot
    z0, z1 = Q[Q[:, 1] < .05][:, 2].min(), Q[:, 2].max(); ln = z1 - z0; print('foot', ln, Q[:, 0].min(), Q[:, 0].max())
    o = look.mesh('foot', Q, F); bpy.context.view_layer.objects.active = o; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    def mod(t, **k):
        m = o.modifiers.new(t, t); [setattr(m, a, b) for a, b in k.items()]; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    n = np.array([v.normal[:] for v in o.data.vertices]); p = np.array([v.co[:] for v in o.data.vertices]) + n * .010; o.data.vertices.foreach_set('co', p.astype(np.float32).ravel()); mod('REMESH', mode='VOXEL', voxel_size=.0045); mod('SMOOTH', iterations=26, factor=.5); p, fc = poly(o)
    # lengthen, square and lift the toe box, keep a flat bottom for the sole
    cx = lambda t: np.interp(t, [0, .3, .7, 1.05], [-.012, -.014, -.010, .004]); SO = {'slim': .018, 'runner': .038}.get(kind, .027); t = (p[:, 2] - z0) / ln; k = np.clip((t - .55) / .4, 0, 1); p[:, 2] += .012 * k; toe = np.clip((t - .72) / .25, 0, 1); p[:, 1] += toe * .009 * (p[:, 1] > .012); p[:, 0] = cx(t) + (p[:, 0] - cx(t)) * (1 - .30 * np.clip((t - .80) / .24, 0, 1) ** 2); p[:, 0] *= 1 + .06 * k; p[:, 1] = np.maximum(p[:, 1], .004) + SO - .004; o.data.vertices.foreach_set('co', p.astype(np.float32).ravel()); mod('SMOOTH', iterations=6, factor=.5)
    # cut the opening: a tilted plane at the ankle
    bm = bmesh.new(); bm.from_mesh(o.data); hz = z0 + ln * .30; geo = bm.verts[:] + bm.edges[:] + bm.faces[:]; ah = (.098 if kind != 'boot' else .150); bmesh.ops.bisect_plane(bm, geom=geo, plane_co=(0, ah, hz), plane_no=(0, 1, -.16), clear_outer=True); bm.to_mesh(o.data); bm.free(); up, uf = poly(o); print('upper', len(up)); return o, up, uf, dict(z0=z0, ln=ln, SO=SO, org=org, L=L)
def tube(path, r, n=6, closed=False, flat=1.):
    path = np.array(path, float); m = len(path); T = np.gradient(path, axis=0) if not closed else np.roll(path, -1, 0) - np.roll(path, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; up = np.array([0, 1., 0]); P, F = [], []
    for i in range(m):
        s = np.cross(up, T[i]); s = s / (np.linalg.norm(s) + 1e-9); u = np.cross(T[i], s); rr = r if np.isscalar(r) else r[i]
        for k in range(n): a = 2 * math.pi * k / n; P.append(path[i] + s * math.cos(a) * rr + u * math.sin(a) * rr * flat)
    for i in range(m if closed else m - 1):
        for k in range(n): a, b = i * n + k, i * n + (k + 1) % n; c, d = ((i + 1) % m) * n + (k + 1) % n, ((i + 1) % m) * n + k; F.append((a, b, c, d))
    if not closed: P += [path[0], path[-1]]; e = len(P); F += [(e - 2, (k + 1) % n, k) for k in range(n)] + [(e - 1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n) for k in range(n)]
    return np.array(P), F
def lathe_sole(up, SO, rows): # an outline around the upper, with a profile of (height, how far out)
    from scipy.spatial import ConvexHull
    q = up[up[:, 1] < SO + .03][:, [0, 2]]; h = q[ConvexHull(q).vertices]; c = h.mean(0); a = np.linspace(0, 2 * np.pi, 96, endpoint=False); R = []
    for t in a: # support distance keeps it smooth and convex
        d = np.array([math.sin(t), math.cos(t)]); R.append(((h - c) @ d).max())
    R = np.array(R); pts = []
    for i, t in enumerate(a): # envelope of the support lines
        d0, d1 = np.array([math.sin(a[i - 1]), math.cos(a[i - 1])]), np.array([math.sin(t), math.cos(t)]); pts.append(c + np.linalg.solve(np.stack([d0, d1]), [R[i - 1], R[i]]))
    pts = np.array(pts); 
    for _ in range(26): pts = pts * .5 + (np.roll(pts, 1, 0) + np.roll(pts, -1, 0)) * .25
    d_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([pts, pts[:1]]), axis=0), axis=1))]; q_ = np.vstack([pts, pts[:1]]); e_ = np.linspace(0, d_[-1], 45)[:-1]; pts = np.stack([np.interp(e_, d_, q_[:, 0]), np.interp(e_, d_, q_[:, 1])], 1)
    n = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); n = np.stack([n[:, 1], -n[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); n *= np.sign(((pts - c) * n).sum(1, keepdims=True)); P, F = [], []; m = len(pts)
    for y, o in rows: P += [[p[0], y, p[1]] for p in pts + n * o]
    for r in range(len(rows) - 1):
        for i in range(m): F.append((r * m + i, r * m + (i + 1) % m, (r + 1) * m + (i + 1) % m, (r + 1) * m + i))
    P.append([c[0], rows[0][0], c[1]]); F += [((i + 1) % m, i, len(P) - 1) for i in range(m)]; return np.array(P), F
def shoe(kind='derby', keep=520):
    o, up, uf, I = build(kind); z0, ln, SO = I['z0'], I['ln'], I['SO']; T = bvh(up, uf); Z = lambda t: z0 + ln * t
    def drop_(x, z, off=0.):
        q, n, k, d = T.ray_cast(Vector((x, .3, z)), Vector((0, -1, 0))); return None if q is None else np.array(q + n * off)
    def line(pts, off, m=26): # a curve given from above, laid on the upper
        pts = np.array(pts); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; from scipy.interpolate import CubicSpline as CS; c = CS(d, pts); r = [drop_(*c(t), off) for t in np.linspace(0, d[-1], m)]; return [p for p in r if p is not None]
    parts = [] # (points, faces, material): 0 upper, 1 sole, 2 laces, 3 seams, 4 tongue
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = keep * 2 / sum(len(f) - 2 for f in uf); dg = bpy.context.evaluated_depsgraph_get(); o.data = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); a, f = poly(o); parts.append((a, f, 0))
    rows = [(0, -.002), (.004, .006), (SO * .30, .0105), (SO * .42, .0085), (SO * .50, .0070), (SO * .62, .0110), (SO * .90, .0095), (SO + .010, .0070), (SO + .016, .0045), (SO + .0165, -.005)] if kind == 'runner' else None
    parts.append((*lathe_sole(up, SO, rows or [(0, .001), (.003, .005), (SO * .58, .0055), (SO * .64, .003), (SO * .70, .0055), (SO + .005, .0065), (SO + .008, .003), (SO + .0085, -.006)]), 1))
    rim = [v for v in range(len(up)) if False]
    if kind == 'derby':
        parts.append((*tube(line([(-.046, Z(.50)), (-.045, Z(.66)), (-.034, Z(.82)), (-.006, Z(.875)), (.020, Z(.80)), (.029, Z(.66)), (.027, Z(.50))], .0002, 30), .0019, 4), 3)) # apron seam
        for s in (-1, 1): parts.append((*tube(line([(-.011 + s * .013, Z(.62)), (-.011 + s * .026, Z(.60)), (-.012 + s * .036, Z(.50)), (-.012 + s * .041, Z(.42))], .0004, 12), .0015, 4), 3))
    if kind == 'runner':
        for y_ in (.0, .012): parts.append((*tube(line([(-.050, Z(.60 + y_)), (-.040, Z(.74 + y_)), (-.010, Z(.80 + y_)), (.022, Z(.73 + y_)), (.034, Z(.60 + y_))], .0004, 26), .0022, 4), 3))
        for s_ in (-1, 1):
            for q_ in (0, 1): parts.append((*tube(line([(-.010 + s_ * .020, Z(.60 - q_ * .10)), (-.010 + s_ * .033, Z(.50 - q_ * .10)), (-.011 + s_ * .040, Z(.42 - q_ * .10))], .0006, 12), .0030, 4), 3))
    L = [.64, .58, .52, .46, .405]; w = [.013, .015, .017, .019, .020]
    for i, (t, x) in enumerate(zip(L, w)): # laces
        for s in (-1, 1):
            j = min(i + 1, len(L) - 1); a, b = drop_(-.011 - s * x, Z(t), .0024), drop_(-.011 + s * w[j], Z(L[j]), .0024)
            if a is None or b is None: continue
            mid = (a + b) / 2 + [0, .0052, 0]; parts.append((*tube([a, a * .6 + mid * .4 + [0, .0022, 0], mid, b * .6 + mid * .4 + [0, .0022, 0], b], .0023, 4, flat=.8), 2))
    k = drop_(-.011, Z(.40), .005)
    if k is not None:
        for s in (-1, 1):
            loop = [k, k + [s * .014, .006, .006], k + [s * .034, .000, .012], k + [s * .040, -.010, .004], k + [s * .026, -.004, -.004], k + [s * .008, .001, 0]]; end = [k, k + [s * .010, .002, .012], k + [s * .022, -.007, .026], k + [s * .029, -.016, .036]]
            from scipy.interpolate import CubicSpline as CS
            for q in (loop, end): q = np.array(q); parts.append((*tube(CS(np.arange(len(q)), q)(np.linspace(0, len(q) - 1, 8)), .0019, 4), 2))
        parts.append((*tube([k + [-.006, .001, 0], k + [0, .003, 0], k + [.006, .001, 0]], .0042, 6), 2))
    # collar roll around the opening
    e = [v for l in loops_any(uf) for v in l]; 
    for l in loops_any(uf):
        if up[l, 1].mean() > .05: q = up[l]; c = q.mean(0); q = q[np.argsort(np.arctan2(q[:, 0] - c[0], q[:, 2] - c[2]))][::max(1, len(q) // 22)]; parts.append((*tube(q, .0045, 5, closed=True), 0))
    P, F, M = [], [], []; n = 0
    for a, f, k in parts: P.append(a); F += [tuple(int(i) + n for i in q) for q in f]; M += [k] * len(f); n += len(a)
    P = np.vstack(P) @ I['L'] + I['org']; P[:, 1] = np.maximum(P[:, 1], 0); return P, F, np.array(M)
def loops_any(F):
    b = collections.Counter(tuple(sorted((q[i], q[(i + 1) % len(q)]))) for q in F for i in range(len(q))); nb = collections.defaultdict(list); out = []; seen = set()
    for (i, j), n in b.items():
        if n == 1: nb[i].append(j); nb[j].append(i)
    for s in nb:
        if s in seen: continue
        r = [s]; seen.add(s); st = [s]
        while st:
            x = st.pop()
            for y in nb[x]:
                if y not in seen: seen.add(y); r.append(y); st.append(y)
        out.append(r)
    return out
if __name__ == '__main__':
    kind = sys.argv[1] if len(sys.argv) > 1 else 'derby'; P, F, M = shoe(kind); print('upper tris', sum(len(f) - 2 for f in F), len(P)); np.savez(f'/home/user/xmas/build/person/shoe_{kind}.npz', P=P, F=np.array([list(f) + [-1] * (4 - len(f)) for f in F]), M=M)
    look.clean(); C = look.stage((520, 420), 12); C.data.lens = 60; cols = [(.045, .032, .027), (.028, .024, .022), (.03, .022, .02), (.02, .014, .012), (.04, .03, .025)]
    for k in range(5):
        f = [F[i] for i in np.where(M == k)[0]]
        if f: look.mesh(str(k), P, f, cols[k], .42 if k == 0 else .7)
    t = (P[:, 0].mean(), .05, P[:, 2].mean())
    for i, (y, h) in enumerate(((50, .25), (8, .15), (98, .1), (30, .55))): look.shot(C, f'/tmp/h{i}.png', y, t, .75, h)
