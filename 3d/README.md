# 3D jewellery models

Each collection gets a 3D piece modelled in Blender with Python (reproducible, adjustable).

- `lib/common.py` — shared helpers: smooth wires, round-brilliant diamond (cut by real facet planes), voxel "casting" fuse, Draco GLB export.
- `models/<collection>.py` — one script per collection. Build:
  `D:/Tools/Blender/blender.exe -b --factory-startup --python 3d/models/rings.py -- --out 3d/out/rings.glb --voxel 0.028 --tris 150000`
- `out/` — built GLB files (Draco compressed, ~350 KB each).
- `review/` — private review page, dev server only (`npx vite`, then open `/3d/review/?model=rings`). Not part of the site build.
- Look (gold, ray-traced diamond, studio light) lives in `src/jewel-viewer.js`, shared by the review page and, after approval, the home page.

Materials are named `Gold` and `Diamond` in Blender; the web viewer swaps in its own tuned materials by name.
