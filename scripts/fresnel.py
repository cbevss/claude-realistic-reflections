#!/usr/bin/env python3
"""Fresnel reflectance calculator for product surfaces.

Exact unpolarised Fresnel for dielectrics and conductors, Schlick's approximation, and the
consequences that matter on set: two-surface glass, screen contrast under a reflected card and
the Brewster angle. Standard library only.

    python fresnel.py table --ior 1.5
    python fresnel.py table --ior 1.5 --angles 0,45,80 --json
    python fresnel.py conductor --n 1.5 --k 3.0
    python fresnel.py floor --ior 1.5 --camera-elevation 10,20,45
    python fresnel.py screen --ui 0.8 --black 0.005 --card 4 --surfaces 1
"""
from __future__ import annotations

import argparse
import cmath
import json
import math
import sys


def _cos(angle_deg: float) -> float:
    if not 0.0 <= angle_deg <= 90.0:
        raise ValueError(f"incidence angle must be 0 to 90 degrees, got {angle_deg}")
    return math.cos(math.radians(angle_deg))


def f0_from_ior(ior: float, outside: float = 1.0) -> float:
    """Reflectance at normal incidence."""
    return ((ior - outside) / (ior + outside)) ** 2


def ior_from_f0(f0: float) -> float:
    if not 0.0 <= f0 < 1.0:
        raise ValueError("f0 must be in [0, 1)")
    root = math.sqrt(f0)
    return (1 + root) / (1 - root)


def dielectric_sp(angle_deg: float, ior: float, outside: float = 1.0) -> tuple[float, float]:
    """(Rs, Rp) for light arriving from a medium of index `outside` onto index `ior`."""
    if ior <= 0 or outside <= 0:
        raise ValueError("indices of refraction must be positive")
    eta = ior / outside
    ci = _cos(angle_deg)
    k = 1.0 - (1.0 - ci * ci) / (eta * eta)
    if k <= 0.0:
        return 1.0, 1.0  # total internal reflection
    ct = math.sqrt(k)
    rs = (ci - eta * ct) / (ci + eta * ct)
    rp = (eta * ci - ct) / (eta * ci + ct)
    return rs * rs, rp * rp


def dielectric(angle_deg: float, ior: float, outside: float = 1.0) -> float:
    rs, rp = dielectric_sp(angle_deg, ior, outside)
    return 0.5 * (rs + rp)


def conductor(angle_deg: float, n: float, k: float) -> float:
    """Unpolarised reflectance of a conductor with complex index n - ik, seen from air."""
    eta = complex(n, -k)
    ci = _cos(angle_deg)
    ct = cmath.sqrt(1 - (1 - ci * ci) / (eta * eta))
    rs = (ci - eta * ct) / (ci + eta * ct)
    rp = (eta * ci - ct) / (eta * ci + ct)
    return 0.5 * (abs(rs) ** 2 + abs(rp) ** 2)


def schlick(angle_deg: float, f0: float) -> float:
    return f0 + (1.0 - f0) * (1.0 - _cos(angle_deg)) ** 5


def brewster_deg(ior: float, outside: float = 1.0) -> float:
    return math.degrees(math.atan(ior / outside))


def pane(angle_deg: float, ior: float) -> float:
    """Total reflectance of a parallel-sided, non-absorbing pane in air (incoherent bounces)."""
    out = []
    for r in dielectric_sp(angle_deg, ior):
        out.append(1.0 if r >= 1.0 else 2 * r / (1 + r))
    return 0.5 * sum(out)


def screen_contrast(ui_white: float, ui_black: float, card: float, reflectance: float) -> dict:
    """Contrast of an emissive screen with a card of radiance `card` reflected in it (linear units)."""
    veil = reflectance * card
    return {
        "veil": veil,
        "contrast_clean": ui_white / ui_black if ui_black > 0 else None,
        "contrast_with_reflection": (ui_white + veil) / (ui_black + veil) if ui_black + veil > 0 else None,
    }


def _angles(text: str) -> list[float]:
    return [float(part) for part in text.split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("table", help="exact and Schlick reflectance against angle for a dielectric")
    p.add_argument("--ior", type=float, default=1.5)
    p.add_argument("--angles", default="0,15,30,45,56.3,60,70,75,80,85,89")
    p = sub.add_parser("conductor", help="reflectance of a metal from n and k at one wavelength")
    p.add_argument("--n", type=float, required=True)
    p.add_argument("--k", type=float, required=True)
    p.add_argument("--angles", default="0,30,45,60,70,80,85,89")
    p = sub.add_parser("floor", help="floor reflection strength against camera elevation")
    p.add_argument("--ior", type=float, default=1.5)
    p.add_argument("--camera-elevation", default="5,10,15,20,30,45")
    p = sub.add_parser("screen", help="screen contrast with a card reflected in the glass")
    p.add_argument("--ior", type=float, default=1.5)
    p.add_argument("--angle", type=float, default=0.0)
    p.add_argument("--ui", type=float, default=0.8, help="linear radiance of UI white")
    p.add_argument("--black", type=float, default=0.005, help="linear radiance of UI black")
    p.add_argument("--card", type=float, default=4.0, help="linear radiance of the reflected card")
    p.add_argument("--surfaces", type=int, choices=(1, 2), default=1,
                   help="1 for bonded cover glass, 2 for a separate pane with air behind")
    for each in sub.choices.values():
        each.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.command == "table":
            f0 = f0_from_ior(args.ior)
            rows = []
            for a in _angles(args.angles):
                rs, rp = dielectric_sp(a, args.ior)
                rows.append({"angle": a, "exact": dielectric(a, args.ior), "schlick": schlick(a, f0),
                             "s": rs, "p": rp})
            result = {"ior": args.ior, "f0": f0, "brewster_deg": brewster_deg(args.ior), "rows": rows}
        elif args.command == "conductor":
            f0 = conductor(0, args.n, args.k)
            result = {"n": args.n, "k": args.k, "f0": f0, "rows": [
                {"angle": a, "exact": conductor(a, args.n, args.k), "schlick": schlick(a, f0)}
                for a in _angles(args.angles)]}
        elif args.command == "floor":
            result = {"ior": args.ior, "rows": [
                {"camera_elevation": e, "incidence": 90 - e, "reflectance": dielectric(90 - e, args.ior)}
                for e in _angles(args.camera_elevation)]}
        else:
            r = dielectric(args.angle, args.ior) if args.surfaces == 1 else pane(args.angle, args.ior)
            result = {"reflectance": r, "rows": [screen_contrast(args.ui, args.black, args.card, r)]}
    except ValueError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    for key, value in result.items():
        if key != "rows":
            print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
    keys = list(result["rows"][0])
    print("  ".join(f"{k:>24}" for k in keys))
    for row in result["rows"]:
        print("  ".join(f"{row[k]:24.4f}" if row[k] is not None else f"{'none':>24}" for k in keys))
    return 0


if __name__ == "__main__":
    sys.exit(main())
