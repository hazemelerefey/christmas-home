# The head: its own texture layout, painted skin (shade, blood, beard shadow, brows, pores), blinking, speaking and smiling shapes.
import numpy as np, json, math, sys, collections
from tailor import *
from scipy import ndimage as nd
OUT = '/home/user/xmas/build/person/'; TX, TY = 2048, 1024
T = H['T']
def headfaces():
    F = [f for f in H['F']['body'] if V[[c[0] for c in f]][:, 1].min() > 1.40]; keep = []
    for f in F: # neck and head only
        w = TW[[c[0] for c in f]]; 
        if (w[:, [RIG.ix['neck'], RIG.ix['head'], RIG.ix['jaw']]].sum(1)).min() > .02 or V[[c[0] for c in f]][:, 1].min() > 1.50 and abs(V[[c[0] for c in f]][:, 0]).max() < .13: keep.append(f)
    return keep
def warp(uv): # MakeHuman lays the head on its side: stand it up and give the face most of the room
    x, y = uv[:, 0] * 900, (1 - uv[:, 1]) * 900; isl = np.where(x > 575, np.where(y > 768, 2, 0), np.where(x < 150, 1, 3)); u, v = np.zeros(len(x)), np.zeros(len(x)); m = isl == 0
    dx, dy = -(y[m] - 465) / 305, (x[m] - 775) / 200; r = np.hypot(dx, dy) + 1e-9; k = 1.75 * r ** .62 / r / 1.6; u[m] = .5 + dx * k * .47; v[m] = .60 - dy * k * .42 # face centre a bit above the middle
    e = isl == 1; u[e] = .02 + (x[e] - 8) / 135 * .13; v[e] = .02 + (410 - y[e]) / 84 * .16; t = isl == 2; u[t] = .86 + (x[t] - 680) / 152 * .12; v[t] = .02 + (890 - y[t]) / 115 * .14; n = isl == 3; u[n] = .30 + (x[n] - 200) / 290 * .40; v[n] = .005 + (140 - y[n]) / 120 * .10
    return np.c_[u, v], isl
def raster(uv, tri, attrs, W=TX, H_=TY): # paints per-corner values into the texture
    out = np.zeros((H_, W, attrs.shape[-1]), np.float32); mask = np.zeros((H_, W), bool); p = uv * [W, H_] - .5
    for t, a in zip(p[tri], attrs):
        x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H_ - 1)
        if x1 < x0 or y1 < y0 or x1 - x0 > W * .3: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
        if abs(d) < 1e-9: continue
        b = ((X - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (Y - t[0, 1])) / d; c = ((t[1, 0] - t[0, 0]) * (Y - t[0, 1]) - (X - t[0, 0]) * (t[1, 1] - t[0, 1])) / d; m = (b >= -.02) & (c >= -.02) & (b + c <= 1.02); w = np.stack([1 - b - c, b, c], -1); out[Y[m], X[m]] = w[m] @ a; mask[Y[m], X[m]] = 1
    return out, mask
def noise(P, f, seed=0): # smooth 3D noise from sines, cheap and seamless
    r = np.random.RandomState(seed); s = np.zeros(P.shape[:-1], np.float32)
    for i in range(14): d = r.normal(size=3); d /= np.linalg.norm(d); s += np.sin((P @ d) * f * (.6 + .8 * r.rand()) + r.rand() * 6.28)
    return s / 3.2
def lattice(P, f, seed=0): # value noise on a 3D lattice, for pores
    q = P * f; i = np.floor(q).astype(np.int64); u = q - i; u = u * u * (3 - 2 * u); out = 0
    def h(a): x = (a[..., 0] * 73856093) ^ (a[..., 1] * 19349663) ^ (a[..., 2] * 83492791) ^ (seed * 2654435); x = (x ^ (x >> 13)) * 1274126177 & 0xffffffff; return ((x ^ (x >> 16)) & 0xffff) / 65535.
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): out = out + h(i + [dx, dy, dz]) * (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2])
    return out
def fix(name): return H['J'][name]
# ---- face movements from the model's own pose units
def units():
    D = human.D; L = open(D + '/poseunits/face-poseunits.bvh').read().split('\\n'.replace('\\\\n', '\\n')) if 0 else open(D + '/poseunits/face-poseunits.bvh').read().splitlines(); names = json.load(open(D + '/poseunits/face-poseunits.json'))['framemapping']; order = []; ch = {}; cur = None; i = 0
    while 'MOTION' not in L[i]:
        s = L[i].split()
        if s and s[0] in ('ROOT', 'JOINT'): cur = s[1]
        if s and s[0] == 'CHANNELS' and cur: order.append((cur, s[2:])); 
        i += 1
    fr = [np.array(l.split(), float) for l in L[i + 3:] if l.strip()]; out = {}
    for n, f in zip(names, fr):
        R = {}; k = 0
        for b, c in order:
            M = np.eye(3)
            for a in c:
                if a.endswith('rotation'): M = M @ rot({'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}[a[0]], f[k])
                k += 1
            if np.abs(M - np.eye(3)).max() > 1e-5: R[b] = M
        out[n] = R
    return out
FULL = list(H['bones']); FW = np.zeros((len(V), len(FULL)))
for b, l in H['W'].items(): a = np.array(l); FW[a[:, 0].astype(int), FULL.index(b)] += a[:, 1]
FW /= np.maximum(FW.sum(1, keepdims=True), 1e-9)
def face(mix, U): # mix: unit -> amount
    turns = {}
    for n, w in mix.items():
        for b, R in U[n].items():
            from mathutils import Matrix, Quaternion
            q = Quaternion().slerp(Matrix(R.tolist()).to_quaternion(), abs(w)); turns[b] = np.array(q.to_matrix()) @ turns.get(b, np.eye(3))
    M = {}
    def m(b):
        if b in M: return M[b]
        hd, tl, p = H['bones'][b]; L = np.eye(4)
        if b in turns: L[:3, :3] = turns[b]; L[:3, 3] = hd - turns[b] @ hd
        M[b] = (m(p) if p else np.eye(4)) @ L; return M[b]
    A = np.stack([m(b) for b in FULL]); Tm = np.einsum('vb,bij->vij', FW, A); return np.einsum('vij,vj->vi', Tm[:, :3, :3], V) + Tm[:, :3, 3] - V
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'faces':
    U = units(); print({n: list(U[n])[:4] for n in ('JawDrop', 'LeftUpperLidClosed', 'MouthLeftPullUp')}); look.clean(); C = look.stage((330, 420), 10); C.data.lens = 85
    ex = {'rest': {}, 'blink': {'LeftUpperLidClosed': 1, 'RightUpperLidClosed': 1}, 'jaw': {'JawDrop': .5}, 'smile': {'MouthLeftPullUp': .7, 'MouthRightPullUp': .7, 'LeftCheekUp': .4, 'RightCheekUp': .4}}
    for i, (n, m) in enumerate(ex.items()):
        o = look.mesh('b', V + face(m, U), BODY); e = look.mesh('e', V, np.vstack([faces('helper-l-eye'), faces('helper-r-eye')]), (.8, .8, .8), .1); look.shot(C, f'/tmp/f{i}.png', 15, (0, 1.70, .05), .95); bpy.data.objects.remove(o); bpy.data.objects.remove(e)
# ---- painting
def verts_ao(P, F, extra=(), rays=56, dist=.10, seed=1): # how open each point is to the sky, for soft contact shadows
    Fq = [tuple(int(i) for i in f if i >= 0) for f in F]; allP = [P]; allF = list(Fq); n = len(P)
    for q, f in extra: allP.append(q); allF += [tuple(int(i) + n for i in g if i >= 0) for g in f]; n += len(q)
    T_ = BVHTree.FromPolygons([tuple(p) for p in np.vstack(allP)], allF); N = normals(P, Fq); r = np.random.RandomState(seed); D = r.normal(size=(rays, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); out = np.zeros(len(P))
    for i, (p, m) in enumerate(zip(P, N)):
        d = D + m * 1.02; d /= np.linalg.norm(d, axis=1, keepdims=True); o = Vector(p + m * .0018); s = 0.
        for q in d:
            h = T_.ray_cast(o, Vector(q), dist)
            s += 1. if h[0] is None else min(1., h[3] / dist) ** 1.0 * .6
        out[i] = s / rays
    return out
def normals(P, F):
    N = np.zeros_like(P); F3 = []
    for f in F: F3 += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]
    F3 = np.array(F3); n = np.cross(P[F3[:, 1]] - P[F3[:, 0]], P[F3[:, 2]] - P[F3[:, 0]]); [np.add.at(N, F3[:, k], n) for k in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def paint():
    from PIL import Image, ImageDraw; from scipy.spatial import cKDTree
    F = headfaces(); c = np.array([[a[0] for a in f] for f in F]); t = np.array([[a[1] for a in f] for f in F]); uv, isl = warp(T[t.ravel()]); P = V; N = normals(P, [tuple(q) for q in BODY]); u = np.unique(c); ao = np.ones(len(V)); ix = {int(v): i for i, v in enumerate(u)}; sub = np.vectorize(ix.get)(c); ao[u] = verts_ao(P[u], sub, [(V, faces('helper-l-eye')), (V, faces('helper-r-eye'))], 64, .05)
    tri = np.vstack([np.arange(len(uv)).reshape(-1, 4)[:, [0, 1, 2]], np.arange(len(uv)).reshape(-1, 4)[:, [0, 2, 3]]]); att = np.c_[P, N, ao][c.ravel()]; A, mask = raster(uv, tri, att[tri]); i = nd.distance_transform_edt(~mask, return_distances=False, return_indices=True); A = A[i[0], i[1]]; X, Nn, AO = A[..., :3], A[..., 3:6], A[..., 6]
    x, y, z = np.abs(X[..., 0]), X[..., 1], X[..., 2]; eye = H['J']['l-eye']; E = np.array([eye[0], eye[1]]); vv, uu = np.mgrid[0:TY, 0:TX]; uu = (uu + .5) / TX; vv = (vv + .5) / TY; island = vv > .24
    # lips in the texture's own coordinates: a line at v0, with a bow above and a fuller curve below
    lx = np.abs(uu - .5) / .066; v0 = .4265; top_ = v0 + .034 * np.clip(1 - lx ** 2.2, 0, 1) * (1 - .22 * np.exp(-(lx / .13) ** 2)) ; bot = v0 - .046 * np.clip(1 - lx ** 2.4, 0, 1) ** .8; lip = sm(.006, -.004, vv - top_) * sm(.006, -.005, bot - vv) * (lx < 1.02) * island
    # beard: jaw, chin, upper lip and the top of the neck
    line = np.interp(z, [.02, .06, .10, .14], [1.695, 1.668, 1.650, 1.650]); beard = sm(.010, -.012, y - line) * sm(-.025, .02, z - .012) * sm(1.555, 1.585, y); lipup = sm(.034, .026, x) * sm(1.672, 1.664, y) * (z > .12); beard = np.maximum(beard, lipup) * (1 - sm(0, .5, lip)); beard *= 1 - .8 * sm(.010, .003, np.hypot(x - 0, (y - 1.6) * 0 + 9)); beard = np.clip(beard, 0, 1) * island
    # hair roots
    front = 1.772 - 1.9 * np.clip(x - .035, 0, 1) ** 1.35 * 2.2; scalp = sm(-.006, .008, y - np.where(z > .035, np.interp(x, [0, .03, .055, .068, .08], [1.777, 1.776, 1.762, 1.730, 1.700]), np.interp(z, [-.10, -.05, .0, .035], [1.615, 1.622, 1.68, 1.70]))) * island
    pore = lattice(X, 1500, 1) * .6 + lattice(X, 2600, 2) * .4; mott = noise(X, 90, 3) * .5 + noise(X, 210, 4) * .35 + noise(X, 480, 5) * .25; fine = lattice(X, 800, 7)
    cheek = np.exp(-(((x - .043) / .020) ** 2 + ((y - 1.683) / .016) ** 2)) * (z > .08); nose = np.exp(-((x / .014) ** 2 + ((y - 1.683) / .014) ** 2)) * (z > .14); ears = (isl_mask(uu, vv)) * 1.; lid = np.exp(-(((x - E[0]) / .021) ** 2 + ((y - E[1]) / .013) ** 2)); under = np.exp(-(((x - E[0] - .001) / .015) ** 2 + ((y - E[1] + .017) / .0055) ** 2)); chin = np.exp(-((x / .02) ** 2 + ((y - 1.615) / .014) ** 2)) * (z > .1)
    blood = .30 + .22 * cheek + .30 * nose + .30 * ears + .16 * lid + .14 * under + .10 * chin + .07 * mott; blood = np.where(island | (ears > 0), blood, .3); blood = blood * (1 - lip) + lip * (.86 + .08 * mott)
    shade = .985 + .030 * mott - .055 * sm(.55, .15, pore) * (1 - lip) - .05 * under - .05 * lid + .025 * cheek * 0 - .03 * sm(.62, .8, fine) * .6; shade *= 1 - .20 * lip * (1 - .3 * sm(.4, 1, (vv < v0) * 1.)); shade *= 1 - .45 * sm(.004, -.001, np.abs(vv - v0) - .0012) * (lx < .97) * island; fr = lattice(X, 420, 11); shade -= .10 * sm(.80, .90, fr) * np.exp(-(((x - .035) / .028) ** 2 + ((y - 1.69) / .02) ** 2)) * .8
    # height for the relief: pores, lip lines, fine creases
    hgt = -.9 * sm(.6, .2, pore) * (1 - .6 * lip) * .5 + .35 * (fine - .5) + .8 * lip * np.sin(uu * TX * .42 + mott * 4) * .30 + .5 * mott * .3; crease = sum(np.exp(-((y - (yy + .004 * np.sin(x * 70 + k))) / .0011) ** 2) * sm(.045, .02, x) for k, yy in enumerate((1.752, 1.764))) * (z > .10); hgt -= .8 * crease; shade -= .02 * crease
    gy, gx = np.gradient(nd.gaussian_filter(hgt, .8)); nx, ny = -gx * .55, -gy * .55
    # brows, hair by hair, looked up from the front
    fr_ = (z > .11) & island & (np.abs(X[..., 0]) < .075) & (y > 1.70) & (y < 1.76); q = np.argwhere(fr_); tree = cKDTree(X[fr_][:, :2]); S = 2; br = Image.new('L', (TX * S, TY * S), 0); dr = ImageDraw.Draw(br); r = np.random.RandomState(5)
    for s in (-1, 1):
        for k in range(330):
            a = r.rand() ** .92; cx = .0095 + a * .0455; cy = E[1] + .0182 + .0060 * math.sin(min(a / .68, 1) * math.pi / 2) - .0085 * max(0, (a - .66) / .34) ** 1.3; wd = np.interp(a, [0, .12, .5, 1], [.0030, .0043, .0036, .0008]); j = r.uniform(-1, 1); p = np.array([cx, cy + j * wd]); ang = np.interp(a, [0, .2, .6, 1], [1.25, .75, .25, -.18]) - j * .35 + r.normal() * .12; L_ = np.interp(a, [0, .3, 1], [.0058, .0085, .0065]) * r.uniform(.8, 1.15); pts = []
            for w in np.linspace(0, 1, 7): g = ang - .5 * w * (.6 + a); pts.append(p.copy()); p = p + np.array([math.cos(g), math.sin(g)]) * L_ / 6
            d, n_ = tree.query(np.array(pts) * [s, 1]); 
            if d.max() > .002: continue
            pp = q[n_][:, ::-1] * S + S / 2.; al = int(r.uniform(120, 235))
            for w in range(6): dr.line([tuple(pp[w]), tuple(pp[w + 1])], fill=al, width=3 if w < 3 else 2)
    brow = np.asarray(br.resize((TX, TY), Image.LANCZOS), np.float32) / 255; brow = np.clip(brow + .30 * nd.gaussian_filter(brow, 5), 0, 1); lash = sm(.0012, .0, np.abs(np.hypot((x - E[0]) / 1, 0) * 0 + 9))
    bn = lattice(X, 900, 21); dots = sm(.60, .74, lattice(X, 1900, 22)); B = np.clip(np.maximum(beard * (.45 + .55 * dots), 0), 0, 1); sc = scalp * (.72 + .28 * dots)
    a = np.stack([np.clip(shade * (.55 + .45 * np.clip(AO * 1.25, 0, 1)), 0, 1), np.clip(blood, 0, 1), np.clip(B * .5 * (1 - scalp) + sc * .5 + .5 * (scalp > .02), 0, 1)], -1); b = np.stack([.5 + nx * .5, .5 + ny * .5, brow], -1)
    f = lambda m: Image.fromarray((np.clip(m, 0, 1)[::-1] * 255 + .5).astype(np.uint8))
    f(a).save(OUT + 'skinA.png'); f(b).save(OUT + 'skinB.png'); np.savez(OUT + 'headuv.npz', c=c, uv=uv.reshape(-1, 4, 2), ao=ao); f(np.stack([beard, scalp, lip], -1)).resize((1024, 512)).save('/tmp/masks.png'); return a, b
def isl_mask(uu, vv): return (uu < .16) & (vv < .20)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'paint': paint()
