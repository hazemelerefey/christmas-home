// Models, pictures and sounds keep their names, so their address carries a version and phones never mix old and new files.
const V = import.meta.env.VITE_ASSETS; export const asset = n => import.meta.env.BASE_URL + 'a/' + n + (V ? '?v=' + V : '');
