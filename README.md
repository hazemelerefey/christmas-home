# Christmas home

A 3D Christmas home that opens in a phone browser. Families walk in together, put one gift each under the tree, light anonymous wishes, sit by the fire, talk, and go out into an open winter night.

- `src/` the app: Three.js, no framework. `src/scene` the house and the land, `src/people` characters, `src/live` the live connection, `src/ui` the screens.
- `api/` two functions: `index.js` for trees, gifts and wishes, `live.js` for the live connection.
- `server/` what the functions run on, plus a local server for testing (`npm run server`).
- `blender/` the scripts that model, light and render the house and the land into `public/a`.
- `test/` rules tests (`npm test`) and browser checks.

Trees are kept as private files in Vercel Blob. Live movement and voice go straight from phone to phone.
