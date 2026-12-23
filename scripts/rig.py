#!/usr/bin/env python3
"""Load, check and resolve a reflection-rig preset without Blender.

A preset describes the camera and a list of cards around a product. This module turns every card into
an explicit centre, normal and size, which blender_rig.py and the Three.js example both consume.

    python rig.py ../templates/rig-hero-gloss.json
    python rig.py ../templates/rig-hero-gloss.json --json

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_planner as cp  # noqa: E402

CARD_TYPES = ("strip", "gradient", "flag")
CARD_KEYS = {"name", "type", "azimuth_deg", "elevation_deg", "distance", "stripe", "face", "width", "height",
             "radiance", "color", "feather", "gradient", "reflection_only", "casts_shadow"}
TOP_KEYS = {"$schema", "name", "description", "target", "camera", "world", "cards"}


class PresetError(ValueError):
    pass


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise PresetError(message)


def _triple(value, label: str) -> tuple[float, float, float]:
    _need(isinstance(value, list) and len(value) == 3 and all(isinstance(v, (int, float)) for v in value),
          f"{label} must be a list of three numbers")
    return (float(value[0]), float(value[1]), float(value[2]))


def direction(azimuth_deg: float, elevation_deg: float) -> tuple[float, float, float]:
    """Unit vector from the product toward a card. Azimuth 0 points at the camera (-Y), +90 is +X."""
    a, e = math.radians(azimuth_deg), math.radians(elevation_deg)
    return (math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))


def resolve(preset: dict) -> dict:
    """Validate a preset and give every card an explicit centre, normal, width and height."""
    _need(isinstance(preset, dict), "preset must be a JSON object")
    unknown = set(preset) - TOP_KEYS
    _need(not unknown, f"unknown preset keys: {sorted(unknown)}")
    target = _triple(preset.get("target", [0, 0, 0]), "target")
    camera = preset.get("camera") or {}
    location = _triple(camera.get("location"), "camera.location")
    look_at = _triple(camera.get("look_at", list(target)), "camera.look_at")
    lens = float(camera.get("lens_mm", 85))
    _need(lens > 0, "camera.lens_mm must be positive")
    cards = preset.get("cards")
    _need(isinstance(cards, list) and cards, "cards must be a non-empty list")
    names: set[str] = set()
    out = []
    for index, card in enumerate(cards):
        label = f"cards[{index}]"
        _need(isinstance(card, dict), f"{label} must be an object")
        unknown = set(card) - CARD_KEYS
        _need(not unknown, f"{label}: unknown keys {sorted(unknown)}")
        name = card.get("name")
        _need(isinstance(name, str) and name and name not in names, f"{label}: name must be unique text")
        names.add(name)
        kind = card.get("type")
        _need(kind in CARD_TYPES, f"{name}: type must be one of {CARD_TYPES}")
        placements = [k for k in ("azimuth_deg", "stripe", "face") if k in card]
        _need(len(placements) == 1, f"{name}: give exactly one of azimuth_deg, stripe or face")
        if "azimuth_deg" in card:
            distance = float(card.get("distance", 0))
            _need(distance > 0, f"{name}: distance must be positive")
            d = direction(float(card["azimuth_deg"]), float(card.get("elevation_deg", 0)))
            centre = cp.add(target, cp.mul(d, distance))
            normal = cp.mul(d, -1.0)
            width, height = float(card.get("width", 0)), float(card.get("height", 0))
        elif "stripe" in card:
            s = card["stripe"]
            distance = float(card.get("distance", 0))
            camera_distance = math.hypot(location[0] - target[0], location[1] - target[1])
            _need(abs(location[0] - target[0]) < 1e-6 and location[1] < target[1],
                  f"{name}: stripe placement needs the camera straight in front of the target on -Y")
            planned = cp.plan_stripe(float(s["radius"]), camera_distance, float(s["from"]), float(s["to"]),
                                     distance, float(s["z0"]) - target[2], float(s["z1"]) - target[2],
                                     location[2] - target[2])
            centre = cp.add(target, tuple(planned["centre"]))
            normal = tuple(planned["normal"])
            width, height = planned["width"], planned["height"]
        else:
            f = card["face"]
            planned = cp.plan_face(_triple(f["centre"], f"{name}.face.centre"),
                                   _triple(f["normal"], f"{name}.face.normal"),
                                   float(f["width"]), float(f["height"]), location, float(card.get("distance", 0)))
            scale = float(f.get("overscan", 1.0))
            centre, normal = tuple(planned["centre"]), tuple(planned["normal"])
            width, height = planned["width"] * scale, planned["height"] * scale
        _need(width > 0 and height > 0, f"{name}: width and height must be positive")
        radiance = float(card.get("radiance", 0.0 if kind == "flag" else 1.0))
        _need(radiance >= 0, f"{name}: radiance cannot be negative")
        _need(kind != "flag" or radiance == 0, f"{name}: a flag has no radiance")
        feather = float(card.get("feather", 0.0))
        _need(0 <= feather <= 0.5, f"{name}: feather is a fraction of each side, 0 to 0.5")
        gradient = card.get("gradient")
        if kind == "gradient":
            _need(isinstance(gradient, dict) and gradient.get("axis") in ("u", "v"),
                  f"{name}: gradient needs axis 'u' or 'v'")
            stops = gradient.get("stops")
            _need(isinstance(stops, list) and 2 <= len(stops) <= 16, f"{name}: gradient needs 2 to 16 stops")
            positions = [float(p) for p, _ in stops]
            _need(positions == sorted(positions) and 0 <= positions[0] and positions[-1] <= 1,
                  f"{name}: stop positions must rise within 0 to 1")
            _need(all(0 <= float(v) <= 1 for _, v in stops), f"{name}: stop values must be 0 to 1; radiance sets the level")
        out.append({
            "name": name, "type": kind, "centre": list(centre), "normal": list(normal),
            "width": width, "height": height, "radiance": radiance,
            "color": list(_triple(card.get("color", [1, 1, 1]), f"{name}.color")),
            "feather": feather, "gradient": gradient if kind == "gradient" else None,
            "reflection_only": bool(card.get("reflection_only", kind != "flag")),
            "casts_shadow": bool(card.get("casts_shadow", False)),
        })
    world = preset.get("world") or {}
    return {
        "name": preset.get("name", "rig"),
        "target": list(target),
        "camera": {"location": list(location), "look_at": list(look_at), "lens_mm": lens},
        "world": {"reflection_color": list(_triple(world.get("reflection_color", [0, 0, 0]), "reflection_color")),
                  "camera_color": list(_triple(world.get("camera_color", [0, 0, 0]), "camera_color"))},
        "cards": out,
    }


def load(path: str | Path, camera_location=None) -> dict:
    """Read and resolve a preset. `camera_location` replaces the preset's camera position, because
    stripe and face cards are only right for the camera that will actually render."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as problem:
        raise PresetError(f"cannot read {path}: {problem}") from problem
    if camera_location is not None and isinstance(data, dict):
        data = {**data, "camera": {**(data.get("camera") or {}), "location": [float(v) for v in camera_location]}}
    try:
        return resolve(data)
    except (KeyError, TypeError) as problem:
        raise PresetError(f"{path}: missing or malformed field {problem}") from problem


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("preset")
    parser.add_argument("--json", action="store_true", help="print the resolved rig")
    args = parser.parse_args(argv)
    try:
        rig = load(args.preset)
    except (PresetError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rig, indent=2))
        return 0
    print(f"{rig['name']}: {len(rig['cards'])} cards")
    for card in rig["cards"]:
        c = card["centre"]
        print(f"  {card['name']:<18} {card['type']:<8} centre ({c[0]:+.3f}, {c[1]:+.3f}, {c[2]:+.3f})  "
              f"{card['width']:.3f} x {card['height']:.3f} m  radiance {card['radiance']:g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
