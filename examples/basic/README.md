# Basic: put a highlight exactly where you want it

Demonstrates the core move of the skill on a mirror cylinder of radius 40 mm: ask for two stripes by screen
position, let the planner place the cards, render, and measure.

The preset `templates/rig-stripe-check.json` asks for one stripe from -0.75 to -0.55 of the half-width and
one from 0.80 to 0.92.

Run from the repository root (`blender` on PATH):

```bash
python scripts/rig.py templates/rig-stripe-check.json
blender -b -t 4 --python-exit-code 1 --python scripts/blender_rig.py -- \
  --preset templates/rig-stripe-check.json --subject cylinder --width 600 --height 800 \
  --view-transform Standard --transparent --samples 32 --render out/stripe.png
python scripts/measure_stripe.py out/stripe.png --expect -0.75 -0.55 --expect 0.8 0.92
```

Expected: two vertical bars, and `"pass": true` with each measured edge within 0.02 of the request. Note
where the cards ended up: the right-hand stripe near the edge needs a card behind the cylinder.

Status: Tested with Blender 5.3.1 (Cycles CPU), NumPy 2.5.5, Pillow 13.0.0 on Windows. The measured result
is in `result.json`; the render is `assets/previews/stripe-check.png`.
