// Private file storage: each tree is one private JSON file. Writes only succeed if nobody changed the file in between.
// Reads that only refresh the screen come from a shared cache, so an open phone costs almost nothing.
export function blobStore({ get, put, Conflict, cache, ttl = 600 }) {
  const path = id => `trees/${id}.json`, key = id => 'tree:' + id; const opt = { access: 'private', contentType: 'application/json', addRandomSuffix: false, cacheControlMaxAge: 60 };
  const keep = async (id, v) => { if (!cache) return; try { const c = await cache.get(key(id)); if (!c || c.rev <= v.rev) await cache.set(key(id), v, { ttl }); } catch { /* the cache is only a shortcut */ } };
  return {
    async read(id, fresh) {
      if (!fresh && cache) { const c = await Promise.resolve(cache.get(key(id))).catch(() => null); if (c) return c; }
      const r = await get(path(id), { access: 'private', useCache: false }); if (!r || r.statusCode !== 200) return null; const f = JSON.parse(await new Response(r.stream).text()), v = { rev: f.rev, doc: f.doc, tag: r.blob.etag }; if (!fresh) await keep(id, v); return v;
    },
    async create(doc) { const r = await put(path(doc.id), JSON.stringify({ rev: 1, doc }), { ...opt, allowOverwrite: false }); await keep(doc.id, { rev: 1, doc, tag: r.etag }); },
    async write(id, { rev, doc, tag }) { try { const r = await put(path(id), JSON.stringify({ rev, doc }), { ...opt, allowOverwrite: true, ifMatch: tag }); await keep(id, { rev, doc, tag: r.etag }); return true; } catch (e) { if (e instanceof Conflict) return false; throw e; } }
  };
}
