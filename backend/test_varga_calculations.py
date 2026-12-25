import pytest

from app.astrology.advanced import divisional_sign


@pytest.mark.parametrize(
    "longitude, division, expected",
    [
        # D1 - Rashi
        (0.0, 1, "Aries"),
        (30.0, 1, "Taurus"),
        (359.99, 1, "Pisces"),

        # D2 - Hora
        (14.99, 2, "Leo"),
        (15.0, 2, "Cancer"),
        (44.99, 2, "Cancer"),
        (45.0, 2, "Leo"),

        # D3 - Drekkana
        (0.0, 3, "Aries"),
        (10.0, 3, "Leo"),
        (20.0, 3, "Sagittarius"),
        (40.0, 3, "Virgo"),

        # D4 - Chaturthamsa
        (0.0, 4, "Aries"),
        (7.5, 4, "Cancer"),
        (15.0, 4, "Libra"),
        (22.5, 4, "Capricorn"),

        # D7 - Saptamsa
        (0.0, 7, "Aries"),
        (30.0, 7, "Scorpio"),

        # D9 - Navamsa
        (0.0, 9, "Aries"),
        (4.0, 9, "Taurus"),
        (30.0, 9, "Capricorn"),
        (60.0, 9, "Libra"),
        (90.0, 9, "Cancer"),

        # D10 - Dasamsa
        (0.0, 10, "Aries"),
        (3.0, 10, "Taurus"),
        (30.0, 10, "Capricorn"),
        (33.0, 10, "Aquarius"),

        # D12 - Dwadashamsa
        (30.0, 12, "Taurus"),
        (32.5, 12, "Gemini"),

        # D16 - Shodashamsa
        (0.0, 16, "Aries"),
        (30.0, 16, "Leo"),
        (60.0, 16, "Sagittarius"),

        # D20 - Vimshamsa
        (0.0, 20, "Aries"),
        (30.0, 20, "Sagittarius"),
        (60.0, 20, "Leo"),

        # D24 - Siddhamsa
        (0.0, 24, "Leo"),
        (1.25, 24, "Virgo"),
        (30.0, 24, "Cancer"),
        (31.25, 24, "Leo"),

        # D27 - Bhamsa
        (0.0, 27, "Aries"),
        (30.0, 27, "Cancer"),
        (60.0, 27, "Libra"),
        (90.0, 27, "Capricorn"),

        # D30 - Odd signs
        (0.0, 30, "Aries"),
        (5.0, 30, "Aquarius"),
        (10.0, 30, "Sagittarius"),
        (18.0, 30, "Gemini"),
        (25.0, 30, "Libra"),

        # D30 - Even signs
        (30.0, 30, "Taurus"),
        (35.0, 30, "Virgo"),
        (42.0, 30, "Pisces"),
        (50.0, 30, "Capricorn"),
        (55.0, 30, "Scorpio"),

        # D40 - Khavedamsa
        (0.0, 40, "Aries"),
        (30.0, 40, "Libra"),

        # D45 - Akshavedamsa
        (0.0, 45, "Aries"),
        (30.0, 45, "Leo"),
        (60.0, 45, "Sagittarius"),
    ],
)
def test_varga_expected_sign(longitude, division, expected):
    result = divisional_sign(longitude, division)
    assert result["sign"] == expected


@pytest.mark.parametrize(
    "division",
    [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60],
)
def test_longitude_normalization(division):
    assert (
        divisional_sign(360.0, division)["sign"]
        == divisional_sign(0.0, division)["sign"]
    )

    assert (
        divisional_sign(-1.0, division)["sign"]
        == divisional_sign(359.0, division)["sign"]
    )


def test_d60_existing_convention():
    # Regression only: not independent classical validation.
    assert divisional_sign(0.0, 60)["sign"] == "Aries"
    assert divisional_sign(0.5, 60)["sign"] == "Taurus"
    assert divisional_sign(30.0, 60)["sign"] == "Libra"


def test_generic_mapping_is_disclosed():
    result = divisional_sign(12.0, 5)
    assert "Generic" in result["method"]


@pytest.mark.parametrize("division", [0, -1, 61, True, 9.5])
def test_invalid_divisions(division):
    with pytest.raises(ValueError):
        divisional_sign(12.0, division)
