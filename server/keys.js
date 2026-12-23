// The key pair for phone alerts is made on the server the first time it is needed and kept in the private store. Nobody has to copy a secret.
export function alertKeys({ read, create, make }) {
  let k; return async () => { if (k) return k; k = await read().catch(() => null); if (k) return k; const n = make(); if (await create(n).then(() => 1, () => 0)) return k = n; return k = await read(); };
}
