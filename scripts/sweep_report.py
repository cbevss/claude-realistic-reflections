#!/usr/bin/env python3
"""Contact sheet and per-angle highlight statistics for a blender_sweep.py folder.

The numbers describe only pixels of the product (alpha above 0.99). They narrow the choice; they do
not make it: a frame can score well and still put a highlight across the logo.

    python sweep_report.py sweep --sheet sweep.jpg --json metrics.json

Requires NumPy and Pillow.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def metrics(rgba) -> dict:
    """Statistics of an 8-bit RGBA array, display-referred."""
    import numpy as np

    rgb = rgba[..., :3].astype(np.float64)[rgba[..., 3] > 252]
    if rgb.size == 0:
        raise ValueError("no opaque product pixels; render with a transparent film")
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722])
    return {
        "clipped_pct": float(100 * (rgb.max(axis=1) >= 250).mean()),
        "bright_pct": float(100 * (luma >= 128).mean()),
        "black_pct": float(100 * (luma < 8).mean()),
        "p95_minus_p5": float(np.percentile(luma, 95) - np.percentile(luma, 5)),
    }


def sheet(folder: Path, rows: list[dict], columns: int, background: int = 18):
    from PIL import Image, ImageDraw

    tiles = [Image.open(folder / row["file"]).convert("RGBA") for row in rows]
    width, height = tiles[0].size
    label = 34
    lines = (len(tiles) + columns - 1) // columns
    canvas = Image.new("RGB", (width * columns, (height + label) * lines), (background,) * 3)
    draw = ImageDraw.Draw(canvas)
    for index, (tile, row) in enumerate(zip(tiles, rows)):
        x, y = width * (index % columns), (height + label) * (index // columns)
        canvas.paste(tile, (x, y), tile)
        draw.text((x + 8, y + height + 4), f"rotation {row['rotation_deg']:g}", fill=(230, 230, 230))
        draw.text((x + 8, y + height + 18),
                  f"clip {row['clipped_pct']:.1f}%  bright {row['bright_pct']:.1f}%", fill=(150, 150, 150))
    return canvas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", help="output folder of blender_sweep.py")
    parser.add_argument("--sheet", help="image file for the contact sheet")
    parser.add_argument("--json", dest="json_out", help="metrics file")
    parser.add_argument("--columns", type=int, default=6)
    args = parser.parse_args(argv)
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        print("error: needs NumPy and Pillow: python -m pip install numpy pillow", file=sys.stderr)
        return 2
    folder = Path(args.folder)
    try:
        manifest = json.loads((folder / "sweep.json").read_text(encoding="utf-8"))
        rows = [{**f, **metrics(np.asarray(Image.open(folder / f["file"]).convert("RGBA")))}
                for f in manifest["frames"]]
    except (OSError, ValueError, KeyError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    print(f"{'rotation':>8} {'clipped%':>9} {'bright%':>8} {'black%':>7} {'p95-p5':>7}")
    for row in rows:
        print(f"{row['rotation_deg']:8.1f} {row['clipped_pct']:9.2f} {row['bright_pct']:8.2f} "
              f"{row['black_pct']:7.2f} {row['p95_minus_p5']:7.1f}")
    if args.sheet:
        image = sheet(folder, rows, args.columns)
        Path(args.sheet).parent.mkdir(parents=True, exist_ok=True)
        image.save(args.sheet, quality=90)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
