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
if __name__ == '__main__': # look at the poses
    look.clean(); import os
    c = look.stage((360, 560), 8); c.data.lens = 50; o = None
    for i, n in enumerate(['cut', 'stand', 'pockets', 'sit']):
        if o: bpy.data.objects.remove(o)
        M = frame_pose((n, n, 0)); o = look.mesh('b', RIG.skin(V, RIG.W, M), BODY); look.shot(c, f'/tmp/p{i}.png', 25, (0, .95, 0), 3.4); look.shot(c, f'/tmp/p{i + 4}.png', 100, (0, .95, 0), 3.4)
