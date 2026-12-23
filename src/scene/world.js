// Renderer, quality levels, reflection capture and the frame loop.
import * as THREE from 'three';
import { U, setInlineTone, ROOM } from './core.js';
import { Post } from './post.js';
import { loadRoom } from './room.js';
import { Tree } from './tree.js';
import { makeFire, makeFlames, makeDust, makeWindow, makeGlow, PH, PR } from './fx.js';
// what each class of phone starts with; the governor below moves the drawn size from there
export const LEVELS = {
  high: { name: 'high', hdr: true, msaa: 4, scale: .84, rug: 9, ornaments: 130, gifts: 38, tex: 256 },
  medium: { name: 'medium', hdr: true, msaa: 4, scale: .70, rug: 6, ornaments: 100, gifts: 34, tex: 256 },
  low: { name: 'low', hdr: false, msaa: 4, scale: .62, rug: 4, ornaments: 70, gifts: 28, tex: 128 }
};
const PX = { auto: 3.1e6, sharp: 4.6e6, light: 1.5e6 };
async function projectSH(r, rt) { // nine numbers that describe the room light from every direction
  const n = rt.width, S = Array.from({ length: 9 }, () => new THREE.Vector3()); let W = 0; const d = new THREE.Vector3(), H = THREE.DataUtils.fromHalfFloat;
  for (let f = 0; f < 6; f++) { const b = new Uint16Array(n * n * 4); await r.readRenderTargetPixelsAsync(rt, 0, 0, n, n, b, f);
    for (let y = 0; y < n; y += 2) for (let x = 0; x < n; x += 2) { const u = (x + 1) / n * 2 - 1, v = (y + 1) / n * 2 - 1; // GL cube faces: rows run along -t
        [() => d.set(1, -v, -u), () => d.set(-1, -v, u), () => d.set(u, 1, v), () => d.set(u, -1, -v), () => d.set(u, -v, 1), () => d.set(-u, -v, -1)][f](); const w = 4 / Math.pow(1 + u * u + v * v, 1.5); d.normalize(); W += w; const i = (y * n + x) * 4, c = [0, 1, 2].map(k => Math.min(12, H(b[i + k])) * w); const B = [.282095, .488603 * d.y, .488603 * d.z, .488603 * d.x, 1.092548 * d.x * d.y, 1.092548 * d.y * d.z, .315392 * (3 * d.z * d.z - 1), 1.092548 * d.x * d.z, .546274 * (d.x * d.x - d.y * d.y)]; B.forEach((q, k) => { S[k].x += c[0] * q; S[k].y += c[1] * q; S[k].z += c[2] * q; }); } }
  S.forEach(v => v.multiplyScalar(4 * Math.PI / W)); return S;
}
export class World {
  constructor(canvas, level) {
    this.q = LEVELS[level] || LEVELS.high; this.canvas = canvas; const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, depth: false, powerPreference: 'high-performance', alpha: false, stencil: false });
    r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.setClearColor(0x02040a, 1); r.info.autoReset = false;
    this.scene = new THREE.Scene(); this.cam = new THREE.PerspectiveCamera(60, 1, .06, 5200); this.home = new THREE.Group(); this.scene.add(this.home); this.scale = this.q.scale; this.mode = 'auto'; this.gov = { n: 0, sum: 0, bad: 0, good: 0, half: 0, cap: 1, skip: 0, last: 0, ms: 16.7 }; this.ups = []; this.t = 0; U.uExposure.value = 1.0;
    this.post = new Post(r, { hdr: this.q.hdr, samples: this.q.msaa }); if (!this.q.hdr) setInlineTone(true);
  }
  async load() {
    this.tree = new Tree(); const room = await loadRoom(this.q); this.room = room; this.home.add(room.group); await this.tree.load(room.tw, room.twn, this.q); this.home.add(this.tree.group);
    this.fire = await makeFire(); this.home.add(this.fire); this.home.add(makeFlames([...room.pts.candles.map(p => [...p, 1]), ...room.pts.tea.map(p => [...p, .62])]));
    this.home.add(makeGlow(room.pts.bulbs.flatMap(p => [[p[0], p[1], p[2], .085, 1, .62, .26, .55, .3], [p[0], p[1], p[2], .020, 1, .80, .50, 7, .3]]))); this.home.add(makeGlow([[2.80, 1.52, 1.80, 1.5, 1, .62, .30, .16, 0], [1.05, .50, -2.2, 2.2, 1, .40, .12, .16, 1]]));
    this.dust = makeDust(); this.home.add(this.dust); this.win = makeWindow(); this.home.add(this.win);
  }
  capture() { // reflections and soft light come from the finished room itself
    const r = this.r, hide = [this.dust, ...(this.noCapture || [])].filter(o => o?.visible); hide.forEach(o => o.visible = false); const inline = !this.q.hdr; if (inline) setInlineTone(false); const hv = this.home.visible; this.home.visible = true;
    U.uEnvOn.value = this.envRT ? 1 : 0; const ph = PH.value; PH.value = 128; const t = this.t; const rt = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }); const cc = new THREE.CubeCamera(.08, 30, rt); cc.position.copy(U.uEnvPos.value); this.scene.add(cc); cc.updateMatrixWorld(true);
    const go = () => { cc.update(r, this.scene); }; go(); this.home.visible = hv; hide.forEach(o => o.visible = true); PH.value = ph; this.scene.remove(cc); if (inline) setInlineTone(true); const probe = () => projectSH(r, rt).then(c => c.forEach((v, i) => U.uSH.value[i].copy(v)));
    return probe().then(() => { U.uEnv.value = rt.texture; U.uEnvMax.value = 7; U.uEnvOn.value = 1; const old = this.envRT; this.envRT = rt; old?.dispose(); });
  }
  warm(groups) { // sends every model and picture to the graphics chip before anyone looks
    const was = groups.map(g => g.visible), c = this.cam, p = c.position.clone(), q = c.quaternion.clone(); groups.forEach(g => g.visible = true); for (const [x, y, z] of [[0, 1.4, 1], [-1, 1.2, 10.4]]) for (let i = 0; i < 6; i++) { c.position.set(x, y, z); c.rotation.set(0, i * Math.PI / 3, 0, 'YXZ'); c.updateMatrixWorld(); this.post.render(this.scene, c); } groups.forEach((g, i) => g.visible = was[i]); c.position.copy(p); c.quaternion.copy(q);
  }
  resize() {
    const w = this.canvas.clientWidth || innerWidth, h = this.canvas.clientHeight || innerHeight, d = Math.min(devicePixelRatio || 1, 3, Math.sqrt(PX[this.mode] / (w * h))), W = Math.round(w * d), H = Math.round(h * d); this.dpr = d; this.r.setPixelRatio(1); if (this.canvas.width !== W || this.canvas.height !== H) this.r.setSize(W, H, false);
    const k = Math.max(this.scale, Math.min(1, 1.15 / d)), sw = Math.round(W * k / 2) * 2, sh = Math.round(H * k / 2) * 2; this.drawn = [sw, sh, W, H]; this.post.size(sw, sh, W, H); this.post.fin.uniforms.sh.value = k > .97 ? .55 : .9; PH.value = sh; PR.value = sh / 800; this.cam.aspect = w / h; this.cam.fov = this.fov(w / h); this.cam.updateProjectionMatrix();
  }
  setMode(m) { this.mode = PX[m] ? m : 'auto'; this.scale = m === 'sharp' ? 1 : m === 'light' ? .7 : this.q.scale; Object.assign(this.gov, { bad: 0, good: 0, half: m === 'light' ? 1 : 0, cap: 1, n: 0, sum: 0 }); this.resize(); }
  report() { const [a, b, W, H] = this.drawn; return `${Math.round(1000 / this.gov.ms)} FPS, ${W} by ${H}, drawn at ${Math.round(a / W * 100)}%`; }
  // Keeps an even pace: 60 when the phone can hold it, otherwise a steady 30 with a sharper picture, never in between.
  pace(now) {
    const g = this.gov; if (!g.last) { g.last = now; return true; } const raw = now - g.last; if (g.half ? raw < 29.5 : raw < 14.2) return false; g.last = now; if (raw > 250) return true; g.sum += raw; g.max = Math.max(g.max || 0, raw); if (++g.n < 48) return true; const ms = g.ms = g.sum / g.n; g.n = g.sum = g.max = 0; if (this.hold > 0) { this.hold--; return true; } const goal = g.half ? 33.4 : 16.7;
    if (ms > goal * 1.13) { g.good = 0; if (++g.bad >= 2) { g.bad = 0; g.cap = Math.min(g.cap, this.scale - .01); const min = g.half ? .5 : .62; if (this.scale > min + .02) { this.scale = Math.max(min, this.scale * (ms > goal * 1.5 ? .82 : .91)); this.resize(); this.hold = 1; } else if (!g.half) { g.half = 1; g.cap = 1; this.scale = Math.min(.9, this.q.scale); this.resize(); this.hold = 1; } this.saved?.(this.scale, g.half); } }
    else { g.bad = 0; if (ms < goal * 1.03 && ++g.good >= 7) { g.good = 0; const k = Math.min(1, this.scale * 1.07); if (k <= g.cap && k > this.scale + .01) { this.scale = k; this.resize(); this.hold = 1; this.saved?.(this.scale, g.half); } } } return true;
  }
  fov(a) { return a < .62 ? 72 : a < 1 ? 64 : a < 1.5 ? 54 : 50; }
  frame(dt) {
    this.t += dt; const t = this.t; U.uTime.value = t; const n = Math.sin(t * 9.1) * .5 + Math.sin(t * 13.7 + 1.3) * .3 + Math.sin(t * 5.3 + .7) * .45 + Math.sin(t * 23.1) * .12; U.uFireK.value = 1 + .10 * n; U.uFireP.value.set(ROOM.fire.x + .03 * Math.sin(t * 7.3), ROOM.fire.y + .03 * Math.sin(t * 9.7), ROOM.fire.z);
    this.tree.update(t); for (const u of this.ups) u(dt, t); this.r.info.reset(); this.post.render(this.scene, this.cam);
  }
}
