
import pytest

from app.main import route_dasha_timeline
from test_dasha_ranges import CONTEXT


CHART = {
    **CONTEXT,
    "chart_status": "calculated",
    "calculation_datetime": "2026-12-15T10:00:00+05:30",
}


def test_exact_date_route():

    answer = route_dasha_timeline(
        "Show my Dasha on 15 January 2027",
        CHART,
    )

    assert answer is not None
    assert "Mahadasha: Saturn" in answer
    assert "Antardasha: Venus" in answer
    assert "Pratyantardasha: Sun" in answer


def test_annual_timeline_route():

    answer = route_dasha_timeline(
        "Show Dasha timeline for 2027",
        CHART,
    )

    assert "Saturn / Venus / Sun" in answer
    assert "Saturn / Sun / Moon" in answer


def test_hinglish_range_route():

    answer = route_dasha_timeline(
        "2027 se 2028 tak dasha batao",
        CHART,
    )

    assert answer is not None
    assert "partial_coverage" in answer


def test_invalid_date_route():

    answer = route_dasha_timeline(
        "Show Dasha on 2027-02-30",
        CHART,
    )

    assert "Invalid date request" in answer


def test_outside_timeline_route():

    answer = route_dasha_timeline(
        "Show Dasha on 2030-01-01",
        CHART,
    )

    assert "No calculated Dasha data" in answer


def test_explicit_antardasha_level():

    answer = route_dasha_timeline(
        "List Antardasha periods for 2027",
        CHART,
    )

    assert "Level: Antardasha" in answer


@pytest.mark.parametrize(
    "question",
    [
        "Analyse my career during Dasha in 2027",
        "What is the effect of Saturn Dasha in 2027?",
        "2027 mein dasha kaisi rahegi?",
        "Predict marriage during Dasha in 2027",
        "Show my current Dasha",
        "Show my Ascendant degree",
    ],
)
def test_other_questions_not_intercepted(question):

    assert route_dasha_timeline(
        question, CHART
    ) is None


def test_missing_context():

    assert route_dasha_timeline(
        "Show Dasha timeline for 2027",
        None,
    ) is None
