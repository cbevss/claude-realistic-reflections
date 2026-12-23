"""Renders in Blender. Skipped unless `blender` is on PATH or BLENDER_CMD names a launcher command."""
import json
import os
import shlex
import shutil
import subprocess

import pytest

from conftest import ROOT

COMMAND = shlex.split(os.environ.get("BLENDER_CMD", ""), posix=os.name != "nt") or (
    [shutil.which("blender"), "-b", "-t", "4"] if shutil.which("blender") else [])

pytestmark = pytest.mark.skipif(not COMMAND, reason="Blender not available")


def blender(script, *args):
    done = subprocess.run([*COMMAND, "--factory-startup", "--python-exit-code", "1", "--python",
                           str(ROOT / "scripts" / script), "--", *args], capture_output=True, text=True,
                          timeout=3000)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return done.stdout


def test_planned_stripes_land_within_one_percent(tmp_path):
    import measure_stripe

    image, report = tmp_path / "stripe.png", tmp_path / "report.json"
    blender("blender_rig.py", "--preset", str(ROOT / "templates" / "rig-stripe-check.json"), "--subject",
            "cylinder", "--width", "600", "--height", "800", "--samples", "16", "--view-transform", "Standard",
            "--transparent", "--render", str(image), "--report", str(report))
    assert measure_stripe.main([str(image), "--expect", "-0.75", "-0.55", "--expect", "0.8", "0.92",
                                "--tolerance", "0.01"]) == 0
    cards = json.loads(report.read_text(encoding="utf-8"))["cards"]
    assert [(c["visible_camera"], c["visible_diffuse"], c["visible_glossy"]) for c in cards] == [
        (False, False, True)] * 2


def test_existing_scene_keeps_its_settings_and_camera(tmp_path):
    from PIL import Image

    import measure_stripe

    preset = str(ROOT / "templates" / "rig-stripe-check.json")
    scene, image = tmp_path / "scene.blend", tmp_path / "rigged.png"
    blender("blender_rig.py", "--preset", preset, "--subject", "cylinder", "--no-cards", "--width", "300",
            "--height", "400", "--samples", "8", "--view-transform", "Standard", "--save", str(scene))
    blender("blender_rig.py", "--preset", preset, "--blend", str(scene), "--keep-camera", "--transparent",
            "--render", str(image))
    assert Image.open(image).size == (300, 400)
    assert measure_stripe.main([str(image), "--expect", "-0.75", "-0.55", "--expect", "0.8", "0.92"]) == 0
