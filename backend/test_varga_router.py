import pytest

from app.varga_intelligence import route_varga_facts
from app.main import route_chart_facts
from test_varga_intelligence import CHART


@pytest.mark.parametrize(
    "question, division",
    [
        ("Show my D1 chart", "D1"),
        ("Show my D9 chart", "D9"),
        ("D10 chart dikhao", "D10"),
        ("Show D24", "D24"),
        ("D-20 chart", "D20"),
        ("Meri D4 kundali batao", "D4"),
        ("D2", "D2"),
    ],
)
def test_direct_varga_routing(question, division):

    answer = route_varga_facts(question, CHART)

    assert answer is not None
    assert f"### {division}" in answer
    assert "| Ascendant |" in answer
    assert "| Sun |" in answer
    assert "| Moon |" in answer
    assert "House method: whole-sign houses" in answer


def test_multiple_chart_routing():

    answer = route_varga_facts(
        "Show D9 and D10", CHART
    )

    assert "### D9" in answer
    assert "### D10" in answer


def test_unsupported_chart():

    answer = route_varga_facts("Show D5", CHART)

    assert "Unsupported divisions: D5" in answer
    assert "### D5" not in answer


def test_mixed_supported_and_unsupported():

    answer = route_varga_facts(
        "Show D9 and D5", CHART
    )

    assert "### D9" in answer
    assert "Unsupported divisions: D5" in answer


def test_d60_limitation():

    answer = route_varga_facts("Show D60", CHART)

    assert "not independently verified" in answer


@pytest.mark.parametrize(
    "question",
    [
        "Analyse my D10 career",
        "Explain my D9 marriage prospects",
        "Predict education using D24",
        "What is the effect of D20?",
        "Show Venus in D9",
        "Show my Ascendant degree",
        "Show my Dasha on 2027-01-15",
        "Hello",
    ],
)
def test_non_varga_fact_requests(question):

    assert route_varga_facts(question, CHART) is None


def test_missing_context():

    answer = route_varga_facts("Show D9", None)

    assert "unavailable" in answer


def test_uncalculated_context():

    answer = route_varga_facts(
        "Show D9",
        {"chart_status": "unavailable"},
    )

    assert "Exact birth details" in answer


def test_main_router_integration():

    answer = route_chart_facts(
        "Show D10", CHART
    )

    assert "### D10" in answer
