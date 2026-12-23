<p align="center">
  <img src="assets/banner.svg" alt="Realistic Reflections: Design what the surface sees, not just what lights it" width="100%">
</p>

# Realistic Reflections

> Claude plans where each highlight falls on a glossy product and builds the cards, environment and floor that put it there, in Blender or Three.js.

[![Validate](https://github.com/cbevss/claude-realistic-reflections/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-realistic-reflections/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-realistic-reflections?sort=semver)](https://github.com/cbevss/claude-realistic-reflections/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

A black bottle, a phone screen or a chrome collar mostly shows its surroundings. This skill gives Claude the
method for designing those surroundings: trace the camera ray off the spot where a highlight should be, put a
card there, set its level against Fresnel reflectance, and measure the render.

![Bottle lit by an environment only, by a card rig in Cycles, and by the same rig in EEVEE](assets/previews/comparison.jpg)

One fictional bottle: studio environment only, planned card rig in Cycles, and the same rig in EEVEE where the
cards become area lights. The step in the lower third of the left strip in the Cycles panel is where the bottle
starts mirroring the floor instead of the card. Rendered by `scripts/blender_rig.py` with Blender 5.3.1 and
assembled by `scripts/contact_sheet.py`.

## What it does

- Computes the card for a highlight at a given screen position on a cylinder, or the card that fills a flat face.
- Builds strip, gradient and flag cards in Blender from a JSON preset, with ray visibility and floor light linking set.
- Generates a studio HDR environment and sweeps its rotation, with a contact sheet and highlight statistics.
- Calculates exact and Schlick Fresnel, conductor reflectance, screen contrast under reflections and roughness blur.
- Converts anisotropy and roughness between Blender, glTF or Three.js, and Filament.
- Bakes the same card rig to a Three.js environment and renders a planar floor with Fresnel, blur and fade.
- Records measured differences between Cycles, EEVEE and Three.js that change what a rig does.

## Use cases

- Hero stills and turntables of glossy packaging, cosmetics, drinks and electronics.
- A device commercial where the screen must stay readable while the body shines.
- A web product viewer that should match the offline render.
- Diagnosing "the black product looks flat", "the chrome looks fake" or "the reflections vanished in EEVEE".

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-realistic-reflections --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-realistic-reflections --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-realistic-reflections.git ~/.claude/skills/realistic-reflections
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-realistic-reflections.git "$HOME\.claude\skills\realistic-reflections"`. For a single project, clone into `.claude/skills/realistic-reflections` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/realistic-reflections`.

To update: `npx skills update realistic-reflections --global`. To remove: `npx skills remove realistic-reflections --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill when a request is about reflections or highlights on glossy things, or call it with
`/realistic-reflections` followed by the task.

```text
Put a thin highlight down the left side of this bottle at 70% of the way to the edge.
My black headphones render as a silhouette. Fix the reflections without brightening the whole scene.
Where do I need flags so the phone screen stays clean from this camera?
Sweep this HDRI around the product and show me the best three angles.
Match the brushed collar between the Blender render and the Three.js viewer.
Add a glossy floor under the product in Three.js that fades out, without it looking like a mirror.
The reflections are right in Cycles but disappear in EEVEE. Why?
```

## Example output

Two stripes were requested on a mirror cylinder, at -0.75 to -0.55 and 0.80 to 0.92 of the half-width.
`card_planner.py` placed the cards, Blender 5.3.1 rendered them, and `measure_stripe.py` read back
-0.7515 to -0.5477 and 0.7978 to 0.9215 (worst error 0.0023).

<img src="assets/previews/stripe-check.png" alt="Mirror cylinder showing the two planned highlight stripes" width="320">

A device with a glass screen, lit by an environment only and by `rig-device-screen.json`
(`blender_rig.py`, Blender 5.3.1 Cycles CPU):

![Device lit by environment only and by the card rig](assets/previews/device.jpg)

An eight-step rotation sweep of the generated studio environment (`blender_sweep.py` and
`sweep_report.py`, Blender 5.3.1 Cycles CPU):

![Contact sheet of the rotation sweep](assets/previews/sweep.jpg)

The bottle rig in Three.js, with `environmentRotation` stepped and the floor removed in the last frame
(`examples/intermediate/capture.mjs`, three 0.188.0, Chrome 159 headless):

![Five Three.js renders of the card rig](assets/previews/threejs.jpg)

## Compatibility

| Item | Status |
|---|---|
| Python scripts, Python 3.13 on Windows | Tested |
| Blender 5.3.1, Cycles CPU and EEVEE, Windows | Tested |
| Three.js 0.188.0 in headless Chrome 159 (SwiftShader) | Tested |
| Blender 4.x, GPU rendering, other browsers, Linux and macOS | Documented, not tested |
| Glass workflow, live-action plate matching | Conceptual |

Details and version notes: [references/compatibility.md](references/compatibility.md).

## Requirements

To use the guidance: nothing beyond Claude Code.

To run the scripts: Python 3.10 or newer; NumPy for `make_env.py`, `sweep_report.py` and
`measure_stripe.py`; Pillow for the last two and `contact_sheet.py`; Blender 5.3 for the Blender scripts;
Node.js 22 or newer, `npm install` in `examples/intermediate`, and Chrome for the Three.js example.

## Repository structure

```text
SKILL.md              working manual Claude loads
references/           fundamentals, workflows, Blender, Three.js, QC, troubleshooting, sources
scripts/              card planner, Fresnel, anisotropy, rig loader, environment generator,
                      Blender rig and sweep, sweep report, stripe measurement, contact sheet
templates/            rig presets and schema, studio environment, reflection brief
examples/             basic (measured stripe), intermediate (Three.js), advanced (Blender hero shots)
tests/                pytest suite
assets/previews/      output of the scripts above
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests check Fresnel values against ones measured in Cycles, the planner against ray tracing, the blur and
area-light formulas against renders, the HDR round trip, preset validation, and each command line. Two tests
render in Blender (need `blender` on PATH, or `BLENDER_CMD` naming a launcher): one checks the stripes to
1% of the half-width, one adds a rig to an existing scene. One more runs the Three.js probes (needs `npm install` in `examples/intermediate` and Chrome).
All three skip otherwise, as they do in CI, which runs the validator and the tests on Ubuntu.

Local run on Windows 11 with Python 3.13.14, Blender 5.3.1, Node.js 26, three 0.188.0 and Chrome 159: validator 0
errors and 0 warnings; 95 tests passed, none skipped. Without Blender and the example's `node_modules`, 92 pass
and 3 are skipped.

Not tested: Linux, macOS, Blender 4.x, GPU rendering and browsers other than Chrome.

## Troubleshooting

- **Cards do not show in EEVEE.** Screen tracing cannot see camera-hidden geometry. Use `--engine eevee`, which makes lights, or render in Cycles. A planar probe restores them on a flat floor or screen.
- **A black product stays black.** No card sits in a mirrored direction; adding world brightness elsewhere will not help. Plan with `card_planner.py`.
- **A highlight is soft or weak.** The card is smaller than the roughness blur; check `card_planner.py blur`.
- **A Blender command succeeds although the script failed.** Pass `--python-exit-code 1`.

More in [references/troubleshooting.md](references/troubleshooting.md).

## FAQ

**Why not just use an HDRI?** It is a good base, but you cannot ask it for a line at a given place. Sweep it, then add cards for what must be exact.

**Does the planner work on arbitrary shapes?** It solves vertical cylinders and flat faces exactly. For other shapes it gives a starting point from the local radius or facet; verify by rendering.

**Can I use my own scene?** `blender_rig.py --blend scene.blend` adds the cards and keeps the scene's resolution and samples. Edit the preset's target and distances to match; `--keep-camera` plans for the scene's own camera.

**Is the floor fade physically accurate?** No. It is labelled art direction; remove it for technical visualisation.

## Known limitations

- Presets assume the camera on the -Y side; stripe placement needs it straight in front of the target.
- `stripe` treats the camera as level with the product; a high camera shifts heights on the card.
- The EEVEE path drops flags, gradients and feathering, and EEVEE ignores anisotropy.
- The Three.js loader places cards by azimuth only, not by `stripe` or `face`, and the environment has no parallax or occlusion.
- The brushed collar renders darker in Three.js than in Cycles even with converted values.
- The demo products are simple procedural shapes.

## Related skills

- [photorealistic-materials](https://github.com/cbevss/claude-photorealistic-materials): the material values themselves.
- [cinematic-lighting](https://github.com/cbevss/claude-cinematic-lighting): ratios, mood and light on matte surfaces.
- [product-visualisation](https://github.com/cbevss/claude-product-visualisation): model import, framing and turntables.
- [blender-cycles-rendering](https://github.com/cbevss/claude-blender-cycles-rendering): samples, denoising and fireflies.
- [shader-development](https://github.com/cbevss/claude-shader-development): writing shaders.

The collection hub is [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

Corrections and measured reports are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE). No third-party assets are bundled; the environment and products are generated by the scripts.
