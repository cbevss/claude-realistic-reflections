"""Headless browser probes. Skipped without Node.js, installed node_modules and a Chrome channel."""
import json
import shutil
import subprocess

import pytest

from conftest import ROOT

EXAMPLE = ROOT / "examples" / "intermediate"

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not (EXAMPLE / "node_modules" / "playwright-core").is_dir(),
    reason="Node.js or the example's node_modules not available")


def test_probes(tmp_path):
    done = subprocess.run([shutil.which("node"), str(EXAMPLE / "capture.mjs"), "--out", str(tmp_path)],
                          capture_output=True, text=True, timeout=600)
    if done.returncode and "Chromium distribution" in done.stderr:
        pytest.skip("no Chrome channel installed")
    assert done.returncode == 0, done.stderr[-3000:]
    probes = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))["probes"]
    assert probes["mirrorCentre"] == pytest.approx(188, abs=2)          # sRGB of radiance 0.5
    assert probes["dielectricCentre"] == pytest.approx(56, abs=2)       # sRGB of 0.04
    assert probes["columnAt40"] == pytest.approx(0.342, abs=0.02)       # sin(20 degrees)
    assert probes["reflectorLinearHalf"] == pytest.approx(124, abs=2)   # sRGB of 0.2, unchanged
    assert probes["reflectorDefault"] < 90 < 150 < probes["reflectorWhite"]
