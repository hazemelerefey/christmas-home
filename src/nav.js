// Where feet can go. A tap on the ground becomes a path: straight when nothing is in the way, otherwise round it by the shortest way.
export class Grid {
  constructor(x0, z0, x1, z1, cell) { this.x0 = x0; this.z0 = z0; this.c = cell; this.w = Math.ceil((x1 - x0) / cell); this.h = Math.ceil((z1 - z0) / cell); const n = this.w * this.h; this.ok = new Uint8Array(n); this.part = new Int32Array(n); this.g = new Float32Array(n); this.from = new Int32Array(n); this.seen = new Uint8Array(n); }
  fill(free) { let i = 0; for (let b = 0; b < this.h; b++) for (let a = 0; a < this.w; a++) this.ok[i++] = free(this.x0 + (a + .5) * this.c, this.z0 + (b + .5) * this.c) ? 1 : 0; this.free = free; this.label(); return this; }
  label() { // islands of floor that are joined up
    const { ok, part, w, h } = this, st = []; part.fill(0); let k = 0; for (let s = 0; s < ok.length; s++) { if (!ok[s] || part[s]) continue; part[s] = ++k; st.push(s); while (st.length) { const i = st.pop(), a = i % w; if (a > 0 && ok[i - 1] && !part[i - 1]) part[i - 1] = k, st.push(i - 1); if (a < w - 1 && ok[i + 1] && !part[i + 1]) part[i + 1] = k, st.push(i + 1); if (i >= w && ok[i - w] && !part[i - w]) part[i - w] = k, st.push(i - w); if (i < w * (h - 1) && ok[i + w] && !part[i + w]) part[i + w] = k, st.push(i + w); } }
  }
  at(i) { return [this.x0 + (i % this.w + .5) * this.c, this.z0 + ((i / this.w | 0) + .5) * this.c]; }
  near(x, z, part) { // the closest cell to stand in, on a given island if one is named
    const a0 = (x - this.x0) / this.c - .5, b0 = (z - this.z0) / this.c - .5; let best = -1, bd = 1e9, i = 0; for (let b = 0; b < this.h; b++) for (let a = 0; a < this.w; a++, i++) if (this.ok[i] && (!part || this.part[i] === part)) { const d = (a - a0) ** 2 + (b - b0) ** 2; if (d < bd) { bd = d; best = i; } } return best;
  }
  clear(ax, az, bx, bz) { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / (this.c * .25)); for (let i = 0; i <= n; i++) { const t = n ? i / n : 0; if (!this.free(ax + (bx - ax) * t, az + (bz - az) * t)) return false; } return true; }
  path(ax, az, bx, bz) { // [[x, z], ...] without the start, or null when there is nowhere to go
    const s = this.near(ax, az); if (s < 0) return null; const here = this.free(ax, az); let end = null; const t0 = this.near(bx, bz, this.part[s]); if (t0 < 0) return null; if (this.free(bx, bz) && this.part[this.near(bx, bz)] === this.part[s]) end = [bx, bz]; else end = this.at(t0);
    if (here && this.clear(ax, az, ...end)) return [end]; const cells = this.search(s, t0); if (!cells) return null; const P = [here ? [ax, az] : this.at(s), ...cells.map(i => this.at(i)), end], out = []; if (!here) out.push(this.at(s)); // pull the string tight
    let i = 0; while (i < P.length - 1) { let lo = i + 1, j = P.length - 1; while (j > lo && !this.clear(...P[i], ...P[j])) j--; out.push(P[j]); i = j; } return out;
  }
  search(s, t) {
    if (s === t) return [t]; const { w, h, ok, g, from, seen } = this, tx = t % w, tz = t / w | 0; g.fill(1e9); seen.fill(0); const H = [], F = []; const push = (i, f) => { let k = H.length; H.push(i); F.push(f); while (k) { const p = k - 1 >> 1; if (F[p] <= f) break; H[k] = H[p]; F[k] = F[p]; k = p; } H[k] = i; F[k] = f; }; const pop = () => { const r = H[0], i = H.pop(), f = F.pop(), n = H.length; if (n) { let k = 0; for (; ;) { let c = 2 * k + 1; if (c >= n) break; if (c + 1 < n && F[c + 1] < F[c]) c++; if (F[c] >= f) break; H[k] = H[c]; F[k] = F[c]; k = c; } H[k] = i; F[k] = f; } return r; };
    const est = i => { const a = Math.abs(i % w - tx), b = Math.abs((i / w | 0) - tz); return Math.max(a, b) + .414 * Math.min(a, b); }; g[s] = 0; from[s] = -1; push(s, est(s)); while (H.length) {
      const i = pop(); if (i === t) { const o = []; for (let k = t; k !== s; k = from[k]) o.push(k); return o.reverse(); } if (seen[i]) continue; seen[i] = 1; const a = i % w, b = i / w | 0; for (let dz = -1; dz < 2; dz++) for (let dx = -1; dx < 2; dx++) { if (!dx && !dz) continue; const x = a + dx, z = b + dz; if (x < 0 || z < 0 || x >= w || z >= h) continue; const j = z * w + x; if (!ok[j] || seen[j] || dx && dz && !(ok[i + dx] && ok[i + dz * w])) continue; const q = g[i] + (dx && dz ? 1.414 : 1); if (q < g[j] - 1e-6) { g[j] = q; from[j] = i; push(j, q + est(j)); } }
    } return null;
  }
}
export const R = .24, ROOM = { x0: -2.9, x1: 3.1, z0: -2.8, z1: 3.6 };
export const BLOCK = [[-1.0, -1.52, .96], [2.14, 1.24, .46], [2.80, .92, .24], [2.80, 1.80, .15], [2.52, -2.33, .32]], BOX = [[-.13, -2.9, 2.23, -1.42], [-2.66, 3.24, -1.26, 3.7]];
// solid things a tap can land on before it reaches the floor: x0, x1, z0, z1, height
const SOLID = [[-2.66, -1.26, 3.24, 3.6, 2.1], [1.76, 2.52, .86, 1.62, 1.05], [-.13, 2.23, -2.8, -2.1, 2.7], [2.60, 3.0, .74, 1.10, .60]];
export const freeIn = (things, spare = .02) => (x, z) => { const m = R + spare; if (x < ROOM.x0 + m || x > ROOM.x1 - m || z < ROOM.z0 + m || z > ROOM.z1 - m) return false; for (const [a, b, r] of BLOCK) if ((x - a) ** 2 + (z - b) ** 2 < (r + m) ** 2) return false; for (const [a, b, c, d] of BOX) if (x > a - m && x < c + m && z > b - m && z < d + m) return false; for (const [a, b, r] of things) if ((x - a) ** 2 + (z - b) ** 2 < (r + .15 + spare) ** 2) return false; return true; };
export class Nav {
  constructor() { this.room = new Grid(ROOM.x0, ROOM.z0, ROOM.x1, ROOM.z1, .1); this.things = () => []; this.land = null; } // things: gifts and people on the floor now; land: set by the outdoors { grid, porch(x,z), ray(o,d) }
  inside(ax, az, bx, bz) { return this.room.fill(freeIn(this.things())).path(ax, az, bx, bz); }
  outside(ax, az, bx, bz) { // the porch and its steps are a corridor of their own
    const L = this.land; if (!L) return null; const A = L.porch(ax, az), B = L.porch(bx, bz), low = [.1, 6.95], top = [.1, 5.1], c = ([x, z]) => [Math.max(-1.62, Math.min(1.82, x)), Math.max(4.12, Math.min(5.3, z))]; if (A && B) return [c([bx, bz])]; const out = []; let p = [ax, az]; if (A) { if (az < 5.3 && Math.abs(ax - .1) > .45) out.push(top); out.push(low); p = low; } if (B) { const q = L.grid.path(...p, ...low); return q ? [...out, ...q, top, c([bx, bz])] : null; } const q = L.grid.path(...p, bx, bz); return q ? [...out, ...q] : out.length ? out : null;
  }
  // the spot on the ground under a finger, or null for sky, ceiling and high walls
  hit(ray, out) {
    const o = ray.origin, d = ray.direction; if (out) return this.land?.ray(o, d) || null; let k = d.y < -.01 ? (.02 - o.y) / d.y : 1e9; const wall = (v, a, p) => { if (Math.abs(v) < 1e-5) return; const q = (p - a) / v; if (q > 0 && q < k) k = q; }; wall(d.x, o.x, d.x > 0 ? ROOM.x1 : ROOM.x0); wall(d.z, o.z, d.z > 0 ? ROOM.z1 : ROOM.z0); if (k > 1e8) return null;
    for (const [x0, x1, z0, z1, h] of SOLID) { let a = 0, b = k; const slab = (v, s, lo, hi) => { if (Math.abs(v) < 1e-6) { if (s < lo || s > hi) b = -1; return; } let p = (lo - s) / v, q = (hi - s) / v; if (p > q) [p, q] = [q, p]; a = Math.max(a, p); b = Math.min(b, q); }; slab(d.x, o.x, x0, x1); slab(d.y, o.y, 0, h); slab(d.z, o.z, z0, z1); if (b > a && a > 0) k = Math.min(k, a); } const y = o.y + d.y * k; return y > .75 ? null : { x: o.x + d.x * k, y: Math.max(y, 0), z: o.z + d.z * k };
  }
}
// is this spot under the sky?
export const isOut = (x, z) => z > 3.7 || x < -3 || x > 3.2 || z < -2.9;
