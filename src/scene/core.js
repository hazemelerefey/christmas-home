// Shared light state and the small physically based shader every surface uses.
import { asset } from '../asset.js'; import * as THREE from 'three';
export const ROOM = { x0: -2.9, x1: 3.1, z0: -2.8, z1: 3.6, h: 2.95, tree: new THREE.Vector3(-1.0, 0, -1.52), fire: new THREE.Vector3(1.05, .46, -2.36) };
export const U = {
  uTime: { value: 0 }, uEnv: { value: null }, uEnvMax: { value: 6 }, uEnvOn: { value: 0 },
  uEnvPos: { value: new THREE.Vector3(.1, 1.25, .1) },
  uBoxMin: { value: new THREE.Vector3(-2.9, 0, -2.8) }, uBoxMax: { value: new THREE.Vector3(3.1, 2.95, 3.6) },
  uSH: { value: Array.from({ length: 9 }, () => new THREE.Vector3()) },
  uFireP: { value: ROOM.fire.clone() }, uFireC: { value: new THREE.Color(1, .44, .13) }, uFireK: { value: 1 },
  uTreeP: { value: new THREE.Vector3(-1.0, 1.15, -1.52) }, uTreeC: { value: new THREE.Color(1, .72, .4) }, uTreeK: { value: 1 },
  uStatK: { value: 1 }, uSpot: { value: 1 }, uNeutral: { value: 0 }, uKey: { value: 0 }, uExposure: { value: 1 },
  tLM0: { value: null }, tLM1: { value: null }, tLM2: { value: null }, uLMR: { value: new THREE.Vector3(4, 4, 4) }, tGrunge: { value: null }
};
export const flags = { inlineTone: false };
export const TONE = /* glsl */`
vec3 acesF(vec3 v){ vec3 a=v*(v+.0245786)-.000090537; vec3 b=v*(.983729*v+.4329510)+.238081; return a/b; }
vec3 toneMap(vec3 c){ const mat3 A=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777); const mat3 B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); return clamp(B*acesF(A*(c*uExposure/.6)),0.,1.); }
vec3 toSRGB(vec3 c){ return mix(c*12.92,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c)); }
`;
export const GLSL = /* glsl */`
precision highp float; precision highp samplerCube;
uniform float uTime,uEnvMax,uFireK,uTreeK,uStatK,uExposure,uEnvOn;
uniform samplerCube uEnv; uniform vec3 uEnvPos,uBoxMin,uBoxMax; uniform vec3 uSH[9];
uniform float uSpot;
uniform vec3 uFireP,uFireC,uTreeP,uTreeC; uniform float uNeutral,uKey;
#define PI 3.14159265
float sat(float x){return clamp(x,0.,1.);}
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float hash3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vnoise(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x),f.y),f.z);}
vec3 shIrr(vec3 n){ // three.js SH9 basis
  return max(vec3(0.), uSH[0]*.886227+uSH[1]*2.*.511664*n.y+uSH[2]*2.*.511664*n.z+uSH[3]*2.*.511664*n.x+uSH[4]*2.*.429043*n.x*n.y+uSH[5]*2.*.429043*n.y*n.z+uSH[6]*(.743125*n.z*n.z-.247708)+uSH[7]*2.*.429043*n.x*n.z+uSH[8]*.429043*(n.x*n.x-n.y*n.y))/PI; }
vec3 envSpec(vec3 P,vec3 R,float rough){
  vec3 t=max((uBoxMax-P)/R,(uBoxMin-P)/R); float k=min(min(t.x,t.y),t.z); vec3 d=P+R*k-uEnvPos;
  vec3 c=textureLod(uEnv,d,sqrt(rough)*uEnvMax*.92).rgb*uEnvOn; return mix(c,vec3(dot(c,vec3(.2126,.7152,.0722)))*vec3(1.12,1.03,.90),uNeutral*.8); }
vec2 envBRDF(float r,float nv){ vec4 c0=vec4(-1.,-.0275,-.572,.022),c1=vec4(1.,.0425,1.04,-.04); vec4 q=r*c0+c1; float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; return vec2(-1.04,1.04)*a+q.zw; }
vec3 perturb(vec3 P,vec3 N,vec2 uv,vec3 m){ vec3 a=dFdx(P),b=dFdy(P); vec2 c=dFdx(uv),d=dFdy(uv); vec3 q1=cross(b,N),q2=cross(N,a); vec3 T=q1*c.x+q2*d.x,B=q1*c.y+q2*d.y; float k=max(dot(T,T),dot(B,B)); k=k==0.?0.:inversesqrt(k); return normalize(T*(m.x*k)+B*(m.y*k)+N*m.z); }
// light on things that move: baked room light as harmonics, plus the fire and the tree as soft lamps
vec3 dynIrr(vec3 P,vec3 N){
  vec3 e=shIrr(N);
  vec3 l=uFireP-P; float d2=dot(l,l); e+=uFireC*uFireK*2.1*sat((dot(N,l)*inversesqrt(d2)+.25)/1.25)/(d2+.35);
  vec3 q=uTreeP; q.y=clamp(P.y,.4,2.1); q.xz+=normalize(P.xz-q.xz+1e-4)*max(.0,.75*(1.-(q.y-.3)/2.1)); vec3 t=q-P; float t2=dot(t,t); e+=uTreeC*uTreeK*.15*sat((dot(N,t)*inversesqrt(t2+1e-4)+.4)/1.4)/(t2+.26)*smoothstep(-.1,.7,P.y);
  if(uKey>0.) e+=uKey*(vec3(1.05,.97,.86)*sat(dot(N,vec3(-.38,.60,.70))*.8+.2)+vec3(.20,.24,.32)*sat(N.x*.6+.3));
  return mix(e,vec3(lum(e))*vec3(1.10,1.03,.92),uNeutral); }
// a soft warm lamp that belongs to the gifts, so they are the brightest things on the floor
vec3 giftLamp(vec3 P,vec3 N){ vec3 l=vec3(.10,2.30,2.10)-P; float d2=dot(l,l); return uSpot*vec3(1.,.82,.60)*2.5*sat((dot(N,l)*inversesqrt(d2)+.3)/1.3)/(d2+1.2)*smoothstep(-.02,.16,P.y+.04); }
#ifdef INLINE_TONE
${TONE}
#endif
vec4 finish(vec3 c,float a){
#ifdef INLINE_TONE
  c=toSRGB(toneMap(c)); c+=(hash(gl_FragCoord.xy)-.5)/255.;
#endif
  return vec4(c,a); }
`;
const all = new Set();
export function mat(o) {
  const m = new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, uniforms: { ...U, ...(o.uniforms || {}) }, defines: { ...(o.defines || {}) },
    vertexShader: 'precision highp float;\nuniform float uTime;\n' + o.vs, fragmentShader: GLSL + 'layout(location=0) out vec4 oC;\n' + o.fs,
    side: o.side ?? THREE.FrontSide, transparent: !!o.transparent, depthWrite: o.depthWrite ?? !o.transparent, depthTest: o.depthTest ?? true, blending: o.blending ?? THREE.NormalBlending
  });
  if (o.a2c) m.alphaToCoverage = true;
  if (flags.inlineTone) m.defines.INLINE_TONE = 1;
  m.name = o.name || ''; all.add(m); m.addEventListener('dispose', () => all.delete(m)); return m;
}
export function setInlineTone(on) { flags.inlineTone = on; for (const m of all) { if (on) m.defines.INLINE_TONE = 1; else delete m.defines.INLINE_TONE; m.needsUpdate = true; } }
export const PBR_FS = /* glsl */`
vec3 shade(vec3 P,vec3 N,vec3 V,vec3 alb,float rough,float metal,vec3 irr,float occ){
  float nv=sat(dot(N,V)); vec3 F0=mix(vec3(.04),alb,metal); vec3 R=reflect(-V,N); vec2 b=envBRDF(rough,nv);
  return alb*(1.-metal)*irr+envSpec(P,R,rough)*(F0*b.x+b.y)*occ; }
`;
export function sprite(size, fn, fmt) { const c = document.createElement('canvas'); c.width = c.height = size; fn(c.getContext('2d'), size); const t = new THREE.CanvasTexture(c); return t; }
export const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));
export function rng(seed) { let s = seed >>> 0 || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

const tl = new THREE.TextureLoader();
export const progress = { done: 0, total: 1, cb: null };
function tick() { progress.done++; progress.cb?.(progress.done / progress.total); }
export function tex(n, { srgb = false, repeat = true, aniso = 4, mip = true, flip = true, red = false } = {}) {
  progress.total++;
  return new Promise((res, rej) => tl.load(asset(n), t => {
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = flip; if (red) t.format = THREE.RedFormat;
    if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.generateMipmaps = mip; if (!mip) t.minFilter = THREE.LinearFilter; tick(); res(t);
  }, undefined, () => rej(new Error('Could not load ' + n))));
}
export async function json(n) { progress.total++; const r = await fetch(asset(n)); const j = await r.json(); tick(); return j; }
let gl; export async function glb(n) {
  progress.total++;
  if (!gl) { const [{ GLTFLoader }, { MeshoptDecoder }] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), import('three/addons/libs/meshopt_decoder.module.js')]); gl = new GLTFLoader(); gl.setMeshoptDecoder(MeshoptDecoder); }
  const g = await gl.loadAsync(asset(n)); tick(); g.scene.updateMatrixWorld(true); const o = {}; g.scene.traverse(m => { if (m.isMesh) o[m.name] = m; }); return o;
}
