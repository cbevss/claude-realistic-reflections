# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Card is where planned but no highlight | Product part is rough, so the card is below the blur width | `card_planner.py blur`; enlarge the card or lower roughness |
| Highlight offset from plan | Camera moved, not level with the product, or surface is not the planned radius | Re-plan; `stripe` placement requires the camera on -Y in front of the target |
| Planner says the stripe is impossible | Edge at or beyond the silhouette, or card radius inside the product | Keep edges within -0.97 to 0.97 |
| Card hides behind the product but still needed | It is meant to: rim cards sit behind | Nothing; it is camera-hidden |
| Card blocks a lamp | `visible_shadow` on | Turn off |
| Matte parts got brighter after adding cards | Mesh cards emit onto everything | `reflection_only: true` |
| Bars on the floor beside the product | Floor reflects the cards | `--floor fade`, or `--cards-off-floor` |
| Highlights stop part-way down the product | The mirrored ray hits the floor | Lower the camera; check `floor_limit_z`; keep cards visible to the floor |
| Clear glass is black against a light background | Split world: refracted rays are not camera rays | Add a backdrop mesh |
| `--blend` render does not match the plan | Scene lights still on, or the product is not on the preset's target | Hide the lights; set `target` and `radius` from the model |
| Glass does not show a card | `visible_transmission` off on the card | Turn on |
| Metal looks grey and dead | Environment is uniform | Add contrast: flags and graded cards |
| Chrome shows a black dot in the middle | The mirrored direction of the lens is empty | Front card above or below the lens axis |
| Reflections noisy | Small intense sources, caustic paths | Bigger dimmer cards; keep MIS on; see blender-cycles-rendering |
| `AttributeError` in Blender 4.x about `BLENDER_EEVEE` | Engine renamed | See `compatibility.md` |
| Blender script exits 0 after a Python error | Default behaviour | Always pass `--python-exit-code 1` |
| Three.js environment looks dim or flat | Cards baked clipped, or LDR source | Check `near`; use HDR radiance values |
| Three.js mirror shows stair steps | PMREM `size` too small | `size: 1024` |
| Three.js highlight turns the opposite way from Blender | Opposite rotation sense | Negate the angle |
| `capture.mjs`: browser not found | No Chrome channel | `--channel msedge`, or install Chrome |
| `measure_stripe.py` reports nothing | Not transparent film, or wrong row | Render with `--transparent`; set `--row` |
