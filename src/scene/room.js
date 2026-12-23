import * as THREE from 'three';
import { U, mat, tex, glb, json, PBR_FS, rng, ROOM } from './core.js';
const LM_VS = /* glsl */`
#ifdef VLIT
in vec4 _lv; out vec4 vLV; out float vLT;
#else
in vec2 uv1;
#endif
out vec2 vL; out vec2 vU; out vec3 vP; out vec3 vN; out vec3 vC; out vec2 vR;
#ifdef VC
in vec4 color;
#endif
#ifdef HASPBR
in vec4 _pbr;
#endif
void main(){ vec4 p=modelMatrix*vec4(position,1.); vP=p.xyz; vN=normalize(mat3(modelMatrix)*normal);
#ifdef VLIT
 vL=vec2(0.); vLV=_lv*_lv; vLT=_pbr.w*_pbr.w;
#else
 vL=uv1;
#endif
#ifdef HASUV
 vU=uv;
#else
 vec3 a=abs(vN); vU=(a.x>a.y&&a.x>a.z?vP.zy:(a.y>a.z?vP.xz:vP.xy))*.9;
#endif
#ifdef VC
 vC=color.rgb*color.rgb;
#else
 vC=vec3(1.);
#endif
#ifdef HASPBR
 vR=_pbr.xy;
#else
 vR=vec2(.6,0.);
#endif
 gl_Position=projectionMatrix*viewMatrix*p; }`;
const LM_FS = /* glsl */`
in vec2 vL,vU; in vec3 vP,vN,vC; in vec2 vR; uniform sampler2D tLM0,tLM1,tLM2,tGrunge; uniform vec3 uLMR;
#ifdef MAP
uniform sampler2D tMap;
#endif
#ifdef NMAP
uniform sampler2D tNrm; uniform float uNS;
#endif
#ifdef RMAP
uniform sampler2D tRgh;
#endif
uniform float uRough;
${PBR_FS}
#ifdef VLIT
in vec4 vLV; in float vLT;
#endif
vec3 lm(out float fr){
#ifdef VLIT
 fr=vLV.a*uLMR.y; return vLV.rgb*uLMR.x*uStatK+uFireC*(vLV.a*uLMR.y*uFireK)+uTreeC*(vLT*uLMR.z*uTreeK);
#else
 vec3 a=texture(tLM0,vL).rgb; vec2 b=vec2(texture(tLM1,vL).r,texture(tLM2,vL).r); a*=a; b*=b; fr=b.r*uLMR.y; return a*uLMR.x*uStatK+uFireC*(b.r*uLMR.y*uFireK)+uTreeC*(b.g*uLMR.z*uTreeK);
#endif
}
void main(){
  vec3 N=normalize(vN),V=normalize(cameraPosition-vP); vec3 alb=vC; float rough=vR.x,metal=vR.y; vec3 g=texture(tGrunge,vU*.55).rgb; float fr;
#ifdef MAP
  alb*=texture(tMap,vU).rgb; rough=uRough;
#endif
#ifdef RMAP
  rough=texture(tRgh,vU).r;
#endif
#ifdef NMAP
  vec3 nm=texture(tNrm,vU).xyz*2.-1.; nm.xy*=uNS; N=perturb(vP,N,vU,normalize(nm));
#endif
  alb*=.90+.20*g.r; rough=clamp(rough+(g.g-.5)*.34,.05,1.);
  vec3 irr=lm(fr);
#ifdef NMAP
  // give the baked light a direction so bumps read: compare the bumped normal with the flat one against the fire and the ceiling
  vec3 l=normalize(uFireP-vP); float k=1.+(dot(N,l)-dot(normalize(vN),l))*1.1*fr/(fr+.35)+(N.y-normalize(vN).y)*.35; irr*=clamp(k,.25,1.8);
#endif
  float occ=clamp(lum(irr)/(lum(shIrr(N))+.02),0.,1.25); vec3 c=shade(vP,N,V,alb,rough,metal,irr,occ);
#ifdef SOOT
  c*=mix(.62,.20,smoothstep(.25,.95,vP.y+.12*(g.r-.5)))*(.75+.5*g.g);
#endif
#ifdef EMBER
  if(vC.r<.13){ float n=vnoise(vP*46.+vec3(0,uTime*.12,0)),m=vnoise(vP*17.-vec3(0,uTime*.2,0)); float e=smoothstep(.60,.86,n*.6+m*.55)*smoothstep(.62,.2,vP.y)*(1.-.25*sin(uTime*3.+m*9.)); c+=vec3(1.,.16,.015)*e*3.4; }
#endif
  oC=finish(c,1.);
}`;
const DYN_VS = /* glsl */`
in vec4 color; in vec4 _pbr; out vec3 vP,vN,vC; out vec4 vR;
void main(){ vec4 p=modelMatrix*vec4(position,1.); vP=p.xyz; vN=normalize(mat3(modelMatrix)*normal); vC=color.rgb*color.rgb; vR=_pbr; gl_Position=projectionMatrix*viewMatrix*p; }`;
const DYN_FS = /* glsl */`
in vec3 vP,vN,vC; in vec4 vR; ${PBR_FS}
void main(){ vec3 N=normalize(vN),V=normalize(cameraPosition-vP); if(!gl_FrontFacing) N=-N; vec3 e=dynIrr(vP,N); vec3 c=shade(vP,N,V,vC,clamp(vR.x,.06,1.),vR.y,e,.9);
#ifdef SHADE_LAMP
 if(vP.x>2.4&&vP.y>1.34&&vP.y<1.68&&vP.z>1.1&&vP.z<2.4) c+=vec3(1.,.55,.22)*(1.15+.5*smoothstep(1.66,1.45,vP.y));
#endif
 oC=finish(c,1.); }`;
export const dynMat = (d = {}) => mat({ vs: DYN_VS, fs: DYN_FS, defines: d, side: THREE.DoubleSide, name: 'dyn' });
export const FOL_VS = /* glsl */`
in vec4 _at; out vec2 vU; out vec3 vP,vN; out vec2 vA; out vec3 vG;
#ifdef GLOW
in vec4 _glow; uniform vec3 uG[4];
#endif
void main(){ vec4 p=modelMatrix*vec4(position,1.); vP=p.xyz; vN=normalize(mat3(modelMatrix)*normal); vU=uv; vA=_at.xy; 
#ifdef GLOW
 vG=uG[0]*_glow.x+uG[1]*_glow.y+uG[2]*_glow.z+uG[3]*_glow.w;
#else
 vG=vec3(0.);
#endif
 gl_Position=projectionMatrix*viewMatrix*p; }`;
export const FOL_FS = /* glsl */`
in vec2 vU,vA; in vec3 vP,vN,vG; uniform sampler2D tTwig,tTwigN; uniform vec3 uTintA,uTintB; uniform float uTint,uSnow,uAmb,uGlit;
void main(){ vec4 t=texture(tTwig,vU); float a=(t.a-.42)/max(fwidth(t.a),1e-3)+.5; if(a<=.02) discard;
  vec3 N=normalize(vN),V=normalize(cameraPosition-vP); vec3 nm=texture(tTwigN,vU).xyz*2.-1.; nm.xy*=.9; N=perturb(vP,N,vU,normalize(nm));
  float hv=hash3(floor(vP*9.)); vec3 alb=t.rgb*(.80+.40*hv); float l=lum(t.rgb); float stem=smoothstep(.0,.03,t.r-t.g);
  vec3 tc=mix(uTintA,uTintB,smoothstep(.45,1.,vA.y))*l*7.; alb=mix(alb,tc,uTint*(1.-stem*.7));
  float sn=0.; if(uSnow>0.){ float n=vnoise(vP*26.)*.6+vnoise(vP*70.)*.4; sn=smoothstep(.95-uSnow*.75,1.12-uSnow*.55,vN.y*.55+vA.y*.45+n*.42)*uSnow; sn=max(sn,smoothstep(.8,1.,vA.y)*uSnow*.35*n); alb=mix(alb,vec3(.86,.90,.96)*(.55+.45*smoothstep(0.,.05,l)),sat(sn)); }
  float ao=vA.x*vA.x; vec3 e=dynIrr(vP,N)*uAmb*ao; 
  float back=sat(dot(-N,normalize(uFireP-vP)))*.35; e+=uFireC*uFireK*back*ao/(dot(uFireP-vP,uFireP-vP)+.4);
  vec3 c=alb*(e+vG*(.35+.65*vA.x)*uTreeK*3.2); float nv=sat(dot(N,V)); vec3 R=reflect(-V,N); c+=envSpec(vP,R,.42)*envBRDF(.42,nv).x*.055*ao*(1.+sn);
  c+=vG*uTreeK*.035*(1.-stem);
  if(uGlit>0.){ vec3 q=floor(vP*420.); float h=hash3(q); float s=step(.985,h)*pow(.5+.5*sin(h*900.+dot(V,vec3(31.,47.,23.))*7.),14.); c+=(e*3.+vG*4.+.05)*s*uGlit*3.; }
  oC=finish(c,sat(a)); }`;
export const folU = () => ({ uTintA: { value: new THREE.Color(.1, .3, .1) }, uTintB: { value: new THREE.Color(.2, .4, .15) }, uTint: { value: 0 }, uSnow: { value: 0 }, uAmb: { value: 1 }, uGlit: { value: 0 }, uG: { value: [0, 1, 2, 3].map(() => new THREE.Vector3(1, .7, .35)) } });
function fur(g, n, h) { // rug pile: stacked shells
  const N = new THREE.InstancedBufferGeometry(); N.index = g.index; for (const k in g.attributes) N.setAttribute(k, g.attributes[k]); N.instanceCount = n;
  N.setAttribute('aS', new THREE.InstancedBufferAttribute(new Float32Array(Array.from({ length: n }, (_, i) => i / Math.max(1, n - 1))), 1)); N.userData.h = h; return N;
}
export async function loadRoom(q) {
  const [m, pts, lm0, lm1, lm2, gr, fc, fn, fr, st, bc, bn, kc, kn, bk, tw, twn, lmr] = await Promise.all([glb('room.glb'), json('points.json'), tex('lm0.webp', { repeat: false, flip: true }), tex('lm1.webp', { repeat: false, red: true }), tex('lm2.webp', { repeat: false, red: true }), tex('grunge.webp'),
    tex('floor_col.webp', { srgb: true, aniso: 8 }), tex('floor_nrm.webp', { aniso: 8 }), tex('floor_rgh.webp'), tex('stone_col.webp', { srgb: true }), tex('brick_col.webp', { srgb: true }), tex('brick_nrm.webp'), tex('knit_col.webp', { srgb: true }), tex('knit_nrm.webp'), tex('bark_col.webp', { srgb: true }), tex('twig.webp', { srgb: true, repeat: false }), tex('twig_nrm.webp', { repeat: false }), json('lm.json')]);
  U.tLM0.value = lm0; U.tLM1.value = lm1; U.tLM2.value = lm2; U.tGrunge.value = gr; U.uLMR.value.set(...lmr);
  const g = new THREE.Group(); const L = (n, d, u = {}) => { const o = m[n]; o.material = mat({ name: n, vs: LM_VS, fs: LM_FS, defines: d, uniforms: { uRough: { value: .6 }, uNS: { value: 1 }, ...u } }); o.matrixAutoUpdate = false; g.add(o); return o; };
  const V = t => ({ value: t });
  L('vc', { VC: 1, HASPBR: 1 }).material.side = THREE.DoubleSide;
  L('floor', { HASUV: 1, MAP: 1, NMAP: 1, RMAP: 1 }, { tMap: V(fc), tNrm: V(fn), tRgh: V(fr), uNS: V(.75) });
  L('mould', { VC: 1, HASPBR: 1, VLIT: 1 }).material.side = THREE.DoubleSide; L('carved', { HASUV: 1, HASPBR: 1, VLIT: 1, MAP: 1 }, { tMap: V(st), uRough: V(.36) });
  L('stone', { HASUV: 1, MAP: 1 }, { tMap: V(st), uRough: V(.34) });
  L('brick', { HASUV: 1, MAP: 1, NMAP: 1, SOOT: 1 }, { tMap: V(bc), tNrm: V(bn), uRough: V(.9) }).material.side = THREE.DoubleSide;
  L('knit', { HASUV: 1, VC: 1, MAP: 1, NMAP: 1 }, { tMap: V(kc), tNrm: V(kn), uRough: V(.95) });
  L('bark', { HASUV: 1, VC: 1, MAP: 1, EMBER: 1 }, { tMap: V(bk), uRough: V(.92) });
  // rug
  const R = m.rug; const furTex = (() => { const n = 256, d = new Uint8Array(n * n * 4), r = rng(5); for (let k = 0; k < 9000; k++) { const x = r() * n | 0, y = r() * n | 0, i = (y * n + x) * 4, v = 70 + r() * 185; if (d[i] < v) { d[i] = v; d[i + 1] = r() * 255; } const j = (y * n + (x + 1) % n) * 4; if (d[j] < v * .82) { d[j] = v * .82; d[j + 1] = d[i + 1]; } } for (let i = 3; i < d.length; i += 4) d[i] = 255; const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t; })();
  const RN = q.rug; const RG = fur(R.geometry, RN, .042);
  const rug = new THREE.Mesh(RG, mat({ name: 'rug', a2c: true, uniforms: { tF: V(furTex) }, vs: `in vec2 uv1; in float aS; out vec2 vL,vU; out float vS; out vec3 vP; void main(){ vec4 p=modelMatrix*vec4(position,1.); vU=vec2(uv.x,uv.y); vL=uv1; vS=aS; vec2 e=min(vU,1.-vU)*vec2(2.7,1.86); float ed=smoothstep(0.,.05,min(e.x,e.y)); p.y+=aS*.040*(.45+.55*ed)+.002; p.xz+=vec2(sin(p.x*7.+p.z*3.),cos(p.z*6.-p.x*4.))*.012*aS*aS+normalize(p.xz-vec2(.42,-.12)+1e-4)*(1.-ed)*aS*.03; vP=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }`,
    fs: `in vec2 vL,vU; in float vS; in vec3 vP; uniform sampler2D tF,tLM0,tLM1,tLM2; uniform vec3 uLMR; void main(){ vec2 w=vU*vec2(2.7,1.86); vec2 c=vec2(vnoise(vec3(w*9.,1.)),vnoise(vec3(w*9.,7.)))-.5; vec2 q=(w+c*.045*vS*vS)*3.1; vec4 t=texture(tF,q); float md=textureLod(tF,q,2.).r; float a=1.; if(vS>0.){ float hh=max(t.r,md*1.15); a=(hh-vS*.80-.06)/max(fwidth(hh),.05)+.5; vec2 e=min(vU,1.-vU)*vec2(2.7,1.86); a-=smoothstep(.022,0.,min(e.x,e.y)-.02*(t.g-.3))*2.; if(a<.05) discard; }
     vec3 L0=texture(tLM0,vL).rgb,L1=vec3(texture(tLM1,vL).r,texture(tLM2,vL).r,0.); L0*=L0;L1*=L1; vec3 irr=L0*uLMR.x*uStatK+uFireC*L1.r*uLMR.y*uFireK+uTreeC*L1.g*uLMR.z*uTreeK; vec3 V=normalize(cameraPosition-vP); vec3 l=uFireP-vP; float rim=pow(1.-sat(V.y),3.);
     vec3 alb=mix(vec3(.30,.235,.165),vec3(.80,.72,.59),vS*vS*.75+.25*t.g)*(.40+.60*vS)*(.86+.28*vnoise(vec3(w*5.,3.))); vec3 col=alb*irr*(2.0+rim*.8); oC=finish(col,sat(a)); }` }));
  rug.applyMatrix4(R.matrixWorld); g.add(rug);
  const d = m.dyn; d.material = dynMat({ SHADE_LAMP: 1 }); g.add(d);
  const lit = m.lit; lit.material = mat({ name: 'lit', vs: 'in vec4 color; out vec3 vC; void main(){ vC=color.rgb*color.rgb; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fs: 'in vec3 vC; void main(){ oC=finish(vC*3.2,1.);}' }); g.add(lit);
  const fu = folU(); const gar = m.garland; gar.material = mat({ name: 'garland', vs: FOL_VS, fs: FOL_FS, uniforms: { ...fu, tTwig: V(tw), tTwigN: V(twn) }, side: THREE.DoubleSide, a2c: true }); fu.uAmb.value = 1.1; fu.uSnow.value = .06; g.add(gar);
  g.updateMatrixWorld(true);
  return { group: g, pts, lit, tw, twn, furTex, mesh: m, rug, knit: { kc, kn }, barkTex: bk };
}
