import pytest

import anisotropy as an


@pytest.mark.parametrize("model", an.MODELS)
def test_round_trip(model):
    at, ab = an.alphas(model, 0.4, 0.6)
    roughness, amount, exact = an.parameters(model, at, ab)
    assert exact and roughness == pytest.approx(0.4) and amount == pytest.approx(0.6)


@pytest.mark.parametrize("model", an.MODELS)
def test_isotropic_is_the_same_everywhere(model):
    assert an.alphas(model, 0.3, 0.0) == pytest.approx((0.09, 0.09))


def test_brushed_collar_values_used_by_the_three_example():
    result = an.convert("blender", "gltf", 0.32, 0.85)
    assert result["roughness"] == pytest.approx(0.2228, abs=5e-4)
    assert result["anisotropy"] == pytest.approx(0.4124, abs=5e-4)
    assert an.alphas("gltf", result["roughness"], result["anisotropy"]) == pytest.approx(
        an.alphas("blender", 0.32, 0.85))


def test_unreachable_target_is_reported():
    # glTF can stretch far further than Blender's 10:1 aspect limit.
    assert an.convert("gltf", "blender", 0.1, 1.0)["exact"] is False


def test_out_of_range():
    with pytest.raises(ValueError):
        an.alphas("blender", 1.2, 0)
