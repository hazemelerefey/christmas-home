// Postgres storage. q(sql, params) -> rows
const SCHEMA = 'create table if not exists trees (id text primary key, rev integer not null default 1, doc jsonb not null, created_at timestamptz not null default now(), updated_at timestamptz not null default now())';
export function pgStore(q) {
  let ready; const init = () => ready ??= q(SCHEMA).catch(e => { ready = null; throw e; });
  return {
    async read(id) { await init(); const r = await q('select rev, doc from trees where id=$1', [id]); return r.length ? { rev: r[0].rev, doc: typeof r[0].doc === 'string' ? JSON.parse(r[0].doc) : r[0].doc } : null; },
    async create(doc) { await init(); await q('insert into trees(id, doc) values($1, $2::jsonb)', [doc.id, JSON.stringify(doc)]); },
    async write(id, { rev, doc }) { return !!(await q('update trees set doc=$1::jsonb, rev=$4, updated_at=now() where id=$2 and rev=$3 returning rev', [JSON.stringify(doc), id, rev - 1, rev])).length; }
  };
}
