#!/usr/bin/env python3
"""Generate a studio environment as a Radiance .hdr file from a JSON list of softboxes.

Azimuths are camera-relative, matching card_planner.py, for a camera on the -Y side in Blender:
0 is behind the camera, +90 screen right, 180 behind the product. The image follows Blender's
equirectangular layout (u = 0.5 - atan2(y, x) / 2pi, top row is +Z).

    python make_env.py ../templates/env-studio.json --out studio.hdr --width 1024

Requires NumPy.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def _numpy():
    try:
        import numpy
    except ImportError:
        sys.exit("make_env.py needs NumPy: python -m pip install numpy")
    return numpy


def pixel_uv(azimuth_deg: float, elevation_deg: float) -> tuple[float, float]:
    """(u from the left, v from the top) of a camera-relative direction."""
    return (0.75 - azimuth_deg / 360.0) % 1.0, 0.5 - elevation_deg / 180.0


def render_env(spec: dict, width: int = 1024):
    """Float32 array (height, width, 3), top row first."""
    np = _numpy()
    if width < 16 or width % 2:
        raise ValueError("width must be an even number of at least 16")
    height = width // 2
    u = (np.arange(width) + 0.5) / width
    v = (np.arange(height) + 0.5) / height
    azimuth = np.radians((0.75 - u) * 360.0)[None, :]
    elevation = np.radians((0.5 - v) * 180.0)[:, None]
    dirs = np.stack(np.broadcast_arrays(np.sin(azimuth) * np.cos(elevation),
                                        -np.cos(azimuth) * np.cos(elevation),
                                        np.sin(elevation)), axis=-1)
    zenith = np.array(spec.get("zenith", [0.02] * 3), dtype=np.float64)
    horizon = np.array(spec.get("horizon", [0.02] * 3), dtype=np.float64)
    floor = np.array(spec.get("floor", [0.005] * 3), dtype=np.float64)
    z = dirs[..., 2:3]
    image = np.where(z >= 0, horizon + (zenith - horizon) * np.clip(z, 0, 1),
                     horizon + (floor - horizon) * np.clip(-z * 4, 0, 1))
    for box in spec.get("softboxes", []):
        a, e = math.radians(box["azimuth_deg"]), math.radians(box.get("elevation_deg", 0))
        forward = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        right = np.array([math.cos(a), math.sin(a), 0.0])
        up = np.cross(right, forward)
        if up[2] < 0:
            up, right = -up, -right
        depth = dirs @ forward
        front = depth > 1e-6
        safe = np.where(front, depth, 1.0)
        # Gnomonic projection: the box is a real flat rectangle, so its edges stay straight in a mirror.
        x = (dirs @ right) / safe / math.tan(math.radians(box["width_deg"]) / 2)
        y = (dirs @ up) / safe / math.tan(math.radians(box["height_deg"]) / 2)
        feather = max(float(box.get("feather", 0.05)), 1e-6)
        mask = np.clip((1 - np.abs(x)) / (2 * feather), 0, 1) * np.clip((1 - np.abs(y)) / (2 * feather), 0, 1)
        mask = np.where(front, mask * mask * (3 - 2 * mask), 0.0)
        low, high = box.get("gradient", [1.0, 1.0])
        ramp = low + (high - low) * np.clip((y + 1) / 2, 0, 1)
        colour = np.array(box.get("color", [1, 1, 1]), dtype=np.float64) * float(box["radiance"])
        image = image + (mask * ramp)[..., None] * (colour - image)
    return image.astype(np.float32)


def write_hdr(path: Path, image) -> None:
    """Uncompressed Radiance RGBE."""
    np = _numpy()
    height, width, _ = image.shape
    rgb = np.maximum(image.astype(np.float64), 0.0)
    peak = rgb.max(axis=-1)
    mantissa, exponent = np.frexp(peak)
    live = peak > 1e-32
    scale = np.where(live, mantissa * 256.0 / np.where(live, peak, 1.0), 0.0)
    rgbe = np.zeros((height, width, 4), dtype=np.uint8)
    rgbe[..., :3] = np.clip(rgb * scale[..., None], 0, 255).astype(np.uint8)
    rgbe[..., 3] = np.where(live, exponent + 128, 0).astype(np.uint8)
    header = f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {height} +X {width}\n".encode("ascii")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(header + rgbe.tobytes())


def read_hdr(path: Path):
    """Read back the uncompressed files write_hdr produces."""
    np = _numpy()
    data = Path(path).read_bytes()
    head, _, rest = data.partition(b"\n\n")
    if not head.startswith(b"#?RADIANCE"):
        raise ValueError("not a Radiance file")
    size_line, _, body = rest.partition(b"\n")
    parts = size_line.split()
    height, width = int(parts[1]), int(parts[3])
    if len(body) != height * width * 4:
        raise ValueError("only uncompressed Radiance files written by this tool are supported")
    rgbe = np.frombuffer(body, dtype=np.uint8).reshape(height, width, 4)
    scale = np.where(rgbe[..., 3] > 0, np.ldexp(1.0, rgbe[..., 3].astype(np.int32) - 136), 0.0)
    return ((rgbe[..., :3] + 0.5) * scale[..., None] * (rgbe[..., 3:] > 0)).astype(np.float32)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spec", help="JSON environment description")
    parser.add_argument("--out", required=True)
    parser.add_argument("--width", type=int, default=1024)
    args = parser.parse_args(argv)
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        write_hdr(Path(args.out), render_env(spec, args.width))
    except (OSError, ValueError, KeyError) as problem:
        print(f"error: {problem!r}", file=sys.stderr)
        return 2
    print(f"wrote {args.out} ({args.width} x {args.width // 2})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
