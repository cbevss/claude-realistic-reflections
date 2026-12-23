# Quality control

## Before rendering finals
- [ ] Camera locked and matches the approved frame.
- [ ] Each card has a name that says its job; unused cards deleted.
- [ ] No card, light or probe visible to the camera (check alpha or a solid backdrop render).
- [ ] Reflection-only cards have `visible_diffuse` off; flags that should give negative fill have it on.
- [ ] Engine matches the one used to design the rig.

## On the still, at 100%
| Check | Threshold | How |
|---|---|---|
| Highlight position | within 2% of half-width of the plan | `measure_stripe.py`, or overlay the marked frame |
| Clipped product pixels | under 0.5%, pins excepted | `sweep_report.metrics` on a transparent render |
| Dark area | at least one deliberate one per glossy form | eye |
| Silhouette | separates from the backdrop along its height | view at 25% size and as greyscale |
| Labels and UI | no reflection across them; contrast at least 7:1 where text must read | `fresnel.py screen`, then zoom |
| Edge lines | continuous, not dashed | zoom to 200%; widen bevel if dashed |
| Bottom of product | highlights continue to the base, or stop on purpose | zoom |
| Floor | weaker than product, touching at the contact line | eye |
| Camera or studio | no recognisable rectangle that looks like a mistake | eye |

## On motion
- [ ] First, middle, last frames and the frame where a face is most mirrored.
- [ ] No highlight pops in or out between consecutive frames (difference two frames).
- [ ] Sweeps move at the intended speed and do not strobe.
- [ ] Same seed and settings give the same frame on re-render.

## Delivery
- [ ] Rig preset or .blend saved with the shot.
- [ ] HDRI licence recorded if one was used.
- [ ] Any non-physical cheat (floor fade, part-linked cards) noted if the brief is technical.
