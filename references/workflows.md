# Workflows

## Contents
- Black gloss product
- Polished and coloured metal
- Brushed metal
- Clear glass
- Screens
- Floor reflection
- Choosing an HDRI and its rotation
- Matching a live-action plate

Every workflow starts after the camera is locked and ends with the checks in `quality-control.md`.

## Black gloss product

1. World for reflections near black (0.003 to 0.01 linear), not zero, so the darkest areas keep a trace.
2. Broad graded strip on the key side. Plan it for roughly -0.8 to -0.5 of the half-width; radiance 4 to 8,
   gradient falling to 10 to 20% on one side so the line has a soft and a crisp edge.
3. Thin strip behind on the other side (azimuth 110 to 140), radiance 10 to 20. This is the separation.
4. Top card above and slightly forward for the shoulders and cap; grade it front to back.
5. Optional narrow front-side card at low level if the label area reads as a hole.
6. Flag where two highlights merge or where a face should stay deep.

Decision: if the form still does not read, add a gradient before adding another card.

## Polished and coloured metal

Metal shows its whole environment at high reflectance, including the dark. So build the dark too.

1. Large graded card covering most of the camera-side family of angles, radiance 0.6 to 2.
2. Flags just outside it to cut hard dark bands; band placement is what describes the shape.
3. Check the chrome parts for the camera position: a camera-hidden card cannot fix a reflected hole where
   the lens would be, so fill it with a front card (hidden from camera) above or below the lens axis.
4. Keep card colour neutral; the metal supplies the tint (gold reflects a white card as gold).

## Brushed metal

1. Set the grain direction first (tangent): radial around the axis for turned parts, along U for extruded.
2. Highlights stretch across the grain, along the tangent direction. A small card becomes a long streak.
3. Use roughness 0.2 to 0.4 and anisotropy 0.7 to 0.9 (Blender); convert for Three.js.
4. Place one bright narrow card roughly on the plane that contains the streak you want, then rotate the
   product or card until the streak runs through the intended spot. EEVEE will not show it.

## Clear glass

1. Decide bright field (light backdrop, black edges) or dark field (black backdrop, light edges).
2. Dark field: two tall strips behind and to the sides, camera-hidden. Bright field: a lit backdrop plus
   two flags just outside frame.
3. Give the glass real wall thickness; single-surface glass has no edge lines.
4. Add one front-side strip for the surface gloss, weaker than the edges.
5. Cycles: leave `visible_transmission` on for the cards, or refraction will not see them.
6. Use a mesh for the backdrop. A split world's camera colour does not show through refracting glass, which
   sees the reflection side instead, so the bottle turns black against a light background.

## Screens

1. Run `card_planner.py face` for the screen. That quad is everything the screen can show.
2. Default: keep it empty (flags or black world there). Check nothing else (floor, plinth, the room in an
   HDRI) sits inside it.
3. For a premium sweep, place a graded card on part of the quad: 0 over the UI text, rising toward one
   corner, radiance 0.2 to 0.8.
4. Compute contrast with `fresnel.py screen` using the card radiance.
5. Head-on shots mirror the lens: yaw the camera or product 10 to 20 degrees.
6. Where UI must be exact, render the screen content and the glass reflection as separate passes and add
   them in linear light, so the reflection's strength can be tuned in the edit.

## Floor reflection

1. Black acrylic look: dielectric, base near 0.004, roughness 0.02 to 0.06.
2. Read the strength from the camera elevation table in `fundamentals.md`; change height before faking.
3. Fade: increase roughness and reduce Specular IOR Level with distance from the product
   (`--floor fade`). This is art direction, not physics; say so if the brief asks for accuracy.
4. Leave the cards visible to the floor so the lower part of the product still finds them. If their images
   show as bars beside the product, fade the floor for camera rays only, or light-link them off it
   (`--cards-off-floor`).
5. Compositing alternative: render the floor reflection as its own pass (product mirrored, floor only) and
   control opacity, blur and fade in the composite.

## Choosing an HDRI and its rotation

1. Sweep: `blender_sweep.py --hdr file.hdr --steps 12`, then `sweep_report.py --sheet`.
2. Reject angles where a window frame or fixture draws a shape across the label, then pick by form.
3. Refine with a second sweep: `--start <best - 30> --arc 60 --steps 7`.
4. Treat the HDRI as fill and texture; add planned cards for the highlights that must be exact.
5. Check the HDRI's licence before delivery, and do not commit third-party files without redistribution rights.

## Matching a live-action plate

1. Capture or obtain an environment from the product's position (bracketed panorama, mirror ball as a
   fallback).
2. Note source positions from the plate's own reflections; rotate the environment until a CG mirror ball
   matches the plate.
3. Match camera lens, height and distance before judging highlight placement.
4. Match levels in linear light; compare against a known dielectric in the plate at 4% head-on.
