#!/usr/bin/env python3
"""Convert roughness and anisotropy between Blender Cycles, glTF / Three.js and Filament.

The same pair of numbers gives a different highlight in each, because each maps them to the two
GGX widths (alpha along the tangent, alpha along the bitangent) differently:

  blender   alpha = r^2; aspect = sqrt(1 - 0.9 a); at = alpha / aspect; ab = alpha * aspect
  gltf      at = mix(alpha, 1, a^2); ab = alpha          (KHR_materials_anisotropy, Three.js)
  filament  at = alpha (1 + a); ab = alpha (1 - a)

Standard library only.

    python anisotropy.py --from blender --roughness 0.35 --anisotropy 0.8 --to gltf
"""
from __future__ import annotations

import argparse
import json
import math
import sys

MODELS = ("blender", "gltf", "filament")


def alphas(model: str, roughness: float, anisotropy: float) -> tuple[float, float]:
    """(alpha_tangent, alpha_bitangent) for one renderer's parameters."""
    if not 0 <= roughness <= 1 or not 0 <= anisotropy <= 1:
        raise ValueError("roughness and anisotropy must be in [0, 1]")
    alpha = roughness * roughness
    if model == "blender":
        aspect = math.sqrt(1 - 0.9 * anisotropy)
        return alpha / aspect, alpha * aspect
    if model == "gltf":
        s = anisotropy * anisotropy
        return alpha * (1 - s) + s, alpha
    if model == "filament":
        return alpha * (1 + anisotropy), alpha * (1 - anisotropy)
    raise ValueError(f"unknown model {model!r}")


def parameters(model: str, at: float, ab: float) -> tuple[float, float, bool]:
    """(roughness, anisotropy, exact) that reproduce the widths, clamped to what the model allows."""
    if ab > at:
        raise ValueError("expects alpha_tangent >= alpha_bitangent; rotate the tangent by 90 degrees")
    exact = True
    if model == "blender":
        alpha = math.sqrt(at * ab)
        a = 0.0 if at == 0 else (1 - ab / at) / 0.9
    elif model == "gltf":
        alpha = ab
        a = 0.0 if alpha >= 1 else math.sqrt(max(0.0, (at - alpha) / (1 - alpha)))
    elif model == "filament":
        alpha = 0.5 * (at + ab)
        a = 0.0 if alpha == 0 else (at - ab) / (2 * alpha)
    else:
        raise ValueError(f"unknown model {model!r}")
    if a > 1 + 1e-12 or alpha > 1 + 1e-12:
        exact = False
    return math.sqrt(min(alpha, 1.0)), min(max(a, 0.0), 1.0), exact


def convert(source: str, target: str, roughness: float, anisotropy: float) -> dict:
    at, ab = alphas(source, roughness, anisotropy)
    r, a, exact = parameters(target, at, ab)
    return {"from": source, "to": target, "alpha_tangent": at, "alpha_bitangent": ab,
            "roughness": r, "anisotropy": a, "exact": exact}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="source", choices=MODELS, required=True)
    parser.add_argument("--to", dest="target", choices=MODELS, required=True)
    parser.add_argument("--roughness", type=float, required=True)
    parser.add_argument("--anisotropy", type=float, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = convert(args.source, args.target, args.roughness, args.anisotropy)
    except ValueError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{args.target}: roughness {result['roughness']:.4f}  anisotropy {result['anisotropy']:.4f}"
              f"  (alpha_t {result['alpha_tangent']:.4f}, alpha_b {result['alpha_bitangent']:.4f})"
              + ("" if result["exact"] else "  CLAMPED: the target cannot reach these widths"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
