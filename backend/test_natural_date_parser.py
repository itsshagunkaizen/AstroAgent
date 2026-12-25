
from datetime import date

import pytest

from app.date_parser import parse_date_request
from app.context_manager import build_inference_context
from test_dasha_ranges import CONTEXT


REFERENCE = date(2026, 12, 15)


@pytest.mark.parametrize(
    "question,start,end",
    [
        ("2027", "2027-01-01", "2028-01-01"),
        ("2027 to 2030", "2027-01-01", "2031-01-01"),
        ("2027 se 2030 tak", "2027-01-01", "2031-01-01"),
        ("December 2026 to May 2027", "2026-12-01", "2027-06-01"),
        ("aaj se 15 jan tak", "2026-12-15", "2027-01-16"),
        ("15 January 2027", "2027-01-15", "2027-01-16"),
        ("2027-01-15", "2027-01-15", "2027-01-16"),
        ("2028-02-29", "2028-02-29", "2028-03-01"),
    ],
)
def test_natural_date_parsing(question, start, end):
    result = parse_date_request(question, REFERENCE)

    assert result["status"] == "parsed"
    assert result["start"] == start
    assert result["end_exclusive"] == end


@pytest.mark.parametrize(
    "question",
    [
        "2027-02-30",
        "2030 to 2027",
        "31 February 2027",
    ],
)
def test_invalid_date_request(question):
    result = parse_date_request(question, REFERENCE)

    assert result["status"] == "invalid_date_request"


def test_no_date():
    assert parse_date_request(
        "Analyse my career", REFERENCE
    ) is None


def test_annual_inference_uses_exact_timeline():
    context = {
        **CONTEXT,
        "chart_status": "calculated",
        "calculation_datetime": "2026-12-15T10:00:00+05:30",
    }

    result = build_inference_context(
        context, "Analyse career in 2027"
    )

    timeline = result["requested_dasha_timeline"]

    assert timeline["status"] == "calculated"
    assert timeline["period_count"] == 2
    assert "requested_dasha_periods" not in result


def test_exact_date_inference():
    context = {
        **CONTEXT,
        "chart_status": "calculated",
        "calculation_datetime": "2026-12-15T10:00:00+05:30",
    }

    result = build_inference_context(
        context, "Dasha on 15 January 2027"
    )

    period = result["requested_dasha_periods"][0]

    assert period["status"] == "calculated"
    assert period["pratyantardasha"]["pratyantardasha_lord"] == "Sun"


def test_invalid_date_inference():
    context = {
        **CONTEXT,
        "chart_status": "calculated",
    }

    result = build_inference_context(
        context, "Dasha on 2027-02-30"
    )

    assert result["requested_date_request"]["status"] == (
        "invalid_date_request"
    )

    assert "requested_dasha_periods" not in result
