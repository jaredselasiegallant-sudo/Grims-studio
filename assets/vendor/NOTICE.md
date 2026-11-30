# Vendor notices

- `three.module.min.js` — three.js r160, MIT Licence.
  Copyright © 2010-2023 three.js authors. Full text: `LICENSE-three.txt`.
- `loaders/GLTFLoader.js` — part of three.js, MIT Licence. Same licence text.
- `utils/BufferGeometryUtils.js` — part of three.js, MIT Licence. Same licence
  text. It is a required import of `GLTFLoader.js`; vendoring it prevents a
  runtime 404 when the loader is imported from a subdirectory.

All three files are served locally. There is no CDN request at runtime.
