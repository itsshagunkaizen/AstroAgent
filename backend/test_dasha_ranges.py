
import pytest

from app.dasha_retrieval import get_dasha_range


def period(lord, start, end, **extra):
    return {
        "lord": lord,
        "start": start,
        "end": end,
        **extra,
    }


CONTEXT = {
    "birth_details": {"timezone": "Asia/Kolkata"},
    "vimshottari_mahadasha": {
        "periods": [
            period(
                "Saturn",
                "2026-01-01T00:00:00+05:30",
                "2028-01-01T00:00:00+05:30",
                antardashas=[
                    {
                        "antardasha_lord": "Venus",
                        "start": "2026-01-01T00:00:00+05:30",
                        "end": "2027-06-01T00:00:00+05:30",
                        "pratyantardashas": [
                            {
                                "pratyantardasha_lord": "Venus",
                                "start": "2026-01-01T00:00:00+05:30",
                                "end": "2027-01-01T00:00:00+05:30",
                            },
                            {
                                "pratyantardasha_lord": "Sun",
                                "start": "2027-01-01T00:00:00+05:30",
                                "end": "2027-06-01T00:00:00+05:30",
                            },
                        ],
                    },
                    {
                        "antardasha_lord": "Sun",
                        "start": "2027-06-01T00:00:00+05:30",
                        "end": "2028-01-01T00:00:00+05:30",
                        "pratyantardashas": [
                            {
                                "pratyantardasha_lord": "Moon",
                                "start": "2027-06-01T00:00:00+05:30",
                                "end": "2028-01-01T00:00:00+05:30",
                            },
                        ],
                    },
                ],
            )
        ]
    },
}


def test_complete_annual_timeline():
    result = get_dasha_range(
        CONTEXT, "2027-01-01", "2028-01-01"
    )

    assert result["status"] == "calculated"
    assert result["period_count"] == 2
    assert result["coverage_gaps"] == []


def test_antardasha_transition():
    result = get_dasha_range(
        CONTEXT,
        "2027-05-01",
        "2027-07-01",
        level="antardasha",
    )

    assert [
        row["antardasha"] for row in result["periods"]
    ] == ["Venus", "Sun"]


def test_pratyantardasha_transition():
    result = get_dasha_range(
        CONTEXT, "2026-12-01", "2027-02-01"
    )

    assert [
        row["pratyantardasha"] for row in result["periods"]
    ] == ["Venus", "Sun"]


def test_mahadasha_only():
    result = get_dasha_range(
        CONTEXT,
        "2027-01-01",
        "2028-01-01",
        level="mahadasha",
    )

    assert result["period_count"] == 1
    assert result["periods"][0]["mahadasha"] == "Saturn"


def test_clipped_coverage():
    result = get_dasha_range(
        CONTEXT, "2027-02-01", "2027-03-01"
    )

    row = result["periods"][0]

    assert row["period_start"].startswith("2027-01-01")
    assert row["coverage_start"].startswith("2027-02-01")
    assert row["coverage_end"].startswith("2027-03-01")


def test_exclusive_end_boundary():
    result = get_dasha_range(
        CONTEXT, "2027-01-01", "2027-06-01"
    )

    assert result["period_count"] == 1
    assert result["periods"][0]["pratyantardasha"] == "Sun"


def test_partial_coverage():
    result = get_dasha_range(
        CONTEXT, "2027-12-01", "2028-02-01"
    )

    assert result["status"] == "partial_coverage"
    assert len(result["coverage_gaps"]) == 1


def test_outside_timeline():
    result = get_dasha_range(
        CONTEXT, "2030-01-01", "2031-01-01"
    )

    assert result["status"] == (
        "outside_or_missing_calculated_timeline"
    )
    assert result["period_count"] == 0


def test_reversed_range():
    with pytest.raises(ValueError):
        get_dasha_range(
            CONTEXT, "2028-01-01", "2027-01-01"
        )


def test_invalid_date():
    with pytest.raises(ValueError):
        get_dasha_range(
            CONTEXT, "2027-02-30", "2027-04-01"
        )


def test_invalid_level():
    with pytest.raises(ValueError):
        get_dasha_range(
            CONTEXT,
            "2027-01-01",
            "2028-01-01",
            level="invalid",
        )
