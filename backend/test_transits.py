import pytest
from app.astrology.transits import calculate_transits
def test_transits_returns_all_nine_planets_and_valid_houses():
    result = calculate_transits(
        "2026-10-16T10:00:00+00:00",
        45.0
    )
    assert result["ayanamsha"] == "Lahiri"
    assert result["house_method"].startswith("Whole sign")
    assert len(result["planets"]) == 9
    assert {"Sun", "Moon", "Mars", "Mercury", "Jupiter",
            "Venus", "Saturn", "Rahu", "Ketu"} == set(result["planets"])
    for planet in result["planets"].values():
        assert 0 <= planet["longitude_exact"] < 360
        assert planet["sign"]
        assert planet["nakshatra"]
        assert 1 <= planet["pada"] <= 4
        assert 1 <= planet["whole_sign_house_from_natal_lagna"] <= 12
        assert isinstance(planet["retrograde"], bool)
def test_transits_reject_naive_datetime():
    with pytest.raises(ValueError, match="timezone offset"):
        calculate_transits("2026-10-16T10:00:00", 45.0)
def test_transits_reject_invalid_ascendant():
    with pytest.raises(ValueError, match="between 0 and 360"):
        calculate_transits("2026-10-16T10:00:00+00:00", 360.0)
