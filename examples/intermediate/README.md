# Intermediate: card studio and glossy floor in Three.js

A product viewer lit only by a reflection-card rig, with a planar floor reflection.

- `studio.mjs` turns the cards of `templates/rig-hero-gloss.json` into a scene and bakes it with
  `PMREMGenerator.fromScene`, so Blender and the web use the same rig. The flag is a black plane.
- `floor.mjs` is a `Reflector` with a shader that adds Fresnel, distance blur and fade.
- `product.mjs` is a fictional bottle; the brushed collar's anisotropy was converted from Blender values.
- `probes.mjs` renders known-answer cases that pin down rotation direction, Fresnel and `Reflector` colour.

```bash
cd examples/intermediate
npm install
node capture.mjs
```

Needs Chrome (or `--channel msedge`). It renders with SwiftShader by default; `--gpu` uses the hardware.
Expected in `out/`: `hero.png`, `no-floor.png`, four `rotation_*.png` frames and `report.json`. In the
report, `mirrorCentre` is about 188, `dielectricCentre` about 56, `columnAt40` about 0.34.

Status: Tested with three 0.188.0, playwright-core 1.66.1, Node.js 26, Chrome 159 headless on Windows.
`--gpu` and `--channel msedge` are documented, not tested. `assets/previews/threejs.jpg` was made from the
captured frames with `scripts/contact_sheet.py`.

The floor's `boost` of 2 is art direction: a physical dielectric floor at this camera height would be half
as bright.
