#!/usr/bin/env python3
"""Work out where a card must be for its reflection to land where you want it.

Coordinates: metres, Z up. The product axis is the Z axis through the origin. The camera sits on the
-Y side, level with the product, looking along +Y, so +X is screen right. Azimuths are measured about
the product from the camera direction: 0 is behind the camera, +90 is screen right, 180 is behind the
product.

    stripe   a highlight on a vertical cylinder, edges given as fractions of the half-width
    face     the card that exactly fills a flat face (screen, glass, lid) with reflection
    blur     how wide a surface of a given roughness smears a reflection
    light    radiance an area light shows in a mirror, from its power

    python card_planner.py stripe --radius 0.04 --camera-distance 0.8 --from -0.75 --to -0.55 \\
        --card-distance 0.6 --z0 0.0 --z1 0.2 --camera-height 0.1
    python card_planner.py face --centre 0,0,0.1 --normal 0.2,-1,0.1 --width 0.07 --height 0.15 \\
        --camera 0,-0.8,0.15 --card-distance 1.0

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys

Vec = tuple[float, float, float]


def add(a: Vec, b: Vec) -> Vec:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a: Vec, s: float) -> Vec:
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a: Vec) -> Vec:
    length = math.sqrt(dot(a, a))
    if length == 0:
        raise ValueError("zero-length vector")
    return mul(a, 1.0 / length)


def reflect(direction: Vec, normal: Vec) -> Vec:
    n = unit(normal)
    return sub(direction, mul(n, 2 * dot(direction, n)))


# ---------------------------------------------------------------- vertical cylinder

def screen_fraction(phi: float, radius: float, distance: float) -> float:
    """Screen position (-1 left silhouette, +1 right) of the surface whose normal azimuth is phi."""
    return math.sin(phi) * math.sqrt(distance ** 2 - radius ** 2) / (distance - radius * math.cos(phi))


def normal_azimuth(fraction: float, radius: float, distance: float) -> float:
    """Inverse of screen_fraction on the visible half of the cylinder."""
    if not -1.0 < fraction < 1.0:
        raise ValueError("stripe edges must be inside (-1, 1); 1 is the silhouette")
    if distance <= radius:
        raise ValueError("the camera must be outside the cylinder")
    limit = math.acos(radius / distance)
    low, high = -limit, limit
    for _ in range(80):
        mid = 0.5 * (low + high)
        if screen_fraction(mid, radius, distance) < fraction:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def card_point(phi: float, radius: float, camera_distance: float, card_distance: float) -> dict:
    """Where the camera ray that hits the surface at phi ends up at card_distance from the axis."""
    px, py = radius * math.sin(phi), -radius * math.cos(phi)
    vx, vy = px, py + camera_distance
    length = math.hypot(vx, vy)
    vx, vy = vx / length, vy / length
    nx, ny = math.sin(phi), -math.cos(phi)
    k = vx * nx + vy * ny
    rx, ry = vx - 2 * k * nx, vy - 2 * k * ny
    b = px * rx + py * ry
    t = -b + math.sqrt(b * b - (px * px + py * py - card_distance ** 2))
    qx, qy = px + t * rx, py + t * ry
    return {"x": qx, "y": qy, "azimuth_deg": math.degrees(math.atan2(qx, -qy)),
            "surface_run": length, "card_run": t}


def plan_stripe(radius: float, camera_distance: float, start: float, end: float, card_distance: float,
                z0: float = 0.0, z1: float = 0.2, camera_height: float | None = None) -> dict:
    """Card whose reflection spans screen fractions start..end and heights z0..z1 on a cylinder."""
    if start >= end:
        raise ValueError("--from must be less than --to")
    if card_distance <= radius:
        raise ValueError("the card must be outside the cylinder")
    if z0 >= z1:
        raise ValueError("z0 must be below z1")
    height = 0.5 * (z0 + z1) if camera_height is None else camera_height
    points = [card_point(normal_azimuth(f, radius, camera_distance), radius, camera_distance, card_distance)
              for f in (start, end)]
    a, b = points
    centre_xy = (0.5 * (a["x"] + b["x"]), 0.5 * (a["y"] + b["y"]))
    width = math.hypot(b["x"] - a["x"], b["y"] - a["y"])
    # A vertical mirror keeps the ray's climb per metre, so heights scale with total run over surface run.
    stretch = [(p["surface_run"] + p["card_run"]) / p["surface_run"] for p in points]
    scale = 0.5 * (stretch[0] + stretch[1])
    bottom = height + (z0 - height) * scale
    top = height + (z1 - height) * scale
    # The card lies along the chord a-b; its face looks toward the product axis.
    tx, ty = (b["x"] - a["x"]) / width, (b["y"] - a["y"]) / width
    nx, ny = -ty, tx
    if nx * centre_xy[0] + ny * centre_xy[1] > 0:
        nx, ny = -nx, -ny
    # Below this surface height the mirrored ray meets a floor at z = 0 before it reaches the card.
    over_floor = [height * p["card_run"] / (p["surface_run"] + p["card_run"]) for p in points]
    return {
        "floor_limit_z": max(0.0, max(over_floor)),
        "centre": [centre_xy[0], centre_xy[1], 0.5 * (bottom + top)],
        "normal": [nx, ny, 0.0],
        "width": width,
        "height": top - bottom,
        "edges_xy": [[a["x"], a["y"]], [b["x"], b["y"]]],
        "azimuth_deg": [a["azimuth_deg"], b["azimuth_deg"]],
    }


# ---------------------------------------------------------------- flat face

def face_corners(centre: Vec, normal: Vec, width: float, height: float) -> list[Vec]:
    """Corners of a flat face: bottom-left, bottom-right, top-right, top-left as seen from its front."""
    n = unit(normal)
    up_hint: Vec = (0.0, 0.0, 1.0) if abs(n[2]) < 0.999 else (0.0, 1.0, 0.0)
    right = unit(cross(up_hint, n))
    up = cross(n, right)
    return [add(centre, add(mul(right, sx * width / 2), mul(up, sy * height / 2)))
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def plan_face(centre: Vec, normal: Vec, width: float, height: float, camera: Vec, card_distance: float) -> dict:
    """The quad, card_distance along the mirrored view ray, that the camera sees across the whole face."""
    n = unit(normal)
    if dot(sub(camera, centre), n) <= 0:
        raise ValueError("the camera is behind the face")
    axis = unit(reflect(sub(centre, camera), n))
    plane_point = add(centre, mul(axis, card_distance))
    corners = []
    for corner in face_corners(centre, n, width, height):
        ray = reflect(unit(sub(corner, camera)), n)
        denom = dot(ray, axis)
        if denom <= 1e-6:
            raise ValueError("card plane is grazing; increase the angle or change the camera")
        t = dot(sub(plane_point, corner), axis) / denom
        corners.append(add(corner, mul(ray, t)))
    edge = lambda i, j: math.dist(corners[i], corners[j])  # noqa: E731
    mean = mul(add(add(corners[0], corners[1]), add(corners[2], corners[3])), 0.25)
    return {
        "centre": list(mean),
        "normal": list(mul(axis, -1.0)),
        "width": max(edge(0, 1), edge(3, 2)),
        "height": max(edge(0, 3), edge(1, 2)),
        "corners": [list(c) for c in corners],
        "incidence_deg": math.degrees(math.acos(min(1.0, dot(unit(sub(camera, centre)), n)))),
    }


# ---------------------------------------------------------------- blur and power

def blur_fwhm_deg(roughness: float) -> float:
    """Half-maximum angular width a GGX surface adds to a reflection, near normal incidence.

    alpha = roughness^2. The normal distribution falls to half at tan(theta_h) = alpha * sqrt(sqrt2 - 1),
    and the reflected ray turns twice as far as the normal.
    """
    alpha = roughness * roughness
    return math.degrees(4 * math.atan(alpha * math.sqrt(math.sqrt(2) - 1)))


def angular_size_deg(width: float, distance: float) -> float:
    return math.degrees(2 * math.atan(width / (2 * distance)))


def spread_gain(spread_deg: float) -> float:
    """On-axis radiance of a Cycles area light with this spread, relative to spread 180."""
    if not 0 < spread_deg <= 180:
        raise ValueError("spread must be in (0, 180]")
    if spread_deg >= 180:
        return 1.0
    half = math.radians(spread_deg) / 2
    return math.tan(half) / (math.tan(half) - half)


def area_light_radiance(power: float, width: float, height: float, spread_deg: float = 180.0) -> float:
    """Radiance seen in a mirror from a rectangular Blender area light with Normalize on."""
    return power / (math.pi * width * height) * spread_gain(spread_deg)


def power_for_radiance(radiance: float, width: float, height: float, spread_deg: float = 180.0) -> float:
    return radiance * math.pi * width * height / spread_gain(spread_deg)


def _vec(text: str) -> Vec:
    parts = [float(p) for p in text.split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError(f"expected x,y,z, got {text!r}")
    return (parts[0], parts[1], parts[2])


def join_vectors(argv: list[str]) -> list[str]:
    """Turn `--camera -0.3,-0.8,0.2` into `--camera=-0.3,-0.8,0.2`.

    argparse takes a value starting with a minus sign for an option unless it is a plain number.
    """
    out: list[str] = []
    for item in argv:
        if out and out[-1] in ("--centre", "--normal", "--camera") and item.startswith("-") and "," in item:
            out[-1] += "=" + item
        else:
            out.append(item)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub_ = parser.add_subparsers(dest="command", required=True)
    p = sub_.add_parser("stripe", help="card for a highlight stripe on a vertical cylinder")
    p.add_argument("--radius", type=float, required=True)
    p.add_argument("--camera-distance", type=float, required=True, help="horizontal, from the cylinder axis")
    p.add_argument("--from", dest="start", type=float, required=True, help="-1 is the left silhouette")
    p.add_argument("--to", dest="end", type=float, required=True)
    p.add_argument("--card-distance", type=float, required=True, help="from the cylinder axis")
    p.add_argument("--z0", type=float, default=0.0)
    p.add_argument("--z1", type=float, default=0.2)
    p.add_argument("--camera-height", type=float, default=None)
    p = sub_.add_parser("face", help="card that fills a flat face with reflection")
    p.add_argument("--centre", type=_vec, required=True)
    p.add_argument("--normal", type=_vec, required=True)
    p.add_argument("--width", type=float, required=True)
    p.add_argument("--height", type=float, required=True)
    p.add_argument("--camera", type=_vec, required=True)
    p.add_argument("--card-distance", type=float, required=True)
    p = sub_.add_parser("blur", help="reflection blur for a roughness")
    p.add_argument("--roughness", type=float, required=True)
    p.add_argument("--card-width", type=float)
    p.add_argument("--card-distance", type=float)
    p = sub_.add_parser("light", help="mirror radiance of an area light")
    p.add_argument("--power", type=float, required=True, help="watts")
    p.add_argument("--width", type=float, required=True)
    p.add_argument("--height", type=float, required=True)
    p.add_argument("--spread", type=float, default=180.0)
    args = parser.parse_args(join_vectors(sys.argv[1:] if argv is None else argv))

    try:
        if args.command == "stripe":
            result = plan_stripe(args.radius, args.camera_distance, args.start, args.end, args.card_distance,
                                 args.z0, args.z1, args.camera_height)
        elif args.command == "face":
            result = plan_face(args.centre, args.normal, args.width, args.height, args.camera, args.card_distance)
        elif args.command == "blur":
            result = {"roughness": args.roughness, "blur_fwhm_deg": blur_fwhm_deg(args.roughness)}
            if args.card_width and args.card_distance:
                size = angular_size_deg(args.card_width, args.card_distance)
                result["card_angular_deg"] = size
                result["card_to_blur_ratio"] = size / result["blur_fwhm_deg"] if result["blur_fwhm_deg"] else None
        else:
            result = {"radiance": area_light_radiance(args.power, args.width, args.height, args.spread),
                      "spread_gain": spread_gain(args.spread)}
    except ValueError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
