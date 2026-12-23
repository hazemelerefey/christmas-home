// low triangle versions of the small props, for ornaments and gifts seen across the room
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt, weld, simplifyPrimitive, weldPrimitive } from '@gltf-transform/functions'; import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer'; import { statSync } from 'fs';
await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const d = await io.read('/home/user/xmas/build/props.glb'); let tot = 0; const out = [];
for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  const idx = p.getIndices().getArray(), pos = p.getAttribute('POSITION').getArray(), col = p.getAttribute('COLOR_0'), n = pos.length / 3; const target = 420 * 3;
  // merge vertices by position + colour so hard edges can collapse; normals are rebuilt after
  const at = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const c = col.getElement(i, []); at[i * 3] = c[0]; at[i * 3 + 1] = c[1]; at[i * 3 + 2] = c[2]; }
  let r = idx.length > target ? MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(idx), pos, 3, at, 3, [.35, .35, .35], null, target, .12, [])[0] : new Uint32Array(idx);
  if (r.length > target * 1.5) r = MeshoptSimplifier.simplifySloppy(r, pos, 3, null, target, .2)[0];
  // compact
  const map = new Map(), order = []; const ni = new Uint16Array(r.length); r.forEach((v, i) => { if (!map.has(v)) { map.set(v, order.length); order.push(v); } ni[i] = map.get(v); });
  for (const s of p.listSemantics()) { const a = p.getAttribute(s), k = a.getElementSize(), src = a.getArray(), dst = new src.constructor(order.length * k); order.forEach((v, i) => { for (let c = 0; c < k; c++) dst[i * k + c] = src[v * k + c]; }); a.setArray(dst); }
  p.getIndices().setArray(ni); tot += r.length / 3; out.push(m.getName() + ' ' + idx.length / 3 + '>' + r.length / 3);
}
console.log(out.join(', '), 'total', tot);
await d.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium' })); await io.write('/home/user/xmas/web/public/a/props_lo.glb', d); console.log((statSync('/home/user/xmas/web/public/a/props_lo.glb').size / 1024) | 0, 'KB');
