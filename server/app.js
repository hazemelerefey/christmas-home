// HTTP layer. One JSON document per tree, changed with optimistic locking, whatever the storage behind it.
// store: read(id, fresh) -> { rev, doc, tag } | null   create(doc) -> tag   write(id, { rev, doc, tag }) -> true | false (someone else was faster)
import { act, join, newTree, view, who, Fail } from '../src/data/logic.js';
const GONE = 'We couldn’t find that tree. Check the link.';
const hits = new Map(); // small per-instance brake against floods
function brake(ip, cost = 1) { const now = Date.now(), h = hits.get(ip) || { t: now, n: 0 }; if (now - h.t > 60000) { h.t = now; h.n = 0; } h.n += cost; hits.set(ip, h); if (hits.size > 5000) hits.clear(); if (h.n > 240) throw new Fail(429, 'Too many requests. Wait a minute and try again.'); }
export function makeApp(store, { push } = {}) {
  const load = async (id, fresh) => { const r = /^[a-z0-9]{6,12}$/.test(id) ? await store.read(id, fresh) : null; if (!r) throw new Fail(404, GONE); return r; };
  const change = async (id, f) => { for (let i = 0; i < 8; i++) { const { rev, doc: d, tag } = await load(id, true), doc = structuredClone(d), out = await f(doc); if (await store.write(id, { rev: rev + 1, doc, tag })) return { out, doc, rev: rev + 1 }; await new Promise(s => setTimeout(s, 15 + Math.random() * 60 * (i + 1))); } throw new Fail(503, 'The tree is busy. Try again in a moment.'); };
  return async function handle({ method, path, token, body, ip = '', origin = '' }) {
    try {
      const p = path.replace(/^\/api\/?/, '').split('/').filter(Boolean); brake(ip, method === 'GET' ? 1 : 4);
      if (p[0] === 'health') return { status: 200, json: { ok: true } };
      if (p[0] !== 'trees') throw new Fail(404, 'Not found.');
      if (p.length === 1 && method === 'POST') { brake(ip, 20); const { doc, me } = await newTree(body?.name); await store.create(doc); return { status: 200, json: { me, rev: 1, ...view(doc, doc.owner) } }; }
      const id = p[1];
      if (p.length === 3 && p[2] === 'rev' && method === 'GET') return { status: 200, json: { rev: (await load(id)).rev } };
      if (p.length === 2 && method === 'GET') { const { rev, doc } = await load(id); return { status: 200, json: { rev, ...view(doc, await who(doc, token)) } }; }
      if (p.length === 3 && p[2] === 'join' && method === 'POST') { const was = await load(id), me = await who(was.doc, token); if (me) return { status: 200, json: { me: token, rev: was.rev, ...view(was.doc, me) } }; const { out, doc, rev } = await change(id, async doc => (await who(doc, token)) ? token : join(doc)); return { status: 200, json: { me: out, rev, ...view(doc, await who(doc, out)) } }; }
      if (p.length === 3 && p[2] === 'act' && method === 'POST') { const { out, doc, rev } = await change(id, async doc => act(doc, await who(doc, token), String(body?.type), body)); if (out.notify && push && doc.push.length) await push(doc, out.id, origin).catch(e => console.error('push', e?.message)); return { status: 200, json: { result: { id: out.id, fresh: out.fresh }, rev, ...view(doc, await who(doc, token)) } }; }
      throw new Fail(404, 'Not found.');
    } catch (e) { if (e instanceof Fail) return { status: e.status, json: { error: e.message } }; console.error(e); return { status: 500, json: { error: 'Something went wrong on our side. Try again.' } }; }
  };
}
