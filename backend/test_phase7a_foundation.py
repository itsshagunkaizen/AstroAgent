import pytest

from app.astrology.advanced import (
    build_varga_chart,
    calculate_kp_chart,
    divisional_sign,
)


def test_kp_returns_all_twelve_cusps():
    chart = calculate_kp_chart(
        "2007-06-08T16:10:00+05:30",
        30.3782,
        76.7767,
    )

    cusps = chart["cusps"]

    assert len(cusps) == 12
    assert [c["house"] for c in cusps] == list(range(1, 13))


def test_varga_exact_longitude_without_rounded_value():
    chart = {
        "ascendant": {"longitude_exact": 193.247499},
        "planets": {
            "Sun": {"longitude_exact": 53.5}
        },
    }

    result = build_varga_chart(chart, [1, 9, 10, 24])

    assert result["D1"]["placements"]["Sun"]["sign"] == "Taurus"
    assert result["D1"]["placements"]["Sun"]["house"] == 8


def test_varga_rounded_longitude_fallback():
    chart = {
        "ascendant": {"longitude": 190.0},
        "planets": {
            "Sun": {"longitude": 35.0}
        },
    }

    result = build_varga_chart(chart, [1])

    assert result["D1"]["placements"]["Sun"]["sign"] == "Taurus"


@pytest.mark.parametrize(
    "division",
    [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60],
)
def test_divisional_whole_sign_houses(division):
    chart = {
        "ascendant": {"longitude_exact": 193.247499},
        "planets": {
            "Sun": {"longitude_exact": 53.5},
            "Moon": {"longitude_exact": 332.0},
            "Mars": {"longitude_exact": 355.0},
        },
    }

    result = build_varga_chart(chart, [division])
    placements = result[f"D{division}"]["placements"]

    assert placements["Ascendant"]["house"] == 1

    asc = placements["Ascendant"]["sign_index"]

    for position in placements.values():
        assert 1 <= position["house"] <= 12
        assert position["house"] == (
            (position["sign_index"] - asc) % 12
        ) + 1
