# The human base: MakeHuman's free (CC0) mesh, shaped into a face and build of our own. Metres, y up, facing +z, feet on 0.
import numpy as np, json, os, sys
D = os.environ.get('MH', '/home/claude/makehumancommunity/makehuman/makehuman/data')
def obj(p):
    v, t, f, g = [], [], {}, None
    for l in open(p):
        s = l.split()
        if not s: continue
        if s[0] == 'v': v.append([float(x) for x in s[1:4]])
        elif s[0] == 'vt': t.append([float(x) for x in s[1:3]])
        elif s[0] == 'g': g = s[1]; f.setdefault(g, [])
        elif s[0] == 'f': f.setdefault(g, []).append([[int(x) - 1 for x in a.split('/')[:2]] for a in s[1:]])
    return np.array(v), np.array(t), f
def target(name):
    i, d = [], []
    for l in open(f'{D}/targets/{name}.target'):
        s = l.split()
        if len(s) == 4 and s[0][0] != '#': i.append(int(s[0])); d.append([float(x) for x in s[1:]])
    return np.array(i, int), np.array(d).reshape(-1, 3)
def shape(V, recipe):
    V = V.copy()
    for n, w in recipe.items():
        if not w: continue
        for m in ([n.replace('*', 'l'), n.replace('*', 'r')] if '*' in n else [n]):
            i, d = target(m); V[i] += d * w
    return V
MAN = {
    # the build: average, a little tall
    'macrodetails/caucasian-male-young': .48, 'macrodetails/african-male-young': .27, 'macrodetails/asian-male-young': .25,
    'macrodetails/universal-male-young-averagemuscle-averageweight': .8, 'macrodetails/universal-male-young-minmuscle-averageweight': .2,
    'macrodetails/height/male-young-averagemuscle-averageweight-maxheight': .12, 'macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions': .45,
    # the face: ours, made up feature by feature
    'head/head-oval': .45, 'head/head-scale-vert-incr': .28, 'head/head-fat-decr': .30, 'forehead/forehead-scale-vert-incr': .12, 'cheek/*-cheek-bones-incr': .42, 'cheek/*-cheek-volume-decr': .15,
    'nose/nose-scale-vert-incr': .22, 'nose/nose-width2-decr': .28, 'nose/nose-hump-decr': .25, 'nose/nose-point-up': .22, 'nose/nose-flaring-decr': .15,
    'chin/chin-width-decr': .22, 'chin/chin-prominent-incr': .22, 'chin/chin-cleft-incr': .18, 'mouth/mouth-scale-horiz-incr': .22, 'mouth/mouth-angles-up': .28, 'mouth/mouth-lowerlip-volume-incr': .18,
    'eyes/*-eye-scale-incr': .28, 'eyes/*-eye-corner2-up': .22, 'eyes/*-eye-height2-incr': .10, 'eyebrows/eyebrows-trans-forward': .18, 'ears/*-ear-wing-decr': .45, 'neck/neck-scale-horiz-incr': .12,
}
def load(recipe=MAN):
    V, T, F = obj(D + '/3dobjs/base.obj'); V = shape(V, recipe)
    J = {n[6:]: V[sorted({c[0] for f in F[n] for c in f})].mean(0) for n in F if n.startswith('joint-')}; y0 = V[np.unique([c[0] for f in F['body'] for c in f])][:, 1].min()
    k = lambda p: (p - [0, y0, 0]) * .1
    sk = json.load(open(D + '/rigs/default.mhskel')); jt = {n: k(V[i].mean(0)) for n, i in sk['joints'].items()}
    bones = {n: (jt[b['head']], jt[b['tail']], b['parent']) for n, b in sk['bones'].items()}
    W = json.load(open(D + '/rigs/default_weights.mhw'))['weights']
    return dict(V=k(V), T=T, F=F, J={n: k(p) for n, p in J.items()}, bones=bones, W=W)
if __name__ == '__main__':
    H = load(); V = H['V']; print('height', V[np.unique([c[0] for f in H['F']['body'] for c in f])][:, 1].max(), {g: len(f) for g, f in H['F'].items() if not g.startswith('joint')})
    for b in ['root', 'spine05', 'spine03', 'spine01', 'neck01', 'head', 'clavicle.L', 'shoulder01.L', 'upperarm01.L', 'lowerarm01.L', 'wrist.L', 'finger3-1.L', 'upperleg01.L', 'lowerleg01.L', 'foot.L', 'toe1-1.L']: print(b, H['bones'][b][0].round(3), H['bones'][b][1].round(3), H['bones'][b][2])
    import collections; vv = np.unique([c[0] for f in H['F']['helper-tights'] for c in f]); print('tights', len(vv), V[vv].min(0), V[vv].max(0)); have = set(i for w in H['W'].values() for i, _ in w); print('weights cover', len(have), len(V), 'tights', len(set(vv) & have))
