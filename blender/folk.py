# The rest of the family: other bodies made from the same mesh, so every garment, shoe, hat and hair style can be refitted by moving it along with the body.
import json, sys; from tailor import *; from human import load, MAN
from scipy.spatial import cKDTree
B0 = '/home/user/xmas/build/person/'
def mix(sex, age, c=.48, a=.27, s=.25, h=0., muscle=.8): # the overall build
    g = f'{sex}-{age}'; r = {f'macrodetails/caucasian-{g}': c, f'macrodetails/african-{g}': a, f'macrodetails/asian-{g}': s, f'macrodetails/universal-{g}-averagemuscle-averageweight': muscle, f'macrodetails/universal-{g}-minmuscle-averageweight': 1 - muscle, f'macrodetails/proportions/{g}-averagemuscle-averageweight-idealproportions': .4}
    if h: r[f"macrodetails/height/{g}-averagemuscle-averageweight-{'max' if h > 0 else 'min'}height"] = abs(h)
    return r
FOLK = {
    'woman': {**mix('female', 'young', .46, .30, .24, .02), 'head/head-oval': .55, 'cheek/*-cheek-bones-incr': .30, 'nose/nose-scale-vert-incr': .10, 'nose/nose-width2-decr': .30, 'nose/nose-point-up': .30, 'nose/nose-hump-decr': .3, 'chin/chin-width-decr': .28, 'mouth/mouth-scale-horiz-incr': .15, 'mouth/mouth-angles-up': .30, 'mouth/mouth-lowerlip-volume-incr': .25, 'mouth/mouth-upperlip-volume-incr': .15, 'eyes/*-eye-scale-incr': .42, 'eyes/*-eye-corner2-up': .28, 'eyes/*-eye-height2-incr': .15, 'ears/*-ear-wing-decr': .4},
    'grandpa': {**mix('male', 'old', .50, .25, .25, -.05), 'head/head-square': .20, 'cheek/*-cheek-bones-incr': .25, 'nose/nose-scale-vert-incr': .25, 'nose/nose-hump-incr': .25, 'chin/chin-width-incr': .10, 'mouth/mouth-angles-up': .35, 'eyes/*-eye-scale-incr': .15, 'ears/*-ear-scale-incr': .25, 'stomach/stomach-pregnant-incr': .18},
    'grandma': {**mix('female', 'old', .50, .26, .24, -.04), 'head/head-round': .30, 'cheek/*-cheek-volume-incr': .25, 'nose/nose-width2-decr': .15, 'nose/nose-point-up': .15, 'mouth/mouth-angles-up': .42, 'eyes/*-eye-scale-incr': .28, 'ears/*-ear-wing-decr': .3},
    'boy': {**mix('male', 'child', .48, .27, .25, .10), 'head/head-round': .25, 'nose/nose-point-up': .30, 'nose/nose-width2-decr': .15, 'mouth/mouth-angles-up': .38, 'eyes/*-eye-scale-incr': .22, 'cheek/*-cheek-volume-incr': .15},
    'girl': {**mix('female', 'child', .46, .28, .26, .05), 'head/head-oval': .25, 'nose/nose-point-up': .32, 'nose/nose-width2-decr': .25, 'mouth/mouth-angles-up': .40, 'eyes/*-eye-scale-incr': .30, 'cheek/*-cheek-volume-incr': .18},
}
def wnormals(P, F, weld): # point normals; weld: points at the same place count as one
    k = np.arange(len(P))
    if weld: _, k = np.unique(np.round(P, 5), axis=0, return_inverse=True); k = k.ravel()
    n = np.zeros((k.max() + 1, 3)); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); [np.add.at(n, k[F[:, i]], c) for i in range(3)]; n = n[k]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
def unoct(o): e = o / 127.; n = np.c_[e, 1 - np.abs(e).sum(1)]; t = np.maximum(-n[:, 2:], 0); n[:, :2] -= np.where(n[:, :2] >= 0, t, -t); return n / np.linalg.norm(n, axis=1, keepdims=True)
def oct(n): p = n / np.abs(n).sum(1, keepdims=True); q = np.where(p[:, 2:] >= 0, p[:, :2], (1 - np.abs(p[:, [1, 0]])) * np.where(p[:, :2] >= 0, 1, -1)); return np.clip(np.round(q * 127), -127, 127).astype(np.int8)
J0 = json.load(open(B0 + 'man.json')); R = open(B0 + 'man.raw', 'rb').read(); body = np.unique(BODY); HF = H['F']; grp = lambda g: np.unique([a[0] for f in HF[g] for a in f])
def build(name):
    h = load(FOLK[name]); V2 = h['V']; D = V2 - V; out = b''; rig = Rig(h); lm = np.unique([i for i in body if V[i, 1] > 1.60]); face_ = lm[(V[lm, 2] > .05) & (V[lm, 1] > 1.66) & (V[lm, 1] < 1.76)]; ears = lm[(np.abs(V[lm, 0]) > .068) & (V[lm, 1] > 1.66) & (V[lm, 1] < 1.76)]
    A = np.c_[V[np.r_[face_, ears]], np.ones(len(face_) + len(ears))]; fit = np.linalg.lstsq(A, V2[np.r_[face_, ears]], rcond=None)[0]; K = cKDTree(V[body]); Kh = cKDTree(V[lm])
    for p in J0['pieces']:
        a = np.frombuffer(R, dtype=np.uint8, count=p['n'] * p['stride'], offset=p['v']).reshape(p['n'], p['stride']); P = np.frombuffer(a[:, :6].tobytes(), '<i2').reshape(-1, 3) / 16000.; n0 = unoct(np.frombuffer(a[:, 24:26].tobytes(), np.int8).reshape(-1, 2).astype(float)); F = np.frombuffer(R, '<u4', p['t'] * 3, p['i']).reshape(-1, 3).astype(int); n = p['name']
        if n in ('eyel', 'eyer', 'lashl', 'lashr', 'teeth'):
            g = {'eyel': ['helper-l-eye'], 'eyer': ['helper-r-eye'], 'lashl': ['helper-l-eyelashes-1', 'helper-l-eyelashes-2'], 'lashr': ['helper-r-eyelashes-1', 'helper-r-eyelashes-2'], 'teeth': ['helper-upper-teeth', 'helper-lower-teeth']}[n]; s = np.unique(np.concatenate([grp(x) for x in g])); d, j = cKDTree(V[s]).query(P, 3); w = 1 / (d ** 2 + 1e-9); w /= w.sum(1, keepdims=True); Q = P + (D[s][j] * w[..., None]).sum(1)
        elif n.startswith('glass'): Q = np.c_[P, np.ones(len(P))] @ fit
        else:
            near = n in ('head', 'hands', 'arms', 'legs'); tree, ids = (Kh, lm) if n.startswith(('hair', 'hat', 'beard')) else (K, body); k = 4 if near else 14; d, j = tree.query(P, k); w = 1 / (d ** 2 + (1e-8 if near else 2e-4)); w /= w.sum(1, keepdims=True); Q = P + (D[ids][j] * w[..., None]).sum(1)
        weld = n in ('head', 'hands', 'arms', 'legs') or n.startswith('shoe'); N = n0 + wnormals(Q, F, weld) - wnormals(P, F, weld); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; r = np.zeros(p['n'], dtype=[('d', '<i2', 3), ('n', 'i1', 2)]); r['d'] = np.clip(np.round((Q - P) * 16000), -32767, 32767); r['n'] = oct(N); out += r.tobytes()
    open(B0 + f'folk_{name}.raw', 'wb').write(out); json.dump(dict(joints=[rig.J[b].round(5).tolist() for b in BONES], height=float(V2[body][:, 1].max()), eye=h['J']['l-eye'].round(4).tolist()), open(B0 + f'folk_{name}.json', 'w')); print(name, 'height', V2[body][:, 1].max().round(3), 'hips', rig.J['hips'].round(3), 'largest move', np.abs(D[body]).max().round(3), len(out) // 1024, 'KB', flush=True)
for n in (sys.argv[1:] or FOLK): build(n)
