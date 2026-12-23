---
name: realistic-reflections
description: "Designs reflections on glossy products: light cards, strip lights, gradients, flags, HDRI rotation, Fresnel, anisotropy, floor and screen reflections in Blender and Three.js. Use for flat, black, noisy or misplaced highlights, a washed-out screen, or a chrome or glass product that looks fake. Not for material recipes (photorealistic-materials), lighting mood (cinematic-lighting) or sampling (blender-cycles-rendering)."
license: MIT
compatibility: "Python 3.10+ (maths scripts use the standard library; images need NumPy and Pillow). Blender 5.3 for the Blender scripts. Node.js 22+, three 0.188.0, playwright-core and Chrome for the Three.js example."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: rendering
---

# Realistic Reflections

A glossy surface has almost no appearance of its own: it shows its surroundings, weighted by Fresnel and
blurred by roughness. So **design what the surface sees**. Decide where each highlight and each dark area
should sit on the product in frame, trace the camera ray off that spot, and put a card (or nothing) there.
Adding brightness to a lamp does not move a reflection; moving what is in the mirrored direction does.

## Settle first

- Which camera and lens. Reflections are view dependent: lock the camera before placing cards, and re-check after any camera move.
- Material class per part: black gloss, white gloss, polished metal, brushed metal, clear glass, screen.
- Renderer: Cycles, EEVEE, or Three.js. They reflect differently (see the table below).
- Background and floor: dark field or light field, and whether a floor reflection is wanted.
- What must stay readable: screen UI, printed logo, label text. Reflections may not cross them.
- A reference of the look, if the client has one: count its highlights and note where each sits.

## Choose the approach

| Need | Use | Avoid |
|---|---|---|
| A highlight at an exact place on a curved product | Planned emissive card (`scripts/card_planner.py stripe`) | Nudging lamps by eye |
| Fill or clear a flat face (screen, lid, glass) | `card_planner.py face`, then fill, part-fill or keep that quad empty | A card placed "above and to the left" |
| Soft, believable falloff across a surface | Gradient card (ramp on the card) | One huge uniform softbox |
| A dark edge that separates the product | Flag (black card) in the mirrored direction | Lowering the whole environment |
| Card must show in reflections but not light matte parts | Camera-hidden mesh with `visible_diffuse` off | Area light at low power |
| Real-location plausibility | HDRI, rotation chosen from a sweep, plus 1 or 2 cards on top | HDRI alone for a hero close-up |
| Blender final | Cycles | EEVEE with camera-hidden cards (they vanish from curved surfaces) |
| Real-time or web | Card studio baked with `PMREMGenerator.fromScene`, `Reflector` floor | `scene.environment` alone for a floor mirror |

## Workflow

1. **Lock the camera.** Exit check: final lens, position and aspect are set; nothing later moves them without redoing step 3.
2. **Read the surface.** For each part note roughness and compute the blur width: `card_planner.py blur`. Exit check: every intended hard-edged highlight sits on a part with blur below about a third of the card's angular width.
3. **Draw the highlight map.** On a frame of the product, mark each highlight and each negative area as screen positions. Three to five is usual. Exit check: each mark has a purpose (edge, form, material, separation) and none crosses a label or UI.
4. **Start from black.** World black for reflections, no lights. Exit check: the render shows only emissive parts.
5. **Add one card at a time**, biggest form first (broad side strip), then the thin opposite edge, then top, then flags. Solo each card and render small. Exit check: each card's reflection lands within 2% of the half-width of its mark (`scripts/measure_stripe.py` for cylinders, overlay for others).
6. **Set levels in linear radiance.** A mirror shows the card's radiance times the material's reflectance, so radiance = wanted pixel level / reflectance at that spot. On a cylinder the incidence at screen position s is about asin(s): read it from `fresnel.py table`. At s = 0.82 (55 degrees) black gloss returns 7%, so a radiance-14 rim already sits at 1.0. Black gloss returns 4% head-on, so it needs cards of radiance 4 to 20; polished metal returns most of it, so 0.5 to 3. Exit check: under 0.5% of product pixels clipped, unless a specular pin is intended.
7. **Add the floor** and decide its strength from camera height (table in `references/fundamentals.md`). Exit check: the floor reflection is weaker than the product and does not compete with it.
8. **Check motion.** If product or camera move, render first, middle and last frames. Exit check: no highlight jumps, pops off or crosses a label.

## Rules and reasons

- **Card azimuth is twice the surface angle.** On a distant-viewed cylinder, a card at azimuth t appears at sin(t/2) of the half-width: a card at 90 degrees shows at 71%, not at the edge. Edges need cards behind the product (90% needs about 122 degrees at 0.8 m).
- **Dielectric reflectance is low until grazing** (4% at 0 degrees, 8.9% at 60, 39% at 80). Rim lines on black plastic come almost free; a front-facing panel needs a bright card.
- **A card must be larger than the blur.** A GGX surface widens reflections by about 1.5 degrees at roughness 0.1, 13 at 0.3 and 37 at 0.5. Above 0.4, small cards only add noise-like wash: use bigger, softer ones.
- **Emissive card level is radiance; an area light's is not its power.** A mirror reads P / (pi A) from a Blender area light, and lowering `spread` to 90 multiplies that by 4.66, to 60 by 10.7.
- **Blender hides lights from the camera by default** (`visible_camera` False on lights in 5.3.1); mesh cards are visible until you turn it off.
- **Mesh cards also light the scene.** Turn `visible_diffuse` off for reflection-only cards, and `visible_shadow` off so they do not block real lights.
- **The floor is part of what the product sees.** Below a certain height the mirrored ray hits the floor before the card (`floor_limit_z` in the planner), so highlights stop there. Lower the camera, or let the floor reflect the cards; exclude them by light linking only if bars show on the floor.
- **The world has two jobs.** Split it with Light Path `Is Camera Ray`: what reflections see is not what the camera sees behind the product. Clear glass refracts the reflection side, so give glass a real backdrop mesh.
- **Anisotropy numbers do not transfer.** Convert with `scripts/anisotropy.py`. EEVEE 5.3.1 ignores anisotropy altogether.
- **Rotation signs differ.** Blender's world Mapping Z +t turns the environment so that content moves to camera azimuth a - t; Three.js `environmentRotation.y` +t moves it to a + t.
- **Screens:** a bonded cover glass adds 4% of whatever it mirrors to the UI. A radiance-4 card over black UI (0.005) drops contrast from 160:1 to under 6:1.

## Failure, cause, fix

| Symptom | Cause | Fix |
|---|---|---|
| Black product renders as a silhouette | Nothing bright in any mirrored direction | Plan cards; raise radiance, not roughness |
| Highlight will not move when the light is raised in power | Position, not power, sets placement | Move the card (`card_planner.py`) |
| Highlight is a blurry smear | Card smaller than the roughness blur, or too far | Enlarge or move closer; check `blur` |
| Card visible in frame | `visible_camera` on | Turn it off (Cycles) |
| Cards vanish in EEVEE | Screen tracing cannot see hidden or off-screen geometry | Area lights (`--engine eevee`) or Cycles; for a flat floor or screen, a planar probe does see hidden cards |
| Dim light reflects in Cycles but not EEVEE | Influence cut off by Light Threshold | Custom Distance on the light |
| Planar probe leaves the floor black or empty | Probe on the surface, or raised by less than its Clipping Offset | Raise it above the floor by more than `clip_start` (5 mm works at 0.001) |
| Three.js `Reflector` looks dim or doubled | Its colour is overlay-blended | Linear (0.5, 0.5, 0.5) is neutral |
| Firefly speckle on glossy parts | Tiny very bright sources | Larger, dimmer cards; then see blender-cycles-rendering |
| Highlight flickers on a turntable | Thin card against a fine bevel | Widen card or bevel; feather edges |
| Looks like CG | Uniform hard rectangles, no gradient, no dark | Graded cards, one flag, feathered edges |

## Acceptance criteria

- Every highlight is intentional, named in the rig, and within 2% of its planned position.
- No reflection crosses a logo, label or UI text; screen contrast with reflections stays above 7:1 for text that must read.
- Clipped product pixels under 0.5% (pins excepted); at least one controlled dark area on every glossy form.
- Silhouette separates from the background along its full height (rim or tonal difference).
- No card, light or probe visible in frame; same result on a second render with the same seed.

## Scripts

```bash
python "${CLAUDE_SKILL_DIR}/scripts/fresnel.py" table --ior 1.5
python "${CLAUDE_SKILL_DIR}/scripts/card_planner.py" stripe --radius 0.04 --camera-distance 0.8 --from -0.75 --to -0.55 --card-distance 0.6
python "${CLAUDE_SKILL_DIR}/scripts/card_planner.py" face --centre 0,0,0.1 --normal 0,-1,0 --width 0.07 --height 0.15 --camera 0.3,-0.8,0.2 --card-distance 0.7
python "${CLAUDE_SKILL_DIR}/scripts/anisotropy.py" --from blender --to gltf --roughness 0.32 --anisotropy 0.85
python "${CLAUDE_SKILL_DIR}/scripts/rig.py" "${CLAUDE_SKILL_DIR}/templates/rig-hero-gloss.json"
python "${CLAUDE_SKILL_DIR}/scripts/make_env.py" "${CLAUDE_SKILL_DIR}/templates/env-studio.json" --out studio.hdr
blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/blender_rig.py" -- --preset "${CLAUDE_SKILL_DIR}/templates/rig-hero-gloss.json" --subject bottle --floor fade --render hero.png
blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/blender_sweep.py" -- --env "${CLAUDE_SKILL_DIR}/templates/env-studio.json" --out sweep --steps 12
python "${CLAUDE_SKILL_DIR}/scripts/sweep_report.py" sweep --sheet sweep.jpg
python "${CLAUDE_SKILL_DIR}/scripts/measure_stripe.py" stripe.png --expect -0.75 -0.55
python "${CLAUDE_SKILL_DIR}/scripts/contact_sheet.py" --out compare.jpg "HDRI=a.png" "Rig=b.png"
```

A preset is a camera, a world and a list of cards. Copy the nearest file in `templates/` or start from this;
each card takes exactly one of `stripe`, `face` or `azimuth_deg`:

```json
{"target": [0, 0, 0.06],
 "camera": {"location": [0, -0.6, 0.07], "look_at": [0, 0, 0.06], "lens_mm": 85},
 "world": {"reflection_color": [0.004, 0.004, 0.005], "camera_color": [0.02, 0.02, 0.02]},
 "cards": [{"name": "key", "type": "strip", "distance": 0.5, "radiance": 10,
            "stripe": {"radius": 0.033, "from": -0.85, "to": -0.6, "z0": 0.0, "z1": 0.12}}]}
```

`blender_rig.py --blend scene.blend --save rigged.blend` adds the cards to a real scene, switches it to
`--engine` (Cycles by default) and leaves its resolution and samples alone. Lights already in it stay on, so
remove or hide them for step 4. Without `--keep-camera` the preset's camera and world replace the scene's;
with it, cards are planned for the scene's own camera. Presets use metres, product near the origin, camera
on the -Y side. `scripts/rr_bpy.py` holds the Blender
helpers (cards, split world, demo subjects) for reuse in your own scripts.

## Read when

| File | Open it when |
|---|---|
| `references/fundamentals.md` | Numbers are needed: Fresnel, card placement maths, blur, radiance, screens |
| `references/workflows.md` | Running a whole job: black gloss, chrome, brushed metal, glass, screen, floor, HDRI choice, live footage |
| `references/advanced-techniques.md` | The frame is correct but not premium: gradients, edge control, animation, compositing layers |
| `references/blender.md` | Writing or debugging Blender reflections: flags, world, linking, EEVEE, probes |
| `references/threejs.md` | Writing or debugging Three.js environment or planar reflections |
| `references/compatibility.md` | A version differs from the ones tested here |
| `references/troubleshooting.md` | A symptom is not in the table above |
| `references/quality-control.md` | Before delivering |
| `references/sources.md` | A claim needs checking |
| `examples/basic/README.md` | First card: plan, render, measure |
| `examples/intermediate/README.md` | Three.js card studio with a glossy floor |
| `examples/advanced/README.md` | Blender hero shots, renderer and HDRI comparison |
| `templates/reflection-brief.md` | Agreeing the look before building |
| `templates/rig.schema.json` | Writing or validating a rig preset |

## Related skills

If a neighbour is not installed, say where the boundary is and carry on with basic defaults.

- `photorealistic-materials`: roughness, IOR, coat and texture values of the material itself.
- `cinematic-lighting`: key ratios, mood, colour temperature, shadows on matte parts.
- `product-visualisation`: model import, framing, turntables, screen mapping.
- `blender-cycles-rendering`: samples, denoising, clamping, bounces, fireflies.
- `shader-development`: custom GLSL or node shaders beyond the floor shader here.
