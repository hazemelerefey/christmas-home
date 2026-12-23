// Picture pipeline: the room is drawn at a size the phone can hold steadily, graded, then rebuilt at the
// screen's own resolution with an edge aware upscale and contrast adaptive sharpening.
import * as THREE from 'three';
import { U, TONE } from './core.js';
const VS = 'out vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }';
const quad = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)).setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2)));
quad.frustumCulled = false; const qs = new THREE.Scene(); qs.add(quad); const qc = new THREE.Camera();
const pass = (fs, un, x = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: 'precision highp float; in vec2 v; layout(location=0) out vec4 o;\n' + fs, uniforms: un, depthTest: false, depthWrite: false, ...x });
const BICUBIC = `vec3 bic(sampler2D t,vec2 uv,vec2 sz){ vec2 p=uv*sz,c=floor(p-.5)+.5,f=p-c; vec2 w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f),w12=w1+w2; vec2 a=(c-1.)/sz,b=(c+w2/w12)/sz,d=(c+2.)/sz;
  vec3 r=texture(t,vec2(b.x,a.y)).rgb*w12.x*w0.y+texture(t,vec2(a.x,b.y)).rgb*w0.x*w12.y+texture(t,b).rgb*w12.x*w12.y+texture(t,vec2(d.x,b.y)).rgb*w3.x*w12.y+texture(t,vec2(b.x,d.y)).rgb*w12.x*w3.y; float k=w12.x*w0.y+w0.x*w12.y+w12.x*w12.y+w3.x*w12.y+w12.x*w3.y; return r/k; }`;
export class Post {
  constructor(r, { hdr = true, samples = 4 } = {}) {
    this.r = r; this.samples = samples; this.hdr = hdr; this.levels = 4; const t = { value: null }, px = { value: new THREE.Vector2() };
    if (hdr) {
      this.first = pass(`uniform sampler2D t; uniform vec2 px; vec3 s(vec2 d){ vec3 c=min(texture(t,v+d*px).rgb,vec3(40.)); float l=max(c.r,max(c.g,c.b)); return c/(1.+l*.12); } void main(){ vec3 c=(s(vec2(-1,-1))+s(vec2(1,-1))+s(vec2(-1,1))+s(vec2(1,1)))*.25; float l=max(c.r,max(c.g,c.b)); o=vec4(c*smoothstep(.55,1.9,l),1.); }`, { t, px });
      this.down = pass(`uniform sampler2D t; uniform vec2 px; void main(){ vec3 c=texture(t,v).rgb*4.+texture(t,v+vec2(-1,-1)*px).rgb+texture(t,v+vec2(1,-1)*px).rgb+texture(t,v+vec2(-1,1)*px).rgb+texture(t,v+px).rgb; o=vec4(c/8.,1.); }`, { t, px });
      this.up = pass(`uniform sampler2D t; uniform vec2 px; uniform float k; void main(){ vec3 c=(texture(t,v+vec2(-1,0)*px).rgb+texture(t,v+vec2(1,0)*px).rgb+texture(t,v+vec2(0,-1)*px).rgb+texture(t,v+vec2(0,1)*px).rgb)*.125+(texture(t,v+px).rgb+texture(t,v-px).rgb+texture(t,v+vec2(px.x,-px.y)).rgb+texture(t,v+vec2(-px.x,px.y)).rgb)*.125; o=vec4(c*k,1.); }`, { t, px, k: { value: 1 } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
      this.grade = pass(`uniform sampler2D t,b; uniform float uExposure,asp; ${TONE} void main(){ vec3 c=texture(t,v).rgb+texture(b,v).rgb*.085; vec2 q=(v-.5)*vec2(min(asp,1.)*.55+.45,1.); float vg=1.-dot(q,q)*.62; c=toneMap(c*vg*vg); float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(vec3(l),c,1.06); c=mix(c,c*c*(3.-2.*c),.16); c*=mix(vec3(.965,.99,1.05),vec3(1.012,1.,.975),smoothstep(0.,.5,l)); o=vec4(toSRGB(clamp(c,0.,1.)),1.); }`, { t, b: { value: null }, uExposure: U.uExposure, asp: { value: 1 } });
    }
    this.fin = pass(`uniform sampler2D t; uniform vec2 px,sz; uniform float uTime,sh,fade; ${BICUBIC} float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);} float lu(vec3 c){return dot(c,vec3(.3,.59,.11));}
      void main(){ vec3 e=bic(t,v,sz); vec3 a=texture(t,v+vec2(0,-px.y)).rgb,b=texture(t,v+vec2(-px.x,0)).rgb,c=texture(t,v+vec2(px.x,0)).rgb,d=texture(t,v+vec2(0,px.y)).rgb; vec3 mn=min(min(a,b),min(c,d)),mx=max(max(a,b),max(c,d)); e=clamp(e,min(mn,e),max(mx,e));
      vec3 h1=mn/(4.*max(mx,vec3(.004))),h2=(1.-mx)/min(4.*mn-4.,vec3(-.004)); float w=max(-.1875,min(max(max(-h1.r,h2.r),max(max(-h1.g,h2.g),max(-h1.b,h2.b))),0.))*sh; float n=lu(a)+lu(b)+lu(c)+lu(d); n=clamp(abs(n*.25-lu(e))/max(lu(mx)-lu(mn),.02),0.,1.); w*=1.-.5*n; e=(e+(a+b+c+d)*w)/(1.+4.*w); e+=(h(v*917.+fract(uTime))-.5)*.010; o=vec4(clamp(e,0.,1.)*fade,1.); }`, { t, px, sz: { value: new THREE.Vector2() }, uTime: U.uTime, sh: { value: .85 }, fade: this.fade = { value: 1 } });
    this.t = t; this.px = px;
  }
  size(w, h, W, H) { // drawn size, screen size
    if (this.w === w && this.hh === h && this.main) return; this.w = w; this.hh = h; this.dispose(); const L = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false }, F = { ...L, type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat }, B = { ...L, type: THREE.UnsignedByteType };
    this.main = new THREE.WebGLRenderTarget(w, h, { ...(this.hdr ? F : B), depthBuffer: true, samples: this.samples, resolveDepthBuffer: false, resolveStencilBuffer: false }); this.m = [];
    if (this.hdr) { this.ldr = new THREE.WebGLRenderTarget(w, h, B); for (let i = 0, a = w >> 1, b = h >> 1; i < this.levels; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); this.m.push(new THREE.WebGLRenderTarget(a, b, F)); } this.grade.uniforms.asp.value = w / h; } this.fin.uniforms.sz.value.set(w, h);
  }
  dispose() { this.main?.dispose(); this.ldr?.dispose(); this.m?.forEach(x => x.dispose()); this.main = this.ldr = null; }
  q(mat, src, dst) { quad.material = mat; this.t.value = src.texture; this.px.value.set(1 / src.width, 1 / src.height); this.r.setRenderTarget(dst); this.r.render(qs, qc); }
  render(scene, cam) {
    const r = this.r; r.setRenderTarget(this.main); r.clear(); r.render(scene, cam); const ac = r.autoClear; r.autoClear = false; let s = this.main;
    if (this.hdr) { this.m.forEach((d, i) => { this.q(i ? this.down : this.first, s, d); s = d; }); for (let i = this.m.length - 1; i > 0; i--) { this.up.uniforms.k.value = 1.15; this.q(this.up, this.m[i], this.m[i - 1]); } this.grade.uniforms.b.value = this.m[0].texture; this.q(this.grade, this.main, this.ldr); s = this.ldr; }
    this.q(this.fin, s, null); r.autoClear = ac;
  }
}
