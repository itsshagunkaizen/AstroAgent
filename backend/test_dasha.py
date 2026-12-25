from datetime import datetime

import pytest

from app.astrology.chart import calculate_birth_chart
from app.astrology.locations import get_coordinates
from app.astrology.dasha import (
    DASHA_SEQUENCE,
    NAKSHATRA_SPAN,
    calculate_vimshottari_dasha,
)

BIRTH_DATETIME = "2007-06-08T16:08:00+05:30"


def test_known_profile_nakshatra_and_mahadasha_sequence():
    latitude, longitude = get_coordinates("Ambala, Haryana, India")
    chart = calculate_birth_chart(BIRTH_DATETIME, latitude, longitude)
    dasha = calculate_vimshottari_dasha(
        BIRTH_DATETIME, chart["planets"]["Moon"]["longitude"]
    )

    assert dasha["birth_nakshatra"] == "Purva Bhadrapada"
    assert dasha["nakshatra_lord"] == "Jupiter"
    assert 0 < dasha["balance_years_at_birth"] < 16
    assert [p["lord"] for p in dasha["periods"]] == [
        "Jupiter", "Saturn", "Mercury", "Ketu", "Venus", "Sun",
        "Moon", "Mars", "Rahu", "Jupiter",
    ]
    assert dasha["periods"][0]["is_birth_balance"] is True

    for current, following in zip(dasha["periods"], dasha["periods"][1:]):
        assert current["end"] == following["start"]


def test_all_nakshatra_lords_follow_vimshottari_sequence():
    for index, (expected_lord, _) in enumerate(DASHA_SEQUENCE * 3):
        longitude = (index + 0.5) * NAKSHATRA_SPAN
        result = calculate_vimshottari_dasha(BIRTH_DATETIME, longitude)
        assert result["nakshatra_lord"] == expected_lord


def test_dasha_rejects_naive_datetime_and_invalid_longitude():
    with pytest.raises(ValueError, match="timezone"):
        calculate_vimshottari_dasha("2007-06-08T16:10:00", 322.7)
    for invalid in (-0.01, 360, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="longitude"):
            calculate_vimshottari_dasha(BIRTH_DATETIME, invalid)



def test_mahadasha_timeline_covers_exactly_120_years():
    latitude, longitude = get_coordinates("Ambala, Haryana, India")
    chart = calculate_birth_chart(BIRTH_DATETIME, latitude, longitude)
    moon = chart["planets"]["Moon"].get(
        "longitude_exact", chart["planets"]["Moon"]["longitude"]
    )

    dasha = calculate_vimshottari_dasha(BIRTH_DATETIME, moon)
    periods = dasha["periods"]

    assert sum(p["duration_years"] for p in periods) == pytest.approx(120.0)
    assert periods[-1]["lord"] == "Jupiter"
    assert periods[-1]["is_horizon_truncated"] is True

    for current, following in zip(periods, periods[1:]):
        assert current["end"] == following["start"]