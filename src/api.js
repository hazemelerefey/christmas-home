// Two ways to reach a tree: the real server, or an offline preview that runs the same rules in the browser.
import { act, join, newTree, view, who, Fail } from './data/logic.js'; import { localStorageGet as get, localStorageSet as set } from './audio.js'; import { surprise } from './data/giftOptions.js';
export const PREVIEW = import.meta.env.VITE_PREVIEW === '1' || (import.meta.env.DEV && new URLSearchParams(location.search).has('preview'));
class Remote {
  constructor() { this.base = '/api/trees'; }
  async call(method, path, body, me) { let r; try { r = await fetch(this.base + path, { method, headers: { 'content-type': 'application/json', ...(me ? { authorization: 'Bearer ' + me } : {}) }, body: body ? JSON.stringify(body) : undefined }); } catch { throw new Error('You seem to be offline. Check your connection and try again.'); } const j = await r.json().catch(() => ({})); if (!r.ok) { const e = new Error(j.error || 'Something went wrong. Try again.'); e.status = r.status; throw e; } return j; }
  live() { return location.origin.replace(/^http/, 'ws') + '/api/live'; } create(name) { return this.call('POST', '', { name }); } get(id, me) { return this.call('GET', '/' + id, null, me); } join(id, me) { return this.call('POST', `/${id}/join`, {}, me); } act(id, me, type, p) { return this.call('POST', `/${id}/act`, { type, ...p }, me); } rev(id) { return this.call('GET', `/${id}/rev`); }
}
class Local {
  key(id) { return 'doc.' + id; } load(id) { const s = get(this.key(id)); if (!s) throw new Error('We couldn’t find that tree. Check the link.'); const d = JSON.parse(s); if (d.clean !== 2) { d.clean = 2; d.gifts = d.gifts.filter(g => g.by === d.owner); d.wishes = d.wishes.filter(w => w.by === d.owner); d.notes = []; set(this.key(id), JSON.stringify(d)); } return d; } save(d) { set(this.key(d.id), JSON.stringify(d)); this.r = (this.r || 1) + 1; return this.r; }
  async create(name) { const { doc, me } = await newTree(name); doc.clean = 2; this.save(doc); return { me, rev: 1, ...view(doc, doc.owner) }; }
  async get(id, me) { const d = this.load(id); return { rev: this.r || 1, ...view(d, await who(d, me)) }; } async join(id, me) { const d = this.load(id); if (!await who(d, me)) { me = await join(d); this.save(d); } return { me, rev: this.r || 1, ...view(d, await who(d, me)) }; }
  async act(id, me, type, p) { const d = this.load(id); const out = act(d, await who(d, me), type, p); const rev = this.save(d); return { result: out, rev, ...view(d, await who(d, me)) }; } async rev() { return { rev: this.r || 1 }; }
}
export const LIVE = 'https://our-christmas-home.vercel.app'; // where real people meet
export const api = PREVIEW ? new Local() : new Remote();
export const trees = { all() { try { return JSON.parse(get('trees') || '[]'); } catch { return []; } }, me(id) { return this.all().find(t => t.id === id)?.me; }, put(id, me, name, owner) { const l = this.all().filter(t => t.id !== id); l.unshift({ id, me, name, owner }); set('trees', JSON.stringify(l.slice(0, 20))); } };
export { surprise };
