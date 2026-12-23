// The live endpoint: one small connection per person. Movement and voice go from phone to phone.
import http from 'http'; import { WebSocketServer } from 'ws'; import { makeHub } from '../server/hub.js'; import { cache, store } from '../server/live.js';
const bus = { get: k => cache().get(k), set: (k, v, s) => cache().set(k, v, { ttl: s }) }, hub = makeHub({ bus, load: async id => { const r = /^[a-z0-9]{6,12}$/.test(id) ? await store.read(id, false) : null; if (!r) throw new Error('gone'); return r.doc; } });
const same = q => { const o = q.headers.origin; try { return !o || new URL(o).host === (q.headers['x-forwarded-host'] || q.headers.host); } catch { return false; } };
const server = http.createServer((q, r) => { r.writeHead(426, { 'content-type': 'text/plain' }).end('This address is for live connections.'); }), wss = new WebSocketServer({ server, maxPayload: 32768, verifyClient: ({ req }) => same(req) }); wss.on('connection', ws => hub.connect(ws)); export default server;
