# Reflections in Blender 5.3

## Contents
- Ray visibility
- Mesh cards or area lights
- World
- Light linking
- Floors
- Materials that matter for reflections
- EEVEE: ray tracing, probes and limits

Names below were read from Blender 5.3.1 and exercised by the scripts in this repository.

## Ray visibility

| Property on the object | Reflection card | Flag |
|---|---|---|
| `visible_camera` | False | False |
| `visible_glossy` | True | True |
| `visible_transmission` | True (glass must see it) | True |
| `visible_diffuse` | False for reflection-only | True, so it also gives negative fill |
| `visible_shadow` | False | False unless it should block light |

The world has its own set on `world.cycles_visibility` (`camera`, `diffuse`, `glossy`, `transmission`,
`shadow`, `scatter`).

## Mesh cards or area lights

| | Emissive mesh | Area light |
|---|---|---|
| Level | radiance, directly | `energy` in watts; radiance `P / (pi A)` times spread gain |
| Gradients, feather, any outline | yes, by nodes | shapes `SQUARE`, `RECTANGLE`, `DISK`, `ELLIPSE` only |
| Camera visibility default | visible | hidden |
| Removing its reflection | `visible_glossy` False | `visible_glossy` False or `data.specular_factor` 0 |
| Grid-like directionality | no | `data.spread` |
| Appears in EEVEE reflections when camera-hidden | only through a planar probe | yes |

Use meshes in Cycles. Use area lights when the same file must work in EEVEE.

## World

`rr_bpy.set_world` builds: Texture Coordinate (Generated) to Mapping to Environment Texture to Background,
mixed with a flat Background by Light Path `Is Camera Ray`. A ray that has passed through glass is no longer a
camera ray, so clear glass shows the reflection side, not the camera colour (confirmed in a render): put a
backdrop mesh behind glass products. Unconnected, an Environment Texture maps with
Z up. Measured layout: world +X is at u 0.5, +Y at 0.25, -X at 0 or 1, -Y at 0.75. Mapping Z rotation +t
samples the image at azimuth +t, so features appear to turn by -t.

`world.cycles.sampling_method` is `AUTOMATIC` by default; keep it for HDRIs with small bright sources.

## Light linking

`emitter.light_linking.receiver_collection = collection` limits what an emitter affects, including its
reflection. To exclude instead, set
`collection.collection_objects[i].light_linking.link_state = "EXCLUDE"`. Works for lights and, in Cycles
only, emissive meshes (the manual states EEVEE does not support linking emissive meshes).

## Floors

`blender_rig.py --floor fade` roughens and dims the floor with distance, mixed by Light Path
`Is Camera Ray` so that only the camera sees the fade. The product still mirrors an ordinary gloss floor,
which is what fills the lower part of its reflections when a card is hidden by the floor.

## Materials that matter for reflections

- `Roughness`, `IOR` (4% at 1.5), `Specular IOR Level` (0.5 is physical; it scales F0), `Specular Tint`.
- `Coat Weight`, `Coat Roughness`, `Coat IOR`, `Coat Tint`.
- `Anisotropic`, `Anisotropic Rotation` (turns), `Tangent`. Cycles widths: `alpha = r^2`,
  `aspect = sqrt(1 - 0.9 a)`, `alpha_x = alpha / aspect`, `alpha_y = alpha * aspect`. Connect a Tangent node
  (`direction_type` `RADIAL` with `axis`, or `UV_MAP`) rather than relying on the default.
- `Thin Film Thickness`, `Thin Film IOR` for iridescent coatings.

## EEVEE: ray tracing, probes and limits

Enable `scene.eevee.use_raytracing`; `ray_tracing_method` is `SCREEN` or `PROBE`;
`ray_tracing_options.resolution_scale` `'1'` for full resolution; `trace_max_roughness` (default 0.5) hands
rougher surfaces to the Fast GI approximation.

Screen tracing can only hit what the camera already sees. Measured in 5.3.1:

- A floor mirrored an on-screen emissive card; with the card camera-hidden or out of frame, the reflection
  was gone. Cycles kept it, and so did a planar probe (below).
- Anisotropy had no effect: renders at 0 and 0.9 were identical, while Cycles stretched the highlight from
  about 11x10 pixels to 25x5.
- A 10 W area light 8 m from a mirror did not reflect at all until `light.use_custom_distance` was set with
  a large `cutoff_distance`; the default cutoff comes from `scene.eevee.light_threshold` (0.01).

Planar light probe (`bpy.data.lightprobes.new(name, "PLANE")`), for floors and screens that must reflect
off-screen objects: needs ray tracing with `SCREEN`. Raise it above the surface by more than `clip_start`, or
it captures the underside and the floor goes black: 5 mm worked with the 0.001 a new probe gets, 1 cm failed
with 0.01, and 0 always failed. (`bl_rna` reports a default of 0.8, but new probes are created with 0.001.)
Scale it to cover the surface. It does reflect camera-hidden and off-screen mesh cards, at the same level as
Cycles in testing, so gradient cards can work on a flat EEVEE floor or screen. It does nothing for curved
products. Each visible plane renders the scene again. Sphere probes (`"SPHERE"`) approximate the environment from one point and
drift on large or off-centre surfaces.

Choose Cycles whenever card design, anisotropy, glass or contact accuracy matter. EEVEE is good for
timing and layout previews.
