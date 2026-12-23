import shutil
import subprocess
import sys

import numpy as np
import pytest
from PIL import Image

import blender_sweep
import measure_stripe
import sweep_report
from conftest import ROOT

SCRIPTS = ["fresnel.py", "anisotropy.py", "card_planner.py", "rig.py", "make_env.py", "blender_rig.py",
           "blender_sweep.py", "sweep_report.py", "measure_stripe.py", "contact_sheet.py"]


@pytest.mark.parametrize("name", SCRIPTS)
def test_help(name):
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / name), "--help"], capture_output=True, text=True)
    assert done.returncode == 0 and "usage" in done.stdout


def test_advanced_example_help():
    script = ROOT / "examples" / "advanced" / "run.py"
    done = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True)
    assert done.returncode == 0 and "usage" in done.stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")
def test_capture_help():
    script = ROOT / "examples" / "intermediate" / "capture.mjs"
    done = subprocess.run([shutil.which("node"), str(script), "--help"], capture_output=True, text=True)
    assert done.returncode == 0 and "usage" in done.stdout


def synthetic_cylinder():
    rgba = np.zeros((11, 200, 4), np.uint8)
    rgba[:, 50:150] = (0, 0, 0, 255)          # silhouette: centre 100, half-width 50
    rgba[:, 60:70, :3] = 200                  # -0.8 to -0.6
    return rgba


def test_measure_stripe_on_synthetic_image(tmp_path):
    runs = measure_stripe.stripe_edges(synthetic_cylinder())
    assert runs == [pytest.approx((-0.8, -0.6), abs=0.005)]
    Image.fromarray(synthetic_cylinder()).save(tmp_path / "a.png")
    assert measure_stripe.main([str(tmp_path / "a.png"), "--expect", "-0.8", "-0.6"]) == 0
    assert measure_stripe.main([str(tmp_path / "a.png"), "--expect", "-0.5", "-0.3"]) == 1


def test_sweep_metrics_ignore_transparent_pixels():
    rgba = np.zeros((10, 10, 4), np.uint8)
    rgba[..., :3] = 255
    rgba[:5, :, 3] = 255
    rgba[:5, :5, :3] = 0
    result = sweep_report.metrics(rgba)
    assert result["clipped_pct"] == 50 and result["black_pct"] == 50 and result["bright_pct"] == 50


def test_sweep_angles():
    assert blender_sweep.angles(0, 360, 4) == [0, 90, 180, 270]
    assert blender_sweep.angles(-30, 60, 3) == [-30, 0, 30]
    with pytest.raises(ValueError):
        blender_sweep.angles(0, 360, 0)


def test_sweep_report_writes_sheet(tmp_path):
    Image.new("RGBA", (40, 60), (90, 90, 90, 255)).save(tmp_path / "frame.png")
    (tmp_path / "sweep.json").write_text('{"frames": [{"rotation_deg": 0, "file": "frame.png"}]}', encoding="utf-8")
    assert sweep_report.main([str(tmp_path), "--sheet", str(tmp_path / "s.jpg"), "--json",
                              str(tmp_path / "m.json")]) == 0
    assert Image.open(tmp_path / "s.jpg").size == (240, 94)


def test_contact_sheet(tmp_path):
    import contact_sheet

    Image.new("RGB", (100, 200), (10, 10, 10)).save(tmp_path / "a.png")
    out = tmp_path / "c.jpg"
    assert contact_sheet.main(["--out", str(out), "--height", "100", f"a={tmp_path / 'a.png'}",
                               f"b={tmp_path / 'a.png'}"]) == 0
    assert Image.open(out).size == (106, 126)
    assert contact_sheet.main(["--out", str(out), "nolabel"]) == 2
