import json
import math

import pytest

import fresnel


@pytest.mark.parametrize("angle,expected", [(0, 0.0400), (45, 0.0502), (70, 0.1710)])
def test_glass_matches_values_measured_in_cycles(angle, expected):
    # A black Principled BSDF, IOR 1.5, under a white world in Blender 5.3.1 read 0.04, 0.0502 and 0.171.
    assert fresnel.dielectric(angle, 1.5) == pytest.approx(expected, abs=5e-4)


def test_brewster_angle_has_no_p_reflection():
    angle = fresnel.brewster_deg(1.5)
    assert angle == pytest.approx(56.31, abs=0.01)
    assert fresnel.dielectric_sp(angle, 1.5)[1] == pytest.approx(0, abs=1e-12)


def test_grazing_and_total_internal_reflection():
    assert fresnel.dielectric(90, 1.5) == pytest.approx(1.0)
    assert fresnel.dielectric(60, 1.0, outside=1.5) == 1.0  # beyond the 41.8 degree critical angle


def test_f0_and_ior_round_trip():
    assert fresnel.f0_from_ior(1.5) == pytest.approx(0.04)
    assert fresnel.ior_from_f0(0.04) == pytest.approx(1.5)


def test_schlick_is_exact_at_both_ends_and_close_between():
    assert fresnel.schlick(0, 0.04) == pytest.approx(0.04)
    assert fresnel.schlick(90, 0.04) == pytest.approx(1.0)
    worst = max(abs(fresnel.schlick(a, 0.04) - fresnel.dielectric(a, 1.5)) for a in range(91))
    assert 0.01 < worst < 0.04


@pytest.mark.parametrize("angle", [0, 30, 60, 85])
def test_conductor_without_extinction_equals_dielectric(angle):
    assert fresnel.conductor(angle, 1.5, 0.0) == pytest.approx(fresnel.dielectric(angle, 1.5))


def test_conductor_normal_incidence_closed_form():
    n, k = 1.5, 3.0
    assert fresnel.conductor(0, n, k) == pytest.approx(((n - 1) ** 2 + k * k) / ((n + 1) ** 2 + k * k))


def test_pane_counts_both_surfaces():
    assert fresnel.pane(0, 1.5) == pytest.approx(2 * 0.04 / 1.04)


def test_screen_contrast_veil():
    result = fresnel.screen_contrast(0.8, 0.005, 4.0, 0.04)
    assert result["veil"] == pytest.approx(0.16)
    assert result["contrast_clean"] == pytest.approx(160)
    assert result["contrast_with_reflection"] == pytest.approx(0.96 / 0.165)


def test_bad_angle_is_rejected():
    with pytest.raises(ValueError):
        fresnel.dielectric(95, 1.5)
    assert fresnel.main(["table", "--angles", "95"]) == 2


def test_cli_json(capsys):
    assert fresnel.main(["floor", "--camera-elevation", "10,45", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)["rows"]
    assert rows[0]["reflectance"] > 7 * rows[1]["reflectance"]
    assert math.isclose(rows[0]["incidence"], 80)
