// First person movement: tap the ground to walk there, swipe to look. Also sitting, the window seat,
// scripted walks through the door, and smooth focus moves to gifts, the tree and the board.
import * as THREE from 'three'; import { clamp, damp, lerp } from './scene/core.js'; import { SEATS, WINDOW } from './scene/seats.js'; import { Nav, BLOCK, BOX, R, isOut } from './nav.js';
export const EYE = 1.56; const V3 = THREE.Vector3, TAU = Math.PI * 2, wrap = d => { d %= TAU; return d > Math.PI ? d - TAU : d < -Math.PI ? d + TAU : d; }, ss = t => t * t * t * (t * (t * 6 - 15) + 10);
export class Player {
  constructor(world, hooks) {
    this.w = world; this.h = hooks; this.nav = new Nav(); this.pos = new V3(.05, EYE, 2.95); this.yaw = .035; this.pitch = -.08; this.ty = this.yaw; this.tp = this.pitch; this.vel = new V3(); this.key = { x: 0, y: 0, t: 0 }; this.bob = 0; this.mode = 'walk'; this.shift = [0, 0]; this.shiftTo = [0, 0]; this.go = null; this.outside = false; this.doorOpen = false; this.fovK = 1; this.fovTo = 1; this.lk = new V3(); this.dir = new V3(); this.ray = new THREE.Raycaster(); this.roll = 0; this.moving = 0; this.sens = 1;
  }
  setLook(y, p) { this.yaw = this.ty = y; this.pitch = this.tp = p; }
  // ---- touch, mouse and keys
  bind(el) {
    const F = new Map(); this.fingers = F; let pinch = 0; const looks = () => [...F.values()].filter(f => f.r === 'look');
    el.addEventListener('pointerdown', e => {
      F.set(e.pointerId, { r: 'look', x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, m: 0, n: F.size, t: performance.now() }); const L = looks(); if (L.length === 2) pinch = Math.hypot(L[0].x - L[1].x, L[0].y - L[1].y); try { el.setPointerCapture?.(e.pointerId); } catch { }
    });
    el.addEventListener('pointermove', e => {
      const f = F.get(e.pointerId); if (!f) return; const dx = e.clientX - f.x, dy = e.clientY - f.y; f.m += Math.abs(dx) + Math.abs(dy); f.x = e.clientX; f.y = e.clientY;
      const L = looks(); if (L.length === 2 && this.mode === 'orbit') { const d = Math.hypot(L[0].x - L[1].x, L[0].y - L[1].y); this.orb.dist = clamp(this.orb.dist * pinch / d, this.orb.min, this.orb.max); pinch = d; return; }
      if (L[0] !== f) return; this.look(dx, dy);
    });
    const up = e => { const f = F.get(e.pointerId); if (!f) return; F.delete(e.pointerId); const still = Math.hypot(e.clientX - f.x0, e.clientY - f.y0); if (f.m < (e.pointerType === 'touch' ? 20 : 10) && still < 12 && !f.n && !F.size && performance.now() - f.t < 450 && e.type === 'pointerup') this.h.tap(this.cast(e.clientX, e.clientY), e); };
    el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); el.addEventListener('contextmenu', e => e.preventDefault()); el.addEventListener('wheel', e => { if (this.mode === 'orbit') this.orb.dist = clamp(this.orb.dist * (1 + e.deltaY * .0011), this.orb.min, this.orb.max); }, { passive: true });
    const K = {}, key = () => { this.key.y = (K.KeyW || K.ArrowUp ? 1 : 0) - (K.KeyS || K.ArrowDown ? 1 : 0); this.key.x = (K.KeyD ? 1 : 0) - (K.KeyA ? 1 : 0); this.key.t = (K.ArrowRight || K.KeyE ? 1 : 0) - (K.ArrowLeft || K.KeyQ ? 1 : 0); };
    addEventListener('keydown', e => { if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || e.metaKey || e.ctrlKey) return; if (e.code === 'Escape') return this.h.esc?.(); if (/^(Key[WASDQE]|Arrow)/.test(e.code) && this.mode !== 'focus' && this.mode !== 'orbit') { K[e.code] = 1; key(); this.go = null; e.preventDefault(); } });
    addEventListener('keyup', e => { if (K[e.code]) { K[e.code] = 0; key(); } }); const off = () => { for (const k in K) K[k] = 0; key(); F.clear(); }; addEventListener('blur', off); this.letGo = off;
  }
  // swipe right looks right, swipe up looks up
  look(dx, dy) {
    if (this.mode === 'orbit') { this.orb.vy = -dx * .0085; this.orb.yaw += this.orb.vy; this.orb.pitch = clamp(this.orb.pitch + dy * .005, -.05, 1.1); this.h.drag?.(); return; } if (this.mode !== 'walk' && this.mode !== 'seat') return;
    const k = this.sens * 2.9 / Math.min(560, Math.max(340, Math.min(innerWidth, innerHeight))); this.ty -= dx * k; this.tp = clamp(this.tp - dy * k * .82, -1.15, 1.05); if (this.mode === 'seat') { const s = this.seat, d = clamp(wrap(this.ty - s.yaw), -s.lim, s.lim); this.ty = s.yaw + d; } this.lastLook = this.time;
  }
  cast(x, y) { const r = this.w.canvas.getBoundingClientRect(); this.ray.setFromCamera(new THREE.Vector2((x - r.left) / r.width * 2 - 1, -(y - r.top) / r.height * 2 + 1), this.w.cam); return this.ray.ray; }
  // walks to a spot on the ground, round whatever stands in the way; tells where it will really stop
  walkTo(x, z) { if (this.mode !== 'walk') return null; const p = this.pos, W = this.outside ? this.nav.outside(p.x, p.z, x, z) : this.nav.inside(p.x, p.z, x, z); if (!W?.length) return null; let d = 0, a = [p.x, p.z]; for (const q of W) { d += Math.hypot(q[0] - a[0], q[1] - a[1]); a = q; } if (d < .06) return null; this.go = { p: W, d, v: Math.min(this.moving, 3.4), top: this.outside ? clamp(1.5 + d * .12, 1.7, 3.6) : clamp(1.1 + d * .12, 1.2, 1.7) }; return a; }
  plan(x, z) { const p = this.pos, W = this.outside ? this.nav.outside(p.x, p.z, x, z) : this.nav.inside(p.x, p.z, x, z); return [...(W || []).slice(0, W?.length > 1 ? -1 : 0), [x, z]]; } // the same way round for scripted walks
  halt() { this.go = null; this.vel.set(0, 0, 0); this.moving = 0; }
  remember() { if (this.mode === 'walk') this.back = { p: this.pos.clone(), y: this.yaw, a: this.pitch }; else if (this.mode === 'seat') this.back = { seat: this.seat, y: this.ty, a: this.tp }; }
  focus(pos, look, { shift = [0, 0], k = 3.2, fov = 1 } = {}) { this.unspin(); this.remember(); this.mode = 'focus'; this.ret = 0; this.fp = pos.clone(); this.fl = look.clone(); this.fk = k; this.shiftTo = shift; this.fovTo = fov; this.halt(); }
  orbit(center, o = {}) { this.unspin(); this.remember(); this.mode = 'orbit'; this.ret = 0; this.orb = { c: center.clone(), yaw: 0, pitch: .30, dist: 1.15, min: .6, max: 2, vy: 0, base: 0, ...o }; if (o.obj) { this.orb.y0 = this.orb.yaw; this.orb.r0 = o.obj.rotation.y; } this.shiftTo = o.shift || [0, 0]; this.fovTo = o.fov || 1; this.halt(); }
  unspin() { if (this.mode === 'orbit' && this.orb.obj) this.spun = { obj: this.orb.obj, r0: this.orb.r0 }; }
  release(stay) {
    if (this.mode === 'walk' || this.mode === 'seat' || this.mode === 'line') return; this.unspin(); this.shiftTo = [0, 0]; this.fovTo = 1; if (stay || !this.back) { this.mode = 'walk'; this.back = null; return; } const b = this.back; this.mode = 'focus'; this.ret = 1; const y = b.y, a = b.a, d = new V3(-Math.sin(y) * Math.cos(a), Math.sin(a), -Math.cos(y) * Math.cos(a)); this.fp = b.seat ? new V3(...b.seat.eye3) : b.p; this.fl = this.fp.clone().add(d.multiplyScalar(3)); this.fk = 3.8;
  }
  // scripted walk: resolves when the last point is reached and the look has settled
  route(pts, yaw, sp = 1.35) { this.mode = 'route'; this.ret = 0; let L = 0, q = [this.pos.x, this.pos.z]; for (const p of pts) { L += Math.hypot(p[0] - q[0], p[1] - q[1]); q = p; } this.rt = { pts: pts.slice(), yaw, sp, v: 0, t: 0, max: 6 + L / sp * 1.8 }; this.halt(); return new Promise(r => this.rt.done = r); }
  turn(yaw, pitch) { this.mode = 'route'; this.rt = { pts: [], yaw, pitch, sp: 1, v: 0, t: 0 }; this.halt(); return new Promise(r => this.rt.done = r); }
  // a camera line through keyed poses [t, x, y, z, yaw, pitch, roll]; used for sitting down and getting up
  line(keys, end) { this.mode = 'line'; this.ln = { k: keys, t: 0 }; this.halt(); return new Promise(r => this.ln.done = () => { end?.(); r(); }); }
  settle(s, y, p) { this.seat = s; this.mode = 'seat'; this.pos.set(...s.eye3); this.setLook(y ?? s.yaw, p ?? s.pitch); this.sat = this.time; this.lastLook = this.time; }
  // ---- sitting: bend, reach, lower, sink, breathe out
  async sit(id, quick) {
    const s = SEATS[id], fx = -Math.sin(s.yaw), fz = -Math.cos(s.yaw), ch = s.kind === 'chair', gy = s.gy || 0, seat = { id, yaw: s.yaw, pitch: s.out ? .10 : ch ? -.10 : -.02, lim: ch ? 2.0 : 2.5, eye3: [s.x - fx * (ch ? .02 : .04), s.eye + gy, s.z - fz * (ch ? .02 : .04)] }; if (quick) return this.settle(seat);
    const st = ch ? [s.x + fx * .66, s.z + fz * .66] : [s.x + fx * .05, s.z + fz * .05], way = []; const b = this.pos; if (ch && (b.x - s.x) * fx + (b.z - s.z) * fz < .3) { const side = b.x < s.x ? -1 : 1; way.push([s.x + side * .78 * Math.abs(fz), s.z + .1], [s.x + side * .62 + fx * .5, s.z + fz * .72]); } await this.route(ch ? [...(way.length ? this.plan(...way[0]) : []), ...way.slice(1), st] : this.plan(...st), s.yaw, 1.25); this.h.sit?.(id, ch ? .75 : .85);
    const K = (t, f, y, p, r = 0) => [t, s.x + fx * f, y + gy, s.z + fz * f, s.yaw, p, r]; const y0 = this.pos.y;
    await this.line(ch ? [[0, this.pos.x, y0, this.pos.z, this.yaw, this.pitch, 0], K(.55, .62, 1.33, -.30), K(1.05, .34, 1.12, -.20, .012), K(1.42, .06, 1.10, .05, -.010), K(1.85, .0, 1.175, -.02, .004), K(2.35, -.02, s.eye, seat.pitch)] : [[0, this.pos.x, y0, this.pos.z, this.yaw, this.pitch, 0], K(.50, .13, 1.30, -.46), K(1.00, .10, 1.00, -.40, .030), K(1.45, .0, .92, -.10, -.022), K(1.85, -.03, .955, .02, .006), K(2.35, -.04, s.eye, seat.pitch)], () => this.settle(seat));
  }
  async stand() {
    if (this.mode !== 'seat') return; const s = this.seat; if (s.window) { this.fovTo = 1; await this.line([[0, ...this.pos.toArray(), this.yaw, this.pitch, 0], [1.1, WINDOW.from[0], EYE, WINDOW.from[1], this.yaw, this.pitch * .5, 0]], () => { this.mode = 'walk'; this.seat = null; }); return; }
    const q = SEATS[s.id], ch = q.kind === 'chair', y = q.yaw, fx = -Math.sin(y), fz = -Math.cos(y), f = ch ? .72 : .10; this.h.rise?.(s.id); const K = (t, d, h, p, r = 0) => [t, q.x + fx * d, h + (q.gy || 0), q.z + fz * d, y, p, r];
    await this.line(ch ? [[0, ...this.pos.toArray(), this.yaw, this.pitch, 0], K(.50, .22, 1.06, -.26), K(.95, .50, 1.22, -.20, .008), K(1.45, f, EYE, -.06)] : [[0, ...this.pos.toArray(), this.yaw, this.pitch, 0], K(.45, .12, .92, -.34, .016), K(1.00, .16, 1.10, -.36, -.012), K(1.55, f, EYE, -.08)], () => { this.mode = 'walk'; this.seat = null; });
  }
  async gaze() { const w = WINDOW; await this.route(this.plan(...w.from), w.yaw, 1.25); this.fovTo = 1.06; const seat = { window: 1, yaw: w.yaw, pitch: .03, lim: .95, eye3: w.eye }; await this.line([[0, ...this.pos.toArray(), this.yaw, this.pitch, 0], [1.9, ...w.eye, w.yaw, .03, 0]], () => this.settle(seat)); }
  collide() {
    const p = this.pos; if (!this.outside || p.z < 3.62 && this.doorOpen) { p.x = clamp(p.x, -2.9 + R, 3.1 - R); const gap = p.x > -.40 + .1 && p.x < .60 - .1; if (p.z > 3.6 - R && !(this.doorOpen && gap)) p.z = 3.6 - R; else if (p.z > 3.3 && this.doorOpen) p.x = clamp(p.x, -.27, .47); p.z = Math.max(p.z, -2.8 + R); for (const [x, z, r] of BLOCK) { const dx = p.x - x, dz = p.z - z, d = Math.hypot(dx, dz), m = r + R; if (d < m && d > 1e-4) { p.x = x + dx / d * m; p.z = z + dz / d * m; } } for (const [a, b, c, d] of BOX) if (p.x > a - R && p.x < c + R && p.z > b - R && p.z < d + R) { const q = [p.x - (a - R), c + R - p.x, p.z - (b - R), d + R - p.z], i = q.indexOf(Math.min(...q)); if (i === 0) p.x = a - R; else if (i === 1) p.x = c + R; else if (i === 2) p.z = b - R; else p.z = d + R; } }
    else { if (this.doorOpen && p.z < 4.05 && p.z > 3) p.x = clamp(p.x, -.27, .47); else this.w.outLimit ? this.w.outLimit(p) : (p.z < 5.6 ? p.x = clamp(p.x, -1.7, 1.9) : p.z < 6.5 ? p.x = clamp(p.x, -.6, .8) : (p.x = clamp(p.x, -3.4, 3.6), p.z = Math.min(p.z, 9.1))); }
  }
  ground() { const z = this.pos.z; return this.w.ground ? this.w.ground(this.pos.x, z) : z < 5.55 ? 0 : z < 6.35 ? -(z - 5.55) / .8 * .5 : -.5; }
  stepSound(v) { const pb = this.bob0 ?? 0; if (Math.floor(pb) !== Math.floor(this.bob) && v > .22) this.h.step?.(this.pos, v); this.bob0 = this.bob; }
  update(dt, t) {
    this.time = t; const c = this.w.cam; if (this.spun) { const q = this.spun, d = wrap(q.r0 - q.obj.rotation.y); q.obj.rotation.y += d * (1 - Math.exp(-6 * dt)); if (Math.abs(d) < .002) { q.obj.rotation.y = q.r0; this.spun = null; } } if (this.mode === 'route') {
      const r = this.rt, q = r.pts[0]; r.t += dt; let want = r.yaw; if (q && r.pts.length + (Math.hypot(q[0] - this.pos.x, q[1] - this.pos.z) > .7 ? 1 : 0) > 1) want = Math.atan2(-(q[0] - this.pos.x), -(q[1] - this.pos.z)); const dy = wrap(want - this.yaw), end = Math.abs(wrap(r.yaw - this.yaw)); r.w = damp(r.w || 0, clamp(dy * 3.4, -3.2, 3.2), 9, dt); this.yaw += r.w * dt; this.pitch = damp(this.pitch, r.pitch ?? -.06, 2.2, dt); r.v = damp(r.v, q ? r.sp * (Math.abs(dy) > 1.2 && r.pts.length > 1 ? .35 : 1) : 0, 5, dt);
      if (q) { const dx = q[0] - this.pos.x, dz = q[1] - this.pos.z, d = Math.hypot(dx, dz), last = r.pts.length === 1, m = Math.min(d, r.v * dt * (last ? clamp(d * 2.6 + .12, 0, 1) : 1)); if (d > 1e-4) { this.pos.x += dx / d * m; this.pos.z += dz / d * m; } if (d - m < (last ? .015 : .14)) r.pts.shift(); this.bob += m * 1.55; this.moving = r.v; this.stepSound(r.v); } else this.moving = 0;
      this.pos.y = damp(this.pos.y, EYE + this.ground(), 7, dt); c.position.set(this.pos.x, this.pos.y + Math.abs(Math.sin(this.bob * Math.PI)) * .014 * Math.min(1, r.v), this.pos.z); c.rotation.set(this.pitch, this.yaw, 0, 'YXZ'); this.ty = this.yaw; this.tp = this.pitch; if ((!r.pts.length && end < .05) || r.t > (r.max || 9)) { this.mode = 'walk'; this.vel.set(0, 0, 0); this.moving = 0; r.done(); }
    } else if (this.mode === 'line') {
      const L = this.ln, K = L.k; L.t += dt; let i = 0; while (i < K.length - 2 && L.t > K[i + 1][0]) i++; const a = K[i], b = K[i + 1], T = b[0] - a[0], u = clamp((L.t - a[0]) / T, 0, 1), tan = (j, n) => { const p = K[Math.max(0, j - 1)], q = K[Math.min(K.length - 1, j + 1)]; return j === 0 || j === K.length - 1 ? 0 : (q[n] - p[n]) / (q[0] - p[0]) * T; }, H = n => { const u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * a[n] + (u3 - 2 * u2 + u) * tan(i, n) + (-2 * u3 + 3 * u2) * b[n] + (u3 - u2) * tan(i + 1, n); };
      if (!L.fix) { L.fix = 1; for (let j = 1; j < K.length; j++) K[j][4] = K[j - 1][4] + wrap(K[j][4] - K[j - 1][4]); } this.pos.set(H(1), H(2), H(3)); this.yaw = H(4); this.pitch = H(5); c.position.copy(this.pos); c.rotation.set(this.pitch, this.yaw, H(6), 'YXZ'); this.ty = this.yaw; this.tp = this.pitch; if (L.t >= K[K.length - 1][0]) L.done();
    } else if (this.mode === 'seat') {
      const e = 1 - Math.exp(-14 * dt), s = this.seat; this.yaw += wrap(this.ty - this.yaw) * e; this.pitch += (this.tp - this.pitch) * e; const k = Math.min(1, (t - this.sat) * .5), d = wrap(this.yaw - s.yaw), br = Math.sin(t * .85), lean = s.window ? .16 : .05; this.pos.set(s.eye3[0] - Math.cos(s.yaw) * Math.sin(d) * lean, s.eye3[1] + br * .0045 * k, s.eye3[2] + Math.sin(s.yaw) * Math.sin(d) * lean); c.position.copy(this.pos); c.rotation.set(this.pitch + br * .0016 * k, this.yaw + Math.sin(t * .31) * .0022 * k, 0, 'YXZ');
    } else if (this.mode === 'walk') {
      const K = this.key; let ix = K.x, iy = K.y; const m = Math.hypot(ix, iy); if (m > 1) { ix /= m; iy /= m; } if (m > .02) this.go = null; const G = this.go;
      this.ty -= K.t * 1.9 * dt; const e = 1 - Math.exp(-20 * dt); this.yaw += wrap(this.ty - this.yaw) * e; this.pitch += (this.tp - this.pitch) * e;
      const sp = this.outside ? 2.4 : 1.75, sy = Math.sin(this.yaw), cy = Math.cos(this.yaw); let v;
      if (G) { // along the path at a steady pace, easing in and out
        G.v = damp(G.v, Math.min(G.top, Math.sqrt(2 * 2.4 * G.d) + .06), G.v < G.top ? 5 : 9, dt); let s = Math.min(G.d, G.v * dt); G.d -= s; const ox = this.pos.x, oz = this.pos.z; while (s > 0 && G.p.length) { const [x, z] = G.p[0], dx = x - this.pos.x, dz = z - this.pos.z, d = Math.hypot(dx, dz); if (d <= s + 1e-5) { this.pos.x = x; this.pos.z = z; G.p.shift(); s -= d; } else { this.pos.x += dx / d * s; this.pos.z += dz / d * s; s = 0; } } v = Math.hypot(this.pos.x - ox, this.pos.z - oz) / Math.max(dt, .001); this.vel.set((this.pos.x - ox) / Math.max(dt, .001), 0, (this.pos.z - oz) / Math.max(dt, .001)); if (!G.p.length || G.d < .004) { this.go = null; this.vel.set(0, 0, 0); } }
      else { const g = m > .02 ? 9 : 12; this.vel.x = damp(this.vel.x, (-sy * iy + cy * ix) * sp, g, dt); this.vel.z = damp(this.vel.z, (-cy * iy - sy * ix) * sp, g, dt); const ox = this.pos.x, oz = this.pos.z; this.pos.x += this.vel.x * dt; this.pos.z += this.vel.z * dt; this.collide(); v = Math.hypot(this.pos.x - ox, this.pos.z - oz) / Math.max(dt, .001); } this.moving = v;
      this.bob += v * dt * 1.55; this.stepSound(v); const a = Math.min(1, v / 1.3), by = Math.abs(Math.sin(this.bob * Math.PI)) * .014 * a, bx = Math.sin(this.bob * Math.PI) * .007 * a, br = Math.sin(t * .9) * .0025; this.pos.y = damp(this.pos.y, EYE + this.ground(), 9, dt);
      c.position.set(this.pos.x + bx * cy, this.pos.y + by + br, this.pos.z - bx * sy); c.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
    } else {
      let P, L, k; if (this.mode === 'orbit') { const o = this.orb; o.yaw += (o.auto || 0) * dt; o.vy *= Math.exp(-dt * 5); if (o.obj) o.obj.rotation.y = o.r0 - (o.yaw - o.y0); const y = (o.obj ? o.y0 : o.yaw) + o.base, r = o.dist; P = this.dir.set(o.c.x + Math.sin(y) * Math.cos(o.pitch) * r, o.c.y + Math.sin(o.pitch) * r, o.c.z + Math.cos(y) * Math.cos(o.pitch) * r); if (o.room) { const m = o.room; if (m.x0 != null) { P.x = Math.max(m.x0, Math.min(m.x1, P.x)); P.z = Math.max(m.z0, Math.min(m.z1, P.z)); } P.y = Math.max(m.y0, Math.min(m.y1 ?? 9, P.y)); } L = o.c; k = 5; } else { P = this.fp; L = this.fl; k = this.fk; }
      const e = 1 - Math.exp(-k * dt); if (!this.lkOn) { this.lk.copy(c.position).add(new V3(0, 0, -1).applyQuaternion(c.quaternion).multiplyScalar(Math.max(.8, c.position.distanceTo(L)))); this.lkOn = 1; } c.position.lerp(P, e); this.lk.lerp(L, e); c.up.set(0, 1, 0); c.lookAt(this.lk); this.pos.copy(c.position);
      if (this.ret && c.position.distanceTo(P) < .02) { this.ret = 0; const b = this.back; this.back = null; if (b.seat) this.settle(b.seat, b.y, b.a); else { this.mode = 'walk'; this.pos.copy(b.p); this.setLook(b.y, b.a); this.vel.set(0, 0, 0); } this.h.arrived?.(); }
    }
    if (this.mode !== 'focus' && this.mode !== 'orbit') this.lkOn = 0; for (const i of [0, 1]) this.shift[i] = damp(this.shift[i], this.shiftTo[i], 4.5, dt); this.fovK = damp(this.fovK, this.fovTo, 3, dt); const F = this.w.fov(c.aspect) * this.fovK; if (Math.abs(c.fov - F) > .01) c.fov = F; c.updateProjectionMatrix(); c.projectionMatrix.elements[8] = -this.shift[0]; c.projectionMatrix.elements[9] = -this.shift[1]; c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
  }
}
