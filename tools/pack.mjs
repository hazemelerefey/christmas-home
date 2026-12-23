import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt, weld, reorder, quantize } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { statSync } from 'fs';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const B = '/home/user/xmas/build/', P = '/home/user/xmas/web/public/a/';
for (const n of process.argv.slice(2)) {
  const d = await io.read(B + n + '.glb');
  await d.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeTexcoord: 13, quantizeNormal: 8 }));
  await io.write(P + n + '.glb', d);
  console.log(n, (statSync(B + n + '.glb').size / 1024) | 0, '->', (statSync(P + n + '.glb').size / 1024) | 0, 'KB');
}
