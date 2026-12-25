
import pytest

from app.interpretation_validator import (
    validate_current_dasha_date_ranges,
)

CONTEXT = {
    "current_antardasha": {
        "antardasha_lord": "Venus",
        "start": "2026-12-08T00:48:36+05:30",
        "end": "2030-02-06T15:14:24+05:30",
    }
}


@pytest.mark.parametrize("answer", [
    "Antardasha: Venus (8 Dec 2026 to 6 Feb 2030)",
    "Antardasha: Venus (2026-12-08 to 2030-02-06)",
])
def test_correct_dates(answer):
    assert validate_current_dasha_date_ranges(
        answer, CONTEXT
    ) == []


@pytest.mark.parametrize("answer", [
    "Antardasha: Venus (12 Dec 2026 to 6 Feb 2030)",
    "Antardasha: Venus (8 Dec 2026 to 7 Feb 2030)",
])
def test_incorrect_dates_rejected(answer):
    assert validate_current_dasha_date_ranges(
        answer, CONTEXT
    )


def test_future_request_not_compared_to_current():
    assert validate_current_dasha_date_ranges(
        "Antardasha: Venus (2035-01-01 to 2036-01-01)",
        CONTEXT,
        question="Show my Dasha during 2035",
    ) == []


def test_explicit_current_wrong_lord():
    assert validate_current_dasha_date_ranges(
        "Current Antardasha: Jupiter",
        CONTEXT,
    )
