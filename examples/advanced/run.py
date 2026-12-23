#!/usr/bin/env python3
"""Render the hero comparison, the device comparison and the rotation sweep of this example.

    python examples/advanced/run.py --out out

Needs Blender on PATH, or BLENDER_CMD naming a launcher command, plus NumPy and Pillow.
"""
from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS, TEMPLATES = ROOT / "scripts", ROOT / "templates"


def blender_command() -> list[str]:
    launcher = shlex.split(os.environ.get("BLENDER_CMD", ""), posix=os.name != "nt")
    if launcher:
        return [part.strip('"') for part in launcher]
    found = shutil.which("blender")
    if not found:
        sys.exit("error: Blender not found; put it on PATH or set BLENDER_CMD")
    return [found, "-b", "-t", "4"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument("--samples", type=int, default=64, help="hero samples; the sweep uses half")
    parser.add_argument("--steps", type=int, default=8, help="sweep steps")
    args = parser.parse_args()
    launcher, out = blender_command(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def python(script: str, *rest) -> None:
        subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, rest)], check=True)

    def blender(script: str, *rest) -> None:
        subprocess.run([*launcher, "--factory-startup", "--python-exit-code", "1", "--python",
                        str(SCRIPTS / script), "--", *map(str, rest)], check=True, stdout=subprocess.DEVNULL)

    def hero(name: str, preset: str, subject: str, *rest) -> None:
        blender("blender_rig.py", "--preset", TEMPLATES / preset, "--subject", subject, "--width", 720,
                "--height", 900, "--samples", args.samples, "--floor", "fade", "--render", out / f"{name}.png", *rest)
        print(f"rendered {name}.png", flush=True)

    environment = TEMPLATES / "env-studio.json"
    python("make_env.py", environment, "--out", out / "studio.hdr")
    only_env = ("--no-cards", "--hdr", out / "studio.hdr")
    hero("bottle_rig", "rig-hero-gloss.json", "bottle", "--save", out / "bottle_rig.blend")
    hero("bottle_hdri", "rig-hero-gloss.json", "bottle", *only_env)
    hero("bottle_eevee", "rig-hero-gloss.json", "bottle", "--engine", "eevee")
    hero("device_rig", "rig-device-screen.json", "device")
    hero("device_hdri", "rig-device-screen.json", "device", *only_env)
    python("contact_sheet.py", "--out", out / "compare.jpg", "--height", 600,
           f"Environment only={out / 'bottle_hdri.png'}", f"Card rig, Cycles={out / 'bottle_rig.png'}",
           f"Card rig, EEVEE={out / 'bottle_eevee.png'}")
    python("contact_sheet.py", "--out", out / "device.jpg", "--height", 600,
           f"Environment only={out / 'device_hdri.png'}", f"Card rig, Cycles={out / 'device_rig.png'}")
    blender("blender_sweep.py", "--env", environment, "--out", out / "sweep", "--steps", args.steps,
            "--samples", max(1, args.samples // 2))
    python("sweep_report.py", out / "sweep", "--sheet", out / "sweep.jpg", "--columns", 4,
           "--json", out / "sweep.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
