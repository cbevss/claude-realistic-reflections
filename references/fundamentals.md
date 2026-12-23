# Fundamentals

## Contents
- What a glossy surface shows
- Fresnel
- Where to put a card
- Flat faces
- Roughness blur
- How bright
- Screens and glass
- Floors

## What a glossy surface shows

For each pixel: trace the view ray to the surface, mirror it about the normal
(`r = d - 2 (d . n) n`), and look along `r`. What is there, times the Fresnel reflectance, averaged over a
cone set by roughness, is the reflection. Photographers call the set of positions that show up in a
surface its *family of angles* (term from the book *Light: Science & Magic*). Anything inside it is seen;
anything outside it contributes nothing, however bright.

## Fresnel

Normal incidence, air to index n: `F0 = ((n - 1) / (n + 1))^2`. n 1.33 gives 0.020, 1.5 gives 0.040,
2.0 gives 0.111, 2.42 gives 0.172. Schlick's approximation: `F = F0 + (1 - F0)(1 - cos t)^5`.

Exact unpolarised values for IOR 1.5 (`scripts/fresnel.py table`):

| Incidence | 0 | 30 | 45 | 56.3 | 60 | 70 | 75 | 80 | 85 |
|---|---|---|---|---|---|---|---|---|---|
| Exact | 0.040 | 0.042 | 0.050 | 0.074 | 0.089 | 0.171 | 0.253 | 0.388 | 0.613 |
| Schlick | 0.040 | 0.040 | 0.042 | 0.057 | 0.070 | 0.158 | 0.255 | 0.410 | 0.649 |

Schlick is up to about a quarter low near 45 to 60 degrees in relative terms; it does not matter for a
render, but use the exact form when matching live-action plates. Cycles' Principled BSDF matched the
exact values at 0, 45 and 70 degrees in Blender 5.3.1.

Brewster angle `atan(n)` = 56.3 degrees for glass: p-polarised reflection is zero there, so a polarising
filter on a real camera removes most glare from glass, lacquer and water near that angle. It does far
less on bare metal. Metals use a complex index: `fresnel.py conductor --n .. --k ..`, with n and k for
your wavelength from a measured dataset.

Consequences: dielectric (plastic, glass, lacquer) highlights are dim head-on, keep the colour of the
source, and strengthen at the silhouette. Metal reflections are bright at every angle and take the
metal's colour.

## Where to put a card

Vertical cylinder of radius R, camera level with it at distance D, surface normal at azimuth p from the
camera direction. Screen position as a fraction of the silhouette half-width:

`s = sin p * sqrt(D^2 - R^2) / (D - R cos p)`

For a distant camera and card this reduces to `s = sin p` and a card azimuth of `t = 2p`, so a card at
`t` appears at `s = sin(t / 2)`. Computed for R = 40 mm, camera 0.8 m, card 0.6 m from the axis:

| Wanted position s | 0 | -0.4 | -0.7 | -0.9 | -0.97 |
|---|---|---|---|---|---|
| Card azimuth (degrees) | 0 | -45 | -84 | -122 | -145 |

- A card from azimuth 67 to 97 covers only s 0.55 to 0.75. The outer quarter of the radius sees the whole
  back half of the set, which is why thin rim strips go behind the product.
- Highlight width on screen grows with the card's angle roughly as `cos(t/2)`: the same card makes a
  much thinner line near the silhouette.
- A vertical mirror keeps the ray's climb per metre, so for a level camera the card height must be the
  highlight height times (camera run + card run) / camera run.
- A sphere compresses everything the same way in both directions; its whole surroundings are visible in it.
- A flat card whose two edges sit on the two traced rays gives exactly the requested edges, which is what
  `card_planner.py stripe` computes. Measured in Blender: within 0.3% of the half-width.

## Flat faces

A flat face mirrors the scene like a window. Reflect the four corner rays; where they cross a plane at
distance d is the only region the camera can see in that face (`card_planner.py face`). Head-on at camera
distance c, that region is `(c + d) / c` times the face.

- Cover it completely: an even sheen. Cover part: a sweep with a hard or graded edge. Cover none: clean.
- A face tilted by angle x turns its reflection by 2x. Turning a phone 5 degrees moves the mirrored region
  10 degrees, often enough to clear a softbox.

## Roughness blur

GGX with `alpha = roughness^2`. Half-maximum widening of a reflection near normal incidence:
`4 atan(alpha * sqrt(sqrt 2 - 1))`.

| Roughness | 0.02 | 0.05 | 0.1 | 0.2 | 0.3 | 0.5 |
|---|---|---|---|---|---|---|
| Blur (degrees) | 0.06 | 0.37 | 1.5 | 5.9 | 13 | 37 |

Cycles measured 1.6, 6.0, 13.2 and 23.7 degrees at roughness 0.1, 0.2, 0.3, 0.4 (source 0.43 degrees).
GGX also has long tails, so a bright card leaves a haze well beyond this width. A card's angular size is
`2 atan(w / 2d)`: below the blur width it loses both its shape and its peak brightness.

## How bright

- Mirror pixel = card radiance x reflectance, in scene-linear values. An emission strength of 2 reads 2.0.
- Blender area light, Normalize on: radiance `L = P / (pi A)`; 10 W on 1 m2 reads 3.18.
- With `spread` below 180 degrees (half angle h), on-axis radiance is multiplied by `tan h / (tan h - h)`:
  150 deg 1.54, 120 deg 2.53, 90 deg 4.66, 60 deg 10.7, 45 deg 19.3, 30 deg 43.6. Verified against
  renders in 5.3.1. Outside the spread cone the light is invisible to the mirror.
- Starting card levels that keep detail under AgX: black gloss 4 to 20, coloured gloss 1 to 6, polished metal 0.5
  to 3, white gloss 0.3 to 1.5 (its diffuse is already near white).

## Screens and glass

Reflected light adds to the emitted image: `contrast = (white + R L) / (black + R L)`. With bonded cover
glass R = 0.04; a separate pane with air behind has two surfaces, `2R / (1 + R)` = 0.077; anti-reflection
coatings are often assumed near 1%; replace that with the real part's figure.
UI white 0.8, black 0.005, reflected card 4.0: 160:1 falls to 5.8:1. Either keep the mirrored region of
the screen dark, or grade it so the bright part sits over unimportant UI.

Clear glass objects show three things: front-surface reflection, back-surface reflection (offset, fainter)
and what is refracted from behind. Outline them with cards or flags placed to the side and behind (bright
field: dark lines on light; dark field: light lines on dark). Lighting glass from the front does little.

## Floors

A floor also hides cards. From a camera at height h, with run d to the surface and run t from surface to
card, a vertical surface below `z = h t / (d + t)` mirrors the floor, not the card. For h 0.14 m, d 0.76,
t 0.56 that is 59 mm: the bottom third of a 190 mm bottle. Lower the camera, raise the product, or accept
the floor's dimmer image of the card there.

Strength of a glossy dielectric floor depends on how low the camera is (incidence = 90 - elevation):

| Camera elevation | 5 | 10 | 20 | 30 | 45 | 60 |
|---|---|---|---|---|---|---|
| Reflectance, IOR 1.5 | 0.61 | 0.39 | 0.17 | 0.089 | 0.050 | 0.042 |

Low camera: near-mirror, watch that it does not double the product. High camera: barely there; raise the
floor's IOR or composite a reflection pass rather than brightening the cards. The reflection touches the
object at the contact line; a gap between them reads as floating.
