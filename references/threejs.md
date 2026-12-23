# Reflections in Three.js (r188, WebGLRenderer)

## Contents
- Environment maps and PMREM
- A card studio as environment
- Rotating and scaling
- Materials
- Planar reflections
- Limits

## Environment maps and PMREM

PBR materials sample a prefiltered, mipmapped radiance environment (PMREM): mip level follows roughness.
`PMREMGenerator` builds it with `fromEquirectangular`, `fromCubemap` or `fromScene(scene, sigma, near, far,
{size, position})`. Since r187 the result is a cube render target. Assign `.texture` to
`scene.environment`, call `pmrem.dispose()`, and dispose the render target when you replace it.

Load `.hdr` files with `HDRLoader` (`three/addons/loaders/HDRLoader.js`); `RGBELoader` was renamed in r180
and now warns. Some documentation examples still show the old name. Set
`texture.mapping = THREE.EquirectangularReflectionMapping`.

## A card studio as environment

`examples/intermediate/studio.mjs` builds emissive planes from a rig preset and bakes them with
`fromScene`. Keep card shaders free of tone mapping and colour-space chunks so values stay linear and HDR.

- `size` defaults to 256 per face, about 0.35 degrees per texel; use 512 or 1024 for near-mirror parts
  with thin strips.
- `near` and `far` default to 0.1 and 100; product-scale cards closer than 0.1 units are clipped.
- `position` should be the product centre. Card directions are exact there and drift elsewhere.
- Re-bake only when cards change; rotating does not need a bake.

## Rotating and scaling

`scene.environmentRotation` (Euler) and `scene.environmentIntensity` apply to materials lit by
`scene.environment`; a material with its own `envMap` uses `envMapRotation` and `envMapIntensity` instead.
Measured: `environmentRotation.y = +40 degrees` moved a front card's reflection toward screen right, that
is, card azimuth a became a + 40. Blender's Mapping rotation has the opposite sense.
Since r184 rotation follows the same sense as object rotation, so check older scenes after upgrading.

## Materials

`MeshPhysicalMaterial`: `roughness`, `metalness`, `ior` (1 to 2.333), `specularIntensity`,
`clearcoat`, `clearcoatRoughness`, `anisotropy`, `anisotropyRotation`, `transmission` (keep `opacity` 1).
Anisotropy follows the glTF definition: `alpha_t = mix(r^2, 1, a^2)`, `alpha_b = r^2`, stretched along the
tangent (UV direction by default). Image-based lighting approximates it with a bent normal, so streaks are
softer than in a path tracer.

Tone mapping changes highlight roll-off: `AgXToneMapping` or `NeutralToneMapping` keep highlights from
clipping flat.

## Planar reflections

`Reflector` (`three/addons/objects/Reflector.js`) renders the scene again from the mirrored camera into a
target. Options: `color`, `textureWidth`, `textureHeight`, `clipBias`, `multisample` (4), `shader`. It is
for `WebGLRenderer`; `WebGPURenderer` uses `ReflectorNode`.

- The stock shader **overlay-blends** `color` with the reflection in linear light. Measured with a 0.2
  radiance card: default `0x7F7F7F` showed about 42% of it, white showed double, linear `(0.5, 0.5, 0.5)`
  showed it unchanged.
- It has no roughness, Fresnel or fade. `examples/intermediate/floor.mjs` adds all three with a custom
  shader: 32 fixed disc taps whose radius grows with distance from the product, Schlick Fresnel from the
  view angle, and a smooth fade. Keep `tDiffuse`, `color`, `textureMatrix` in the uniforms.
- The custom shader must include `tonemapping_fragment` and `colorspace_fragment`; the internal target is
  linear half float.
- Cost is one extra scene render per reflector. Size the target near the canvas size; smaller targets
  soften the contact line.

`MeshReflectorMaterial` seen in React projects belongs to a third-party library (drei), not to Three.js.

## Limits

- `scene.environment` is infinitely distant: no parallax, no self-reflection, no reflection of nearby
  objects, no occlusion (a plinth does not block the environment).
- Screen-space reflection passes differ between renderers; `SSRPass` was removed in r188.
- For exact inter-reflection use a path tracer and bake.
