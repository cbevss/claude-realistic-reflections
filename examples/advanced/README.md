# Advanced: hero shots, and what each approach gets wrong

Two fictional products, three ways of giving them something to reflect:

1. An HDRI-style studio environment only (generated from `templates/env-studio.json`).
2. A planned card rig (`rig-hero-gloss.json` for the bottle, `rig-device-screen.json` for the device) with
   a fading gloss floor, in Cycles.
3. The same bottle rig in EEVEE, where cards become area lights.

It combines negative fill, graded cards, a card planned on the flat face of a screen, a floor the product can mirror,
anisotropic metal and an environment rotation sweep.

Run from the repository root:

```bash
python examples/advanced/run.py --out out
```

It needs `blender` on PATH, or `BLENDER_CMD` naming a launcher command, and works from any shell. The script
generates `studio.hdr`, renders the five heroes, sweeps the environment in eight steps and assembles the sheets.
One of its renders, as a command of its own:

```bash
blender -b -t 4 --python-exit-code 1 --python scripts/blender_rig.py -- --preset templates/rig-hero-gloss.json --subject bottle --floor fade --width 720 --height 900 --samples 64 --render out/bottle_rig.png
```

Expected: `compare.jpg`, `device.jpg` and `sweep.jpg`, matching `comparison.jpg`, `device.jpg` and `sweep.jpg` in
`assets/previews/`. To use the rig on a real product, replace `--subject` with
`--blend yourfile.blend` and edit the preset's distances and sizes.

Status: Tested with Blender 5.3.1 (Cycles CPU and EEVEE) on Windows. `sweep-metrics.json` holds the
measured sweep statistics.
