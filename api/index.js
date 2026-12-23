// The data endpoint. Everything under /api except /api/live lands here.
import * as webpush from 'web-push'; import { makeApp } from '../server/app.js'; import { makePush } from '../server/push.js'; import { store, keys } from '../server/live.js';
const E = process.env, home = 'https://' + (E.VERCEL_PROJECT_PRODUCTION_URL || 'localhost'); let app;
const push = async (...a) => makePush(webpush, { ...(await keys()), subject: home })(...a);
const out = (status, json) => Response.json(json, { status, headers: { 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' } });
export default { async fetch(req) {
  const u = new URL(req.url), path = u.searchParams.get('p') != null ? '/api/' + u.searchParams.get('p') : u.pathname; let body = {};
  if (req.method === 'POST') { const o = req.headers.get('origin'); if (o && new URL(o).host !== (req.headers.get('x-forwarded-host') || req.headers.get('host'))) return out(403, { error: 'Not allowed from another site.' }); const s = await req.text(); if (s.length > 20000) return out(413, { error: 'That is too large.' }); try { body = s ? JSON.parse(s) : {}; } catch { return out(400, { error: 'Something went wrong. Try again.' }); } } else if (req.method !== 'GET') return out(405, { error: 'Not found.' });
  if (path === '/api/alerts') return out(200, { key: (await keys()).publicKey });
  const r = await (app ??= makeApp(store, { push }))({ method: req.method, path, token: (req.headers.get('authorization') || '').replace(/^Bearer /, ''), body, ip: (req.headers.get('x-real-ip') || req.headers.get('x-forwarded-for') || '').split(',')[0].trim(), origin: 'https://' + (E.VERCEL_PROJECT_PRODUCTION_URL || u.host) }); return out(r.status, r.json);
} };
