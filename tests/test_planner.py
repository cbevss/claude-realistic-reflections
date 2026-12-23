import json
import math

import pytest

import card_planner as cp


def reflected_hit(phi, radius, camera_distance, card):
    """Trace the camera ray off the cylinder at phi and return where it crosses the card's chord (0..1)."""
    hit = cp.card_point(phi, radius, camera_distance, 50.0)
    px, py = radius * math.sin(phi), -radius * math.cos(phi)
    dx, dy = hit["x"] - px, hit["y"] - py
    (ax, ay), (bx, by) = card["edges_xy"]
    ex, ey = bx - ax, by - ay
    return ((px - ax) * dy - (py - ay) * dx) / (ex * dy - ey * dx)


@pytest.mark.parametrize("fraction", [-0.95, -0.4, 0.0, 0.3, 0.9])
def test_screen_fraction_inverse(fraction):
    phi = cp.normal_azimuth(fraction, 0.04, 0.8)
    assert cp.screen_fraction(phi, 0.04, 0.8) == pytest.approx(fraction, abs=1e-9)


def test_silhouette_is_fraction_one():
    assert cp.screen_fraction(math.acos(0.04 / 0.8), 0.04, 0.8) == pytest.approx(1.0)


def test_stripe_edges_reflect_onto_card_edges():
    card = cp.plan_stripe(0.04, 0.8, -0.75, -0.55, 0.6)
    for fraction, expected in ((-0.75, 0.0), (-0.55, 1.0)):
        phi = cp.normal_azimuth(fraction, 0.04, 0.8)
        assert reflected_hit(phi, 0.04, 0.8, card) == pytest.approx(expected, abs=1e-6)


def test_distant_camera_and_card_give_double_angle():
    point = cp.card_point(math.radians(30), 0.04, 1e5, 1e4)
    assert point["azimuth_deg"] == pytest.approx(60, abs=0.01)


def test_height_stretch_matches_path_lengths():
    card = cp.plan_stripe(0.04, 0.8, -0.1, 0.1, 0.6, z0=0.0, z1=0.2)
    # Head-on: the camera is 0.76 m from the surface and the card 0.56 m behind it.
    assert card["height"] == pytest.approx(0.2 * (0.76 + 0.56) / 0.76, rel=2e-3)


def test_flat_face_head_on_needs_a_card_behind_the_camera():
    plan = cp.plan_face((0, 0, 0), (0, -1, 0), 0.1, 0.2, (0, -1, 0), 2.0)
    # Image-method: total path 1 + 2, so the card is three times the face.
    assert plan["centre"] == pytest.approx([0, -2, 0], abs=1e-9)
    assert plan["width"] == pytest.approx(0.3)
    assert plan["height"] == pytest.approx(0.6)


def test_cli_accepts_vectors_that_start_with_a_minus(capsys):
    left = ["face", "--centre", "0,0,0.1", "--normal", "0,-1,0", "--width", "0.07", "--height", "0.15",
            "--camera", "-0.3,-0.8,0.2", "--card-distance", "0.7"]
    assert cp.main(left) == 0
    # A camera to the left sees the right of the set.
    assert json.loads(capsys.readouterr().out)["centre"][0] > 0


def test_camera_behind_face_is_rejected():
    with pytest.raises(ValueError):
        cp.plan_face((0, 0, 0), (0, 1, 0), 0.1, 0.1, (0, -1, 0), 1.0)


@pytest.mark.parametrize("roughness,expected", [(0.1, 1.47), (0.2, 5.90), (0.3, 13.26), (0.4, 23.52)])
def test_blur_width(roughness, expected):
    # Cycles 5.3.1 measured 1.6, 6.01, 13.17 and 23.7 degrees with a 0.43 degree source.
    assert cp.blur_fwhm_deg(roughness) == pytest.approx(expected, abs=0.01)


@pytest.mark.parametrize("spread,radiance", [(180, 3.1831), (150, 4.9027), (120, 8.0503), (90, 14.8326),
                                             (60, 34.19), (45, 61.2835), (30, 138.6889)])
def test_area_light_radiance_matches_cycles(spread, radiance):
    # Mirror pixel values rendered in Blender 5.3.1 for a 10 W, 1 x 1 m area light.
    assert cp.area_light_radiance(10, 1, 1, spread) == pytest.approx(radiance, rel=2e-4)


def test_power_round_trip():
    power = cp.power_for_radiance(5.0, 0.2, 0.6, 90)
    assert cp.area_light_radiance(power, 0.2, 0.6, 90) == pytest.approx(5.0)


@pytest.mark.parametrize("args", [(0.04, 0.8, -1.2, 0, 0.6), (0.04, 0.8, 0.5, 0.2, 0.6), (0.04, 0.8, -0.5, 0, 0.03)])
def test_impossible_stripes_are_rejected(args):
    with pytest.raises(ValueError):
        cp.plan_stripe(*args)


def test_floor_limit():
    card = cp.plan_stripe(0.04, 0.8, -0.1, 0.1, 0.6, camera_height=0.14)
    # Head-on: 0.76 m to the surface, 0.56 m on to the card.
    assert card["floor_limit_z"] == pytest.approx(0.14 * 0.56 / 1.32, rel=2e-3)
