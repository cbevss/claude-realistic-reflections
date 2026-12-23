#!/usr/bin/env python3
"""Check a render of a highlight stripe against the edges that were asked for.

Reads a transparent-film PNG of an upright cylinder, finds the silhouette from alpha and the bright
run from luminance on one row, and reports both edges as fractions of the half-width.

    python measure_stripe.py stripe.png --expect -0.75 -0.55 --tolerance 0.02

Requires NumPy and Pillow.
"""
from __future__ import annotations

import argparse
import json
import sys


def stripe_edges(rgba, row: float = 0.5) -> list[tuple[float, float]]:
    """Bright runs on one row as (from, to) fractions of the silhouette half-width, sub-pixel."""
    import numpy as np

    line = rgba[int(round(row * (rgba.shape[0] - 1)))]
    alpha = line[:, 3].astype(np.float64) / 255.0
    inside = np.nonzero(alpha > 0.02)[0]
    if inside.size == 0:
        raise ValueError("no product on this row")
    # Partial edge pixels contribute their coverage, so the silhouette is sub-pixel accurate.
    first, last = inside[0], inside[-1]
    left = first + 1 - alpha[first]
    right = last + alpha[last]
    centre, half = (left + right) / 2, (right - left) / 2
    luma = (line[:, :3] @ np.array([0.2126, 0.7152, 0.0722])) * (alpha > 0.99)
    peak = luma.max()
    if peak < 16:
        return []
    level = peak / 2
    bright = luma >= level
    runs, x = [], 0
    while x < bright.size:
        if not bright[x]:
            x += 1
            continue
        start = x
        while x < bright.size and bright[x]:
            x += 1
        stop = x - 1
        a = start - (luma[start] - level) / max(luma[start] - luma[start - 1], 1e-9) if start else start
        b = stop + (luma[stop] - level) / max(luma[stop] - luma[stop + 1], 1e-9) if stop + 1 < bright.size else stop
        # Pixel i covers [i, i + 1], so its centre is at i + 0.5.
        runs.append((float((a + 0.5 - centre) / half), float((b + 0.5 - centre) / half)))
    return runs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image")
    parser.add_argument("--expect", type=float, nargs=2, metavar=("FROM", "TO"), action="append", required=True,
                        help="repeat for several stripes")
    parser.add_argument("--row", type=float, default=0.5, help="row as a fraction of image height")
    parser.add_argument("--tolerance", type=float, default=0.02)
    args = parser.parse_args(argv)
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        print("error: needs NumPy and Pillow: python -m pip install numpy pillow", file=sys.stderr)
        return 2
    try:
        runs = stripe_edges(np.asarray(Image.open(args.image).convert("RGBA")), args.row)
    except (OSError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    results, ok = [], len(runs) >= len(args.expect)
    for wanted in args.expect:
        best = min(runs, key=lambda r: abs(r[0] - wanted[0]) + abs(r[1] - wanted[1]), default=None)
        error = None if best is None else max(abs(best[0] - wanted[0]), abs(best[1] - wanted[1]))
        ok = bool(ok and error is not None and error <= args.tolerance)
        results.append({"expected": wanted, "measured": None if best is None else [round(v, 4) for v in best],
                        "max_error": None if error is None else round(error, 4)})
    print(json.dumps({"pass": bool(ok), "tolerance": args.tolerance, "stripes": results}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
