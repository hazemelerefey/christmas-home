// The rules of a tree family, shared by the server and the offline preview.
// One tree is one document; every change goes through act(), so the privacy rules live in a single place.
import { cleanDesign, giftTitle } from './giftOptions.js';
import { DESIGNS } from './designs.js';
export const LIMITS = { members: 400, gifts: 200, wishes: 400, wishesEach: 3, name: 30, comment: 240, wish: 160, tree: 32, notes: 200 };
export const WISH_COLORS = ['#ffd58a', '#ff8f6a', '#ff7fa8', '#c79bff', '#8ecbff', '#7fe3c4', '#ffffff', '#ffe34d'];
export class Fail extends Error { constructor(status, msg) { super(msg); this.status = status; } }
const enc = new TextEncoder();
export const uid = (n = 12) => { const a = 'abcdefghjkmnpqrstuvwxyz23456789', b = crypto.getRandomValues(new Uint8Array(n)); return [...b].map(x => a[x % a.length]).join(''); };
export const hash = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');
const text = (v, max) => { if (typeof v !== 'string') return ''; return [...v.normalize('NFC').replace(/[\u0000-\u0008\u000b-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, '').replace(/\n{3,}/g, '\n\n').trim()].slice(0, max).join(''); };
const score = g => { const v = Object.values(g.stars || {}), n = v.length, s = v.reduce((a, b) => a + b, 0); return { n, avg: n ? s / n : 0, rank: n ? (3.4 * 2 + s) / (2 + n) : 0 }; };
export async function newTree(name) { const key = uid(24), id = uid(8), owner = uid(10); const doc = { id, name: text(name, LIMITS.tree) || 'Our tree', design: 'hearth', at: Date.now(), owner, members: { [owner]: { h: await hash(key), at: Date.now() } }, gifts: [], wishes: [], notes: [], push: [] }; return { doc, me: owner + '.' + key }; }
export async function who(doc, token) { if (typeof token !== 'string') return null; const [id, key] = token.split('.'); const m = Object.hasOwn(doc.members, id || '') ? doc.members[id] : null; return m && key && m.h === await hash(key) ? id : null; }
export function ranked(doc) { return doc.gifts.map(g => ({ g, s: score(g) })).sort((a, b) => b.s.rank - a.s.rank || b.s.n - a.s.n || a.g.at - b.g.at); }
export function view(doc, me) { // what one person is allowed to see
  const own = me === doc.owner, R = ranked(doc); let r = 0; const pos = new Map(R.map(x => [x.g.id, x.s.n ? ++r : 0]));
  return { tree: { id: doc.id, name: doc.name, design: doc.design, cushions: doc.cushions || 2, owner: own, family: Object.keys(doc.members).length }, joined: !!me,
    gifts: doc.gifts.map(g => { const s = score(g), mine = g.by === me; return { id: g.id, design: g.design, title: giftTitle(g.design), at: g.at, slot: g.slot, avg: Math.round(s.avg * 10) / 10, votes: s.n, rank: pos.get(g.id), mine, owners: g.by === doc.owner, my: me ? g.stars?.[me] || 0 : 0, ...(own || mine ? { name: g.name, comment: g.comment } : {}) }; }),
    wishes: doc.wishes.map(w => ({ id: w.id, x: w.x, y: w.y, z: w.z, color: w.color, shape: w.shape, text: w.text, at: w.at, mine: !!me && w.by === me })),
    ...(own ? { notes: doc.notes.slice(-60).reverse(), unread: doc.notes.filter(n => !n.read).length } : {}) };
}
const num = (v, a, b) => { v = +v; if (!Number.isFinite(v)) throw new Fail(400, 'That position is not on the tree.'); return Math.round(Math.min(b, Math.max(a, v)) * 1000) / 1000; };
const note = (doc, kind, gift, now) => { doc.notes.push({ id: uid(8), kind, gift, at: now, read: false }); if (doc.notes.length > LIMITS.notes) doc.notes.splice(0, doc.notes.length - LIMITS.notes); };
export async function join(doc) { if (Object.keys(doc.members).length >= LIMITS.members) throw new Fail(403, 'This tree family is full.'); const id = uid(10), key = uid(24); doc.members[id] = { h: await hash(key), at: Date.now() }; return id + '.' + key; }
export function act(doc, me, type, p = {}, now = Date.now()) {
  if (!me) throw new Fail(401, 'Open the tree link again to join this family.'); const own = me === doc.owner, need = () => { if (!own) throw new Fail(403, 'Only the owner of this tree can do that.'); };
  switch (type) {
    case 'gift': { const name = text(p.name, LIMITS.name), comment = text(p.comment, LIMITS.comment); if (!name) throw new Fail(400, 'Add your name so the owner knows who the gift is from.'); if (!comment) throw new Fail(400, 'Write a few words for the new year.'); let g = doc.gifts.find(x => x.by === me); const design = cleanDesign(p.design);
      if (g) { g.design = design; g.name = name; g.comment = comment; g.edited = now; return { id: g.id, fresh: false }; } if (doc.gifts.length >= LIMITS.gifts) throw new Fail(403, 'There is no more room under this tree.'); const used = new Set(doc.gifts.map(x => x.slot)); let slot = 0; while (used.has(slot)) slot++; g = { id: uid(8), by: me, design, name, comment, at: now, slot, stars: {} }; doc.gifts.push(g); if (!own) note(doc, 'gift', g.id, now); return { id: g.id, fresh: true, notify: !own }; }
    case 'ungift': { const i = doc.gifts.findIndex(x => x.id === p.id && (x.by === me || own)); if (i < 0) throw new Fail(404, 'That gift is no longer here.'); doc.gifts.splice(i, 1); doc.notes = doc.notes.filter(n => n.gift !== p.id); return {}; }
    case 'rate': { const g = doc.gifts.find(x => x.id === p.id); if (!g) throw new Fail(404, 'That gift is no longer here.'); if (g.by === me) throw new Fail(400, 'You can’t rate your own gift.'); const s = Math.round(+p.stars); if (!(s >= 1 && s <= 5)) throw new Fail(400, 'Choose one to five stars.'); (g.stars ??= {})[me] = s; return {}; }
    case 'wish': { const t = text(p.text, LIMITS.wish); if (!t) throw new Fail(400, 'Write your wish first.'); if (doc.wishes.filter(w => w.by === me).length >= LIMITS.wishesEach) throw new Fail(403, `You have hung your ${LIMITS.wishesEach} lights. Take one down to hang another.`); if (doc.wishes.length >= LIMITS.wishes) throw new Fail(403, 'Every branch is lit. There is no room for another light.'); const w = { id: uid(8), by: me, x: num(p.x, -1.2, 1.2), y: num(p.y, .1, 2.8), z: num(p.z, -1.2, 1.2), color: WISH_COLORS.includes(p.color) ? p.color : WISH_COLORS[0], shape: Math.min(4, Math.max(0, Math.round(+p.shape) || 0)), text: t, at: now }; doc.wishes.push(w); return { id: w.id }; }
    case 'unwish': { const i = doc.wishes.findIndex(x => x.id === p.id && (x.by === me || own)); if (i < 0) throw new Fail(404, 'That light is no longer here.'); doc.wishes.splice(i, 1); return {}; }
    case 'design': need(); if (!DESIGNS.some(d => d.id === p.design)) throw new Fail(400, 'Pick a tree from the list.'); doc.design = p.design; return {};
    case 'rename': { need(); const t = text(p.name, LIMITS.tree); if (!t) throw new Fail(400, 'Give your tree a name.'); doc.name = t; return {}; }
    case 'cushions': { const n = Math.round(+p.n); if (!(n >= 2 && n <= 5)) throw new Fail(400, 'There is room for two to five cushions.'); doc.cushions = n; return {}; }
    case 'read': need(); doc.notes.forEach(n => n.read = true); return {};
    case 'push': { need(); const s = p.sub; if (!s || typeof s.endpoint !== 'string' || !/^https:\/\/([a-z0-9-]+\.)*(googleapis\.com|push\.apple\.com|notify\.windows\.com|push\.services\.mozilla\.com)\//.test(s.endpoint) || s.endpoint.length > 800 || !s.keys?.p256dh || !s.keys?.auth) throw new Fail(400, 'This phone did not allow notifications.'); doc.push = [...doc.push.filter(x => x.endpoint !== s.endpoint), { endpoint: s.endpoint, keys: { p256dh: String(s.keys.p256dh).slice(0, 200), auth: String(s.keys.auth).slice(0, 100) } }].slice(-5); return {}; }
    default: throw new Fail(404, 'Unknown action.');
  }
}
