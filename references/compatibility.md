# Compatibility

Status words: `Tested` (run for this repository), `Documented, not tested`, `Conceptual`.

| Item | Version | Status |
|---|---|---|
| Maths scripts (`fresnel.py`, `card_planner.py`, `anisotropy.py`, `rig.py`) | Python 3.13.14, Windows 11 | Tested |
| `make_env.py`, `sweep_report.py`, `measure_stripe.py` | NumPy 2.5.5, Pillow 13.0.0 | Tested |
| Python 3.10 to 3.12 | | Documented, not tested |
| `blender_rig.py`, `blender_sweep.py`, Cycles CPU | Blender 5.3.1, Windows | Tested |
| EEVEE path (`--engine eevee`) and the EEVEE observations in `blender.md` | Blender 5.3.1, background mode, Windows GPU | Tested |
| Blender 4.2 LTS and other 4.x | | Documented, not tested (see below) |
| Blender GPU rendering | | Documented, not tested |
| Three.js example | three 0.188.0, playwright-core 1.66.1, Node.js 26, Chrome 159 headless SwiftShader | Tested |
| Edge, Firefox, Safari, hardware GPU capture (`--gpu`), `WebGPURenderer` | | Documented, not tested |
| Linux and macOS for Blender and browser parts | | Documented, not tested |
| Live-action plate matching, polariser advice, glass workflow, brushed-metal aiming | | Conceptual |

## Blender 4.x notes

Not run here. Points to check before relying on these scripts in an older release:

- EEVEE's engine identifier was `BLENDER_EEVEE_NEXT` in 4.2 to 4.5 and is `BLENDER_EEVEE` in 5.x;
  `rr_bpy.set_engine` and `rr_bpy.override_settings` use the 5.x name, so `--engine eevee` will need changing on 4.x.
- Light linking appeared in Cycles 4.0; EEVEE support came later.
- `material.use_nodes` and `world.use_nodes` are deprecated in 5.x and print warnings in some contexts.

## Three.js

The example pins r188. Below r180 use `RGBELoader` for HDR files; below r187 PMREMs use a different
internal layout with slightly different filtering; below r184 environment rotation signs differ.
