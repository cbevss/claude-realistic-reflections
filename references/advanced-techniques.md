# Advanced techniques

## Gradients carry the form
A uniform softbox reflects as a flat white shape and reads as a sticker. Ramp the card so the reflection
has a bright edge that falls away: the eye reads the falloff as curvature. Grade across the card for a
cylinder (axis `u`), along it for the height of a bottle or a lid (axis `v`). In a photo studio the same
thing is made with a light raking across a diffusion scrim; in CG the ramp is exact and repeatable.

## One soft edge, one hard edge
Give the main strip a feathered side and a crisp side (`feather` plus a `u` gradient ending at full level
on the crisp side). The crisp edge draws the contour; the soft side models the volume. Two hard edges look
like tape.

## Negative space is designed
Plan flags with the same maths as lights. A black band between a highlight and the silhouette doubles the
apparent gloss. On white products the flag does the work the cards do on black ones.

## Bevels are highlight machinery
A perfectly sharp CG edge catches nothing: no normal on it faces between the two sides. Add a bevel of
0.3 to 1 mm on product-scale edges with at least three segments; the bevel sweeps through 90 degrees of
normals, so it finds a card almost wherever that card is. If an edge line breaks up, the bevel is narrower
than a pixel: widen it or render larger and downscale.

## Coat over base
A lacquer or anodised coat adds its own 4% white reflection over whatever the base does. Keep the coat
glossy (roughness 0.03) and the base rougher to get a crisp card line floating over a soft glow, the look of
automotive paint. In Blender these are `Coat Weight`, `Coat Roughness`, `Coat IOR`.

## Per-object control
Light linking lets a card reflect in one part only: a card for the cap that the body never sees. Use it for
fixes, not as the base rig; many linked cards stop behaving like a set and are hard to reason about.

## Cards on a move
- Product turning under a fixed camera: a surface of revolution keeps identical highlights; flat faces
  sweep through cards at twice the turn rate. Time the turn so a face flashes once, not every revolution.
- Highlight sweep: animate a narrow card's azimuth. The line moves as `sin(t/2)`, so it slows toward the
  silhouette; drive azimuth with `t = 2 asin(s)` if the on-screen speed should be constant.
- Camera moving: cards fixed in the world make reflections slide correctly. Parenting cards to the camera
  freezes highlights on screen and reads as a texture.
- Render highlights with motion blur consistent with the product's, or a fast sweep strobes.

## Reflections as separate passes
For client iteration, render with each card in its own Cycles light group (documented, not tested here),
then balance levels in the composite without re-rendering. Keep the composite in linear
light. See video-compositing for the pass recombination itself.

## What a room does
Product reflections look real when the environment is not perfectly clean: uneven horizon, a dim floor
bounce, softboxes with a hot centre. `make_env.py` gives gradients; adding a faint floor and horizon
level costs nothing and removes the "floating in a void" look on chrome.

## Cheating, deliberately
- Cards closer than physically possible, or crossing the set, are fine: they are invisible to the camera.
- Different cards for different shots of a sequence are normal; keep the dominant side consistent.
- Non-physical floor fade and part-linked cards are legitimate art direction. Do not claim accuracy for a
  technical visualisation that uses them.
