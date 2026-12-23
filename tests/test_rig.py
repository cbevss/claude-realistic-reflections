import json
import math

import jsonschema
import pytest

import rig
from conftest import ROOT

PRESETS = sorted(ROOT.glob("templates/rig-*[!a].json"))
SCHEMA = json.loads((ROOT / "templates" / "rig.schema.json").read_text(encoding="utf-8"))


def test_presets_found():
    assert [p.name for p in PRESETS] == ["rig-device-screen.json", "rig-hero-gloss.json", "rig-stripe-check.json"]


@pytest.mark.parametrize("path", PRESETS, ids=lambda p: p.stem)
def test_preset_matches_schema_and_resolves(path):
    jsonschema.validate(json.loads(path.read_text(encoding="utf-8")), SCHEMA)
    resolved = rig.load(path)
    for card in resolved["cards"]:
        assert card["width"] > 0 and card["height"] > 0
        assert math.isclose(sum(c * c for c in card["normal"]), 1.0, rel_tol=1e-9)


def test_azimuth_convention():
    assert rig.direction(0, 0) == pytest.approx((0, -1, 0))
    assert rig.direction(90, 0) == pytest.approx((1, 0, 0))


def base(**card):
    return {"camera": {"location": [0, -1, 0]}, "cards": [{"name": "a", "type": "strip", "azimuth_deg": 0,
                                                            "distance": 1, "width": 1, "height": 1, **card}]}


@pytest.mark.parametrize("change", [
    {"distance": 0}, {"width": 0}, {"radiance": -1}, {"feather": 0.9}, {"type": "softbox"}, {"typo": 1},
    {"type": "flag", "radiance": 2}, {"type": "gradient"},
    {"type": "gradient", "gradient": {"axis": "u", "stops": [[0.8, 1], [0.2, 0]]}},
    {"face": {"centre": [0, 0, 0], "normal": [0, -1, 0], "width": 1, "height": 1}},
])
def test_bad_cards_are_rejected(change):
    with pytest.raises(rig.PresetError):
        rig.resolve(base(**change))


def test_flags_absorb_diffuse_light_and_emitters_default_to_reflection_only():
    assert rig.resolve(base())["cards"][0]["reflection_only"] is True
    assert rig.resolve(base(type="flag"))["cards"][0]["reflection_only"] is False


def test_camera_override_replans_the_cards():
    path = ROOT / "templates" / "rig-stripe-check.json"
    near, far = rig.load(path), rig.load(path, (0, -2, 0.1))
    assert far["camera"]["location"] == [0, -2, 0.1]
    assert near["cards"][0]["centre"] != far["cards"][0]["centre"]
    with pytest.raises(rig.PresetError):
        rig.load(path, (0.5, -0.8, 0.1))


def test_cli_reports_missing_file(tmp_path, capsys):
    assert rig.main([str(tmp_path / "none.json")]) == 2
    assert "cannot read" in capsys.readouterr().err
