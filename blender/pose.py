# One small skeleton for everyone, poses made of joint turns, and the skinning used by the tailoring and by the app.
import numpy as np, math
def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); x, y, z = np.array(ax, float) / np.linalg.norm(ax)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
SIDE = ['clav', 'arm', 'fore', 'twist', 'hand', 'thumb', 'thumb2', 'fing', 'fing2', 'thigh', 'shin', 'foot', 'toe']
BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'jaw'] + [s + '.' + d for d in 'LR' for s in SIDE]
PAR = {'hips': None, 'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head'}
for d in 'LR': PAR.update({'clav.' + d: 'chest', 'arm.' + d: 'clav.' + d, 'fore.' + d: 'arm.' + d, 'twist.' + d: 'fore.' + d, 'hand.' + d: 'twist.' + d, 'thumb.' + d: 'hand.' + d, 'thumb2.' + d: 'thumb.' + d, 'fing.' + d: 'hand.' + d, 'fing2.' + d: 'fing.' + d, 'thigh.' + d: 'hips', 'shin.' + d: 'thigh.' + d, 'foot.' + d: 'shin.' + d, 'toe.' + d: 'foot.' + d})
def mapping(n): # which small bone takes over a bone of the big skeleton
    b, _, d = n.partition('.'); s = '.' + d if d else ''
    if b in ('root', 'pelvis'): return 'hips'
    if b in ('spine05', 'spine04'): return 'spine'
    if b in ('spine03', 'spine02', 'spine01', 'breast'): return 'chest'
    if b.startswith('neck'): return 'neck'
    if b in ('clavicle', 'shoulder01'): return 'clav' + s
    if b.startswith('upperarm'): return 'arm' + s
    if b == 'lowerarm01': return 'fore' + s
    if b == 'lowerarm02': return 'twist' + s
    if b == 'wrist' or b.startswith('metacarpal'): return 'hand' + s
    if b.startswith('finger1'): return ('thumb' if b.endswith('-1') else 'thumb2') + s
    if b.startswith('finger'): return ('fing' if b.endswith('-1') else 'fing2') + s
    if b.startswith('upperleg'): return 'thigh' + s
    if b.startswith('lowerleg'): return 'shin' + s
    if b == 'foot': return 'foot' + s
    if b.startswith('toe'): return 'toe' + s
    if b in ('jaw', 'special04', 'oris01', 'oris02', 'oris07', 'oris06', 'tongue00') and b != 'special04': return 'jaw' if b in ('jaw', 'oris02', 'oris01') else 'head'
    return 'head'
class Rig:
    def __init__(s, H):
        n = len(H['V']); W = np.zeros((n, len(BONES))); ix = {b: i for i, b in enumerate(BONES)}
        for b, l in H['W'].items():
            j = ix[mapping(b)]; a = np.array(l); W[a[:, 0].astype(int), j] += a[:, 1]
        W[W.sum(1) == 0, ix['head']] = 1; s.W = W / W.sum(1, keepdims=True); s.ix = ix; B = H['bones']; s.J = {}
        head = lambda b: B[b][0]
        s.J.update(hips=head('spine05'), spine=head('spine04'), chest=head('spine02'), neck=head('neck01'), head=head('head'), jaw=head('jaw'))
        for d in 'LR':
            f = '.' + d; s.J.update({'clav' + f: head('clavicle' + f), 'arm' + f: head('upperarm01' + f), 'fore' + f: head('lowerarm01' + f), 'twist' + f: head('lowerarm02' + f), 'hand' + f: head('wrist' + f), 'thumb' + f: head('finger1-1' + f), 'thumb2' + f: head('finger1-2' + f), 'fing' + f: np.mean([head(f'finger{k}-1' + f) for k in (2, 3, 4, 5)], 0), 'fing2' + f: np.mean([head(f'finger{k}-2' + f) for k in (2, 3, 4, 5)], 0), 'thigh' + f: head('upperleg01' + f), 'shin' + f: head('lowerleg01' + f), 'foot' + f: head('foot' + f), 'toe' + f: head('toe3-1' + f)})
        s.J = {k: np.array(v) for k, v in s.J.items()}
    def mats(s, pose, move=(0, 0, 0)): # pose: bone -> 3x3 turn in the resting frame, about its own joint
        M = {}
        for b in BONES:
            R = pose.get(b, np.eye(3)); j = s.J[b]; L = np.eye(4); L[:3, :3] = R; L[:3, 3] = j - R @ j; p = PAR[b]; M[b] = (M[p] if p else np.block([[np.eye(3), np.array(move, float).reshape(3, 1)], [np.zeros((1, 3)), 1]])) @ L
        return M
    def joints(s, M): return {b: (M[b] @ np.append(s.J[b], 1))[:3] for b in BONES}
    def skin(s, V, W, M):
        A = np.stack([M[b] for b in BONES]); T = np.einsum('vb,bij->vij', W, A); return np.einsum('vij,vj->vi', T[:, :3, :3], V) + T[:, :3, 3]
    def unskin(s, P, W, M):
        A = np.stack([M[b] for b in BONES]); T = np.einsum('vb,bij->vij', W, A); return np.linalg.solve(T[:, :3, :3], (P - T[:, :3, 3])[..., None])[..., 0]
def mul(*r):
    o = np.eye(3)
    for x in r: o = o @ x
    return o
def aimrot(a, b): # the shortest turn from direction a to direction b
    a, b = np.array(a, float) / np.linalg.norm(a), np.array(b, float) / np.linalg.norm(b); v = np.cross(a, b); c = a @ b
    if np.linalg.norm(v) < 1e-8: return np.eye(3)
    return rot(v, math.degrees(math.atan2(np.linalg.norm(v), c)))
