#!/usr/bin/env python3
"""Put labelled renders side by side for comparison.

    python contact_sheet.py --out compare.jpg --height 480 "HDRI only=a.png" "Card rig=b.png"

Requires Pillow.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("items", nargs="+", metavar="LABEL=IMAGE")
    parser.add_argument("--out", required=True)
    parser.add_argument("--height", type=int, default=480, help="height of each panel in pixels")
    args = parser.parse_args(argv)
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("error: needs Pillow: python -m pip install pillow", file=sys.stderr)
        return 2
    panels = []
    for item in args.items:
        label, sep, path = item.partition("=")
        if not sep:
            print(f"error: expected LABEL=IMAGE, got {item!r}", file=sys.stderr)
            return 2
        try:
            image = Image.open(path).convert("RGB")
        except OSError as problem:
            print(f"error: {problem}", file=sys.stderr)
            return 2
        width = round(image.width * args.height / image.height)
        panels.append((label, image.resize((width, args.height), Image.LANCZOS)))
    gap, strip = 6, 26
    sheet = Image.new("RGB", (sum(p.width for _, p in panels) + gap * (len(panels) - 1), args.height + strip),
                      (40, 40, 40))
    draw = ImageDraw.Draw(sheet)
    x = 0
    for label, panel in panels:
        sheet.paste(panel, (x, strip))
        draw.text((x + 8, 7), label, fill=(235, 235, 235))
        x += panel.width + gap
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out, quality=90)
    return 0


if __name__ == "__main__":
    sys.exit(main())
