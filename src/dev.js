import { World } from './scene/world.js';
const p = new URLSearchParams(location.search); const w = new World(document.getElementById('c'), p.get('q') || 'high'); window.W = w;
await w.load(); w.tree.setDesign(p.get('d') || 'hearth'); w.resize();
const v = (p.get('cam') || '0,1.5,3.0,-0.15,1.1,-2').split(',').map(Number); w.cam.position.set(v[0], v[1], v[2]); w.cam.lookAt(v[3], v[4], v[5]); w.t = +(p.get('t') || 3); w.frame(.016); await w.capture(); await w.capture(); w.frame(.016); window.READY = 1; window.INFO = { ...w.r.info.render };
