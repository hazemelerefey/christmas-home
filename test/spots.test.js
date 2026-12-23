import test from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync } from 'fs';
// the row maths is pulled out of the scene file so it can run without a browser
const src = readFileSync(new URL('../src/scene/pile.js', import.meta.url), 'utf8'), a = src.indexOf('const T = ['), b = src.indexOf('export const SPOTS'); const S = new Function(src.slice(a, b) + 'return S;')();
const seats = readFileSync(new URL('../src/scene/seats.js', import.meta.url), 'utf8'); const R = JSON.parse(seats.match(/RUG = (\{[^}]*\})/)[1].replace(/(\w+):/g, '"$1":').replace(/: (-?)\./g, ': $10.'));
test('gift places: enough, apart, inside the room, off the rug and away from the hearth', () => {
  assert.ok(S.length >= 30, 'places ' + S.length); for (let i = 0; i < S.length; i++) { const [x, z] = S[i]; assert.ok(x > -2.7 && x < 3, 'x ' + x); assert.ok(z > -2.6 && z < 2.6); assert.ok(!(x > R.x0 - .18 && z > R.z0 && z < R.z1), 'on rug ' + S[i]); assert.ok(!(x > -.35 && z < -1.2), 'hearth ' + S[i]); assert.ok(!(z > 2.75 && x < -1.1), 'shelf'); for (let j = 0; j < i; j++) assert.ok(Math.hypot(x - S[j][0], z - S[j][1]) > .40, `too close ${S[i]} ${S[j]}`); }
});
