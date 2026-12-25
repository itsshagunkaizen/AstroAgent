
import pytest

from app.interpretation_validator import (
    validate_dated_dasha_claims,
)
from test_dasha_ranges import CONTEXT


CHART = {
    **CONTEXT,
    "chart_status": "calculated",
    "calculation_datetime": "2026-12-15T10:00:00+05:30",
}


@pytest.mark.parametrize(
    "answer",
    [
        "On 2027-01-15, Mahadasha: Jupiter",
        "On 2027-01-15, Antardasha: Mercury",
        "On 2027-01-15, Pratyantardasha: Moon",
        "On 15 January 2027, Jupiter Mahadasha",
        "On 2027-01-15, Mahadasha: Guru",
        "On 2027-06-01, Antardasha: Venus",
    ],
)
def test_wrong_dated_claim_rejected(answer):

    errors = validate_dated_dasha_claims(
        answer, CHART
    )

    assert errors
    assert "contradiction" in errors[0]


@pytest.mark.parametrize(
    "answer",
    [
        "On 2027-01-15, Mahadasha: Saturn",
        "On 2027-01-15, Antardasha: Venus",
        "On 2027-01-15, Pratyantardasha: Sun",
        "On 15 January 2027, Shani Mahadasha",
        "On 2027-06-01, Antardasha: Sun",
        "On 2027-01-15, Mahadasha: Saturn, Antardasha: Venus",
    ],
)
def test_correct_dated_claim_accepted(answer):

    assert validate_dated_dasha_claims(
        answer, CHART
    ) == []


def test_outside_calculated_timeline():

    errors = validate_dated_dasha_claims(
        "On 2030-01-01, Mahadasha: Saturn",
        CHART,
    )

    assert errors
    assert "outside calculated timeline" in errors[0]


def test_transition_statement_not_misclassified():

    assert validate_dated_dasha_claims(
        "Venus Antardasha ends on 2027-06-01",
        CHART,
    ) == []


def test_no_date_claim():

    assert validate_dated_dasha_claims(
        "Saturn represents discipline.",
        CHART,
    ) == []


def test_missing_context():

    assert validate_dated_dasha_claims(
        "On 2027-01-15, Mahadasha: Saturn",
        None,
    ) == []
