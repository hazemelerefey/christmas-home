// Everything the two endpoints share: where trees are kept, and the live room.
import { get, put, BlobPreconditionFailedError } from '@vercel/blob'; import { getCache } from '@vercel/functions'; import * as webpush from 'web-push';
import { blobStore } from './blobstore.js'; import { alertKeys } from './keys.js';
let c; export const cache = () => c ??= getCache(); export const store = blobStore({ get, put, Conflict: BlobPreconditionFailedError, cache: { get: k => cache().get(k), set: (k, v, o) => cache().set(k, v, o) } });
const P = 'settings/alerts.json', O = { access: 'private', contentType: 'application/json', addRandomSuffix: false };
export const keys = alertKeys({ read: async () => { const r = await get(P, { access: 'private', useCache: false }); if (!r || r.statusCode !== 200) return null; return JSON.parse(await new Response(r.stream).text()); }, create: k => put(P, JSON.stringify(k), { ...O, allowOverwrite: false }), make: () => webpush.generateVAPIDKeys() });
