
from app.astrology.chart import (
    calculate_birth_chart,
    describe_longitude,
)


def test_nakshatra_pada_boundary():
    # Exact 40-degree boundary begins Rohini, Pada 1.
    result = describe_longitude(40.0)

    assert result["nakshatra"] == "Rohini"
    assert result["pada"] == 1


def test_longitude_wraps_at_360_degrees():
    zero = describe_longitude(0.0)
    full_circle = describe_longitude(360.0)

    assert zero["sign"] == full_circle["sign"]
    assert zero["nakshatra"] == full_circle["nakshatra"]
    assert zero["pada"] == full_circle["pada"]


def test_birth_chart_has_expected_structure():
    chart = calculate_birth_chart(
        local_birth_datetime="2007-06-08T16:08:00+05:30",
        latitude=30.3782,
        longitude=76.7767,
    )

    assert chart["ascendant"]["sign"] == "Libra"
    assert chart["ascendant"]["nakshatra"] == "Swati"
    assert chart["ascendant"]["pada"] == 2

    assert set(chart["planets"]) == {
        "Sun", "Moon", "Mars", "Mercury", "Jupiter",
        "Venus", "Saturn", "Rahu", "Ketu",
    }

    for planet in chart["planets"].values():
        assert 1 <= planet["whole_sign_house"] <= 12
        assert 1 <= planet["pada"] <= 4


def test_rahu_and_ketu_are_opposite():
    chart = calculate_birth_chart(
        local_birth_datetime="2007-06-08T16:08:00+05:30",
        latitude=30.3782,
        longitude=76.7767,
    )

    rahu = chart["planets"]["Rahu"]["longitude_exact"]
    ketu = chart["planets"]["Ketu"]["longitude_exact"]

    difference = (ketu - rahu) % 360
    assert abs(difference - 180) < 1e-8

def test_whole_sign_house_mapping():
    chart = calculate_birth_chart(
        local_birth_datetime="2007-06-08T16:08:00+05:30",
        latitude=30.3782,
        longitude=76.7767,
    )

    # Libra ascendant: Libra is house 1, Scorpio house 2, ...
    expected_signs = [
        "Libra", "Scorpio", "Sagittarius", "Capricorn",
        "Aquarius", "Pisces", "Aries", "Taurus",
        "Gemini", "Cancer", "Leo", "Virgo",
    ]

    assert chart["ascendant"]["sign"] == "Libra"

    for house_number, expected_sign in enumerate(expected_signs, start=1):
        assert chart["house_signs"][str(house_number)] == expected_sign

    for planet in chart["planets"].values():
        expected_house = (
            (int(planet["longitude"] // 30) - 6) % 12
        ) + 1
        assert planet["whole_sign_house"] == expected_house
