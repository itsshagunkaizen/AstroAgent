import pytest
from app.astrology.advanced import build_varga_chart, calculate_numerology, draw_tarot, divisional_sign
from app.astrology.chart import calculate_birth_chart


def sample_chart():
    return calculate_birth_chart("2007-06-08T16:08:00+05:30", 30.3782, 76.7767)


def test_vargas_have_all_requested_planets_and_ascendant():
    result = build_varga_chart(sample_chart(), [1, 9, 10, 60])
    assert set(result) == {"D1", "D9", "D10", "D60"}
    assert "Moon" in result["D9"]["placements"]
    assert "Ascendant" in result["D1"]["placements"]
    assert result["D9"]["placements"]["Moon"]["division"] == 9


def test_divisional_chart_rejects_invalid_division():
    with pytest.raises(ValueError):
        divisional_sign(12, 0)


def test_numerology_calculates_repeatably():
    result = calculate_numerology("Shagun Jangra", "2007-06-08")
    assert result["birth_number"] == 8
    assert result["life_path"] == 5
    assert result["chaldean_name_number"] > 0


def test_tarot_is_valid_unique_and_discloses_simulation():
    result = draw_tarot("celtic_cross")
    assert len(result["cards"]) == 10
    assert len({card["card"] for card in result["cards"]}) == 10
    assert "simulated" in result["selection"]
    assert all(card["orientation"] in ("upright", "reversed") for card in result["cards"])


def test_tarot_rejects_unknown_spread():
    with pytest.raises(ValueError):
        draw_tarot("magic_spread")


def test_classical_varga_methods_are_explicit_and_cover_boundaries():
    # 0 degrees Aries begins in Aries for D1/D3/D9/D10/D60.
    assert divisional_sign(0.0, 1)["sign"] == "Aries"
    assert divisional_sign(0.0, 3)["sign"] == "Aries"
    assert divisional_sign(0.0, 9)["sign"] == "Aries"
    assert divisional_sign(0.0, 10)["sign"] == "Aries"
    assert divisional_sign(0.0, 60)["sign"] == "Aries"
    assert "D2 Hora" in divisional_sign(0.0, 2)["method"]
    assert divisional_sign(29.9, 30)["sign"] == "Libra"
    assert "Generic" in divisional_sign(12.0, 5)["method"]


def test_chart_preserves_unrounded_angles_and_exact_node_opposition():
    chart = sample_chart()
    assert "longitude_exact" in chart["ascendant"]
    assert "longitude_exact" in chart["midheaven"]
    rahu = chart["planets"]["Rahu"]["longitude_exact"]
    ketu = chart["planets"]["Ketu"]["longitude_exact"]
    assert abs(((ketu - rahu) % 360) - 180) < 1e-8
