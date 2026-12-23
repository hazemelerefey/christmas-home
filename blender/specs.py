# Glasses: a curved sporty pair and clear round and square ones. Extra bytes: first = 1 on the lenses.
import numpy as np, math
def sweep(C, prof, N, B, close=True): # rings of a profile (n,2) placed along C with side vectors N and B
    n = len(prof[0]); P = np.vstack([c + p[:, :1] * u + p[:, 1:] * v for c, p, u, v in zip(C, prof, N, B)]); F = []
    for j in range(len(C) - 1): F += [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for i in range(n if close else n - 1)]
    return P, np.array(F)
def rbox(w, h, r, k=3): # rounded rectangle, counter clockwise
    o = []; r = min(r, w / 2 * .98, h / 2 * .98)
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(k + 1): a = math.radians(a0 + 90 * i / k); o.append([sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)])
    return np.array(o)
def temple(s, x0, y0, z0, h0, th=.0032): # the arm over the ear
    pts = np.array([[x0, y0, z0], [x0 + .0025, y0 + .0005, z0 - .022], [.0775, y0 - .0005, .062], [.0790, y0 - .0010, .024], [.0785, y0 - .0035, .008], [.0770, y0 - .014, -.006], [.0755, y0 - .028, -.013]]); t = np.linspace(0, 1, 15); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; d /= d[-1]; C = np.stack([np.interp(t, d, pts[:, k]) for k in range(3)], 1)
    for _ in range(2): C[1:-1] = C[1:-1] * .5 + (C[2:] + C[:-2]) * .25
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.tile([1., 0, 0], (len(C), 1)); U = np.cross(T, X); U /= np.linalg.norm(U, axis=1, keepdims=True); U *= np.sign(U[:, 1:2] + 1e-9); h = np.interp(t, [0, .12, .55, 1], [h0, h0 * .8, .0055, .0050]); P, F = sweep(C, [rbox(th, a, .0014, 2) for a in h], X, U); P = P * [s, 1, 1]; return P, (F if s < 0 else F[:, ::-1])
def wrap():
    P, F, E = [], [], []; o = 0; n = 41; S = np.linspace(-1, 1, n); a = S * 1.02; R = np.array([.0735, .064]); C = np.c_[R[0] * np.sin(a) / math.sin(1.02), 1.7135 + .0015 * np.abs(S), .101 + R[1] * (np.cos(a) - math.cos(1.02)) / (1 - math.cos(1.02)) * 1.]; nose = np.exp(-(S / .13) ** 2); up = .0175 - .0045 * np.abs(S) ** 2.2; dn = .0195 - .0068 * np.abs(S) ** 2 - .0175 * nose
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross(T, [0, 1., 0]); N *= np.sign(N[:, 2:3]); N /= np.linalg.norm(N, axis=1, keepdims=True); rows = [(-1., 0, 0), (-1.0, .0022, 0), (-.86, .0040, 0), (-.80, .0031, 1), (-.4, .0052, 1), (0, .0060, 1), (.4, .0054, 1), (.80, .0033, 1), (.86, .0042, 0), (1.0, .0024, 0), (1.0, 0, 0), (0, -.0004, 0)]; m = len(rows)
    for j in range(n):
        for v, d, k in rows: y = v * (up[j] if v > 0 else dn[j]); P.append(C[j] + [0, y, -abs(y) * .10] + N[j] * d); E.append(k * (1 if abs(S[j]) > .10 else 0))
    for j in range(n - 1): F += [[j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i] for i in range(m)]
    F = [q[::-1] for q in F]; P = [np.array(P)]; F = [np.array(F)]; E = [np.array(E, float)]
    for s in (1, -1): p, f = temple(s, C[-1][0] - .0005, C[-1][1], C[-1][2] + .001, .015, .0036); o = sum(map(len, P)); P.append(p); F.append(f + o); E.append(np.zeros(len(p)))
    return np.vstack(P), np.vstack(F), np.concatenate(E)
def clear(w=.0225, h=.0215, r=.0215, t=.0018, tilt=.10): # two rims, thin lenses, a bridge and arms
    P, F, E = [], [], []; add = lambda p, f, e: (F.append(np.array(f) + sum(map(len, P))), P.append(np.array(p)), E.append(np.full(len(p), float(e)))); k = 32; cy, cz = 1.7075, .1665
    base = rbox(w * 2, h * 2, r, 7); 
    for s in (1, -1):
        c = np.array([s * .0322, cy, cz]); rx = np.array([1., 0, -s * tilt]); rx /= np.linalg.norm(rx); q = c + base[:, :1] * rx + base[:, 1:] * [0, 1., 0]; T = np.roll(q, -1, 0) - np.roll(q, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); nz = np.cross(rx, [0, 1., 0]); nz *= np.sign(nz[2]); O = np.cross(T, nz); g = np.linspace(0, 2 * math.pi, 6, endpoint=False); p = np.vstack([q + math.cos(x) * t * O + math.sin(x) * t * nz for x in g]); m = len(q); f = [[i * m + j, i * m + (j + 1) % m, ((i + 1) % 6) * m + (j + 1) % m, ((i + 1) % 6) * m + j] for i in range(6) for j in range(m)]; add(p, f, 0)
        lens = np.vstack([c + nz * .0014, *(c + (q - c) * a + nz * (.0014 * (1 - a * a)) for a in (.5, 1.))]); f = [[0, 1 + j, 1 + (j + 1) % m, 1 + (j + 1) % m] for j in range(m)] + [[1 + j, 1 + m + j, 1 + m + (j + 1) % m, 1 + (j + 1) % m] for j in range(m)]; add(lens, f, 1); p, f = temple(s, .0322 + w * .985 + .0025, cy + h * .30, cz - tilt * w - .001, .0045, .0022); add(p, f, 0)
    x = np.linspace(-.0105, .0105, 9); C = np.c_[x, cy + .0045 + .0030 * np.cos(x / .0105 * 1.5), cz + .0012 + .0012 * np.cos(x / .0105 * 1.5)]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.cross([0, 0, 1.], T); B = np.cross(T, U); p, f = sweep(C, [rbox(.0028, .0028, .0013, 2)] * 9, U, B); add(p, f, 0); return np.vstack(P), np.vstack(F), np.concatenate(E)
KINDS = dict(glass_wrap=wrap, glass_round=clear, glass_square=lambda: clear(.0235, .0175, .0070, .0021))
