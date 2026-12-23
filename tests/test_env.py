import json

import numpy as np
import pytest

import make_env
from conftest import ROOT


def test_pixel_layout_matches_blender():
    # Measured in Blender 5.3.1: world +X samples u = 0.5, +Y 0.25, -Y 0.75.
    assert make_env.pixel_uv(90, 0) == pytest.approx((0.5, 0.5))
    assert make_env.pixel_uv(180, 0)[0] == pytest.approx(0.25)
    assert make_env.pixel_uv(0, 0)[0] == pytest.approx(0.75)


def test_softbox_lands_where_asked():
    spec = {"horizon": [0, 0, 0], "zenith": [0, 0, 0], "floor": [0, 0, 0],
            "softboxes": [{"azimuth_deg": -70, "elevation_deg": 20, "width_deg": 20, "height_deg": 20, "radiance": 7}]}
    image = make_env.render_env(spec, 360)
    u, v = make_env.pixel_uv(-70, 20)
    assert image[int(v * 180), int(u * 360)] == pytest.approx([7, 7, 7])
    u, v = make_env.pixel_uv(110, -20)
    assert image[int(v * 180), int(u * 360)] == pytest.approx([0, 0, 0])


def test_hdr_round_trip(tmp_path):
    spec = json.loads((ROOT / "templates" / "env-studio.json").read_text(encoding="utf-8"))
    image = make_env.render_env(spec, 128)
    make_env.write_hdr(tmp_path / "nested" / "a.hdr", image)
    back = make_env.read_hdr(tmp_path / "nested" / "a.hdr")
    # RGBE keeps about 8 bits relative to the brightest channel.
    assert np.abs(back - image).max() <= image.max() / 200
    assert back.max() == pytest.approx(image.max(), rel=0.01)


def test_odd_width_rejected():
    with pytest.raises(ValueError):
        make_env.render_env({}, 17)
