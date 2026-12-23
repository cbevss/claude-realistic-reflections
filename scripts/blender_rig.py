#!/usr/bin/env python3
"""Build a reflection-card rig in Blender from a JSON preset, then render or save it.

    blender -b -t 4 --python-exit-code 1 --python blender_rig.py -- \\
        --preset ../templates/rig-hero-gloss.json --subject bottle --render hero.png

    ... -- --preset rig.json --blend scene.blend --save scene-rigged.blend

With --blend, the scene's own resolution, samples and view transform stay unless you pass a value; the
engine becomes --engine, and lights already in the scene stay on.

Tested with Blender 5.3.1 (Cycles CPU and EEVEE).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig as rig_model  # noqa: E402


def parse(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="blender_rig.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--preset", required=True)
    p.add_argument("--subject", default="bottle", choices=("bottle", "device", "cylinder", "none"),
                   help="built-in demo product (ignored with --blend)")
    p.add_argument("--blend", help="add the rig to this .blend instead of a demo scene")
    p.add_argument("--keep-camera", action="store_true", help="with --blend, keep its camera and world, and plan the cards for that camera")
    p.add_argument("--floor", default="none", choices=("none", "gloss", "fade"))
    p.add_argument("--cards-off-floor", action="store_true",
                   help="light-link the cards so the demo floor never reflects them (Cycles)")
    p.add_argument("--no-cards", action="store_true", help="environment only, for comparisons")
    p.add_argument("--hdr", help="equirectangular environment for reflections")
    p.add_argument("--hdr-rotation", type=float, default=0.0, help="Mapping node Z rotation, degrees")
    p.add_argument("--engine", default="cycles", choices=("cycles", "eevee"))
    p.add_argument("--samples", type=int, help="default 64")
    p.add_argument("--width", type=int, help="default 960")
    p.add_argument("--height", type=int, help="default 540")
    p.add_argument("--view-transform", choices=("AgX", "Standard", "Khronos PBR Neutral"), help="default AgX")
    p.add_argument("--transparent", action="store_true")
    p.add_argument("--render", help="PNG to write")
    p.add_argument("--save", help=".blend to write")
    p.add_argument("--report", help="JSON file describing what was built")
    return p.parse_args(argv)


def main() -> int:
    if "--" not in sys.argv:
        # Plain `python blender_rig.py --help` works without Blender.
        parse(sys.argv[1:])
        print("run this inside Blender: blender -b --python blender_rig.py -- --preset ...", file=sys.stderr)
        return 2
    import rr_bpy

    args = parse(rr_bpy.script_args())
    import bpy

    rig = rig_model.load(args.preset)
    warnings: list[str] = []
    if args.blend:
        bpy.ops.wm.open_mainfile(filepath=str(Path(args.blend).resolve()))
        floor = None
        rr_bpy.override_settings(args.engine, args.samples, args.width, args.height, args.view_transform)
        if args.keep_camera:
            active = bpy.context.scene.camera
            if active is None:
                raise SystemExit("error: --keep-camera, but the .blend has no active camera")
            rig = rig_model.load(args.preset, active.matrix_world.translation)
            if args.hdr:
                warnings.append("--hdr is ignored with --keep-camera, which keeps the scene's world")
    else:
        rr_bpy.clear_scene()
        rr_bpy.build_subject(args.subject)
        floor = rr_bpy.add_floor(args.floor)
        rr_bpy.set_engine(args.engine, args.samples or 64, args.width or 960, args.height or 540,
                          args.view_transform or "AgX")
    camera = rig["camera"]
    if not (args.blend and args.keep_camera):
        rr_bpy.add_camera(camera["location"], camera["look_at"], camera["lens_mm"])
        rr_bpy.set_world(rig["world"]["reflection_color"], rig["world"]["camera_color"],
                         args.hdr, args.hdr_rotation)
    made = []
    if not args.no_cards:
        for card in rig["cards"]:
            if args.engine == "eevee":
                if card["type"] == "flag":
                    warnings.append(f"{card['name']}: flags are skipped in EEVEE")
                    continue
                if card["gradient"] or card["feather"]:
                    warnings.append(f"{card['name']}: EEVEE light has no gradient or feather; mean level used")
                made.append(rr_bpy.add_card_as_light(card))
            else:
                made.append(rr_bpy.add_card(card))
    if floor and made and args.cards_off_floor:
        rr_bpy.exclude_from(made, floor)
    for line in warnings:
        print(f"warning: {line}")
    if args.save:
        target = Path(args.save).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(target))
    if args.render:
        rr_bpy.render(args.render, args.transparent)
    if args.report:
        flags = ("visible_camera", "visible_diffuse", "visible_glossy", "visible_shadow")
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps({
            "blender": bpy.app.version_string, "engine": args.engine, "warnings": warnings,
            "cards": [{"name": o.name, "type": o.type, **{f: getattr(o, f) for f in flags}} for o in made],
        }, indent=2) + "\n", encoding="utf-8")
    print(f"rig '{rig['name']}': {len(made)} cards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
