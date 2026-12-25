import pytest

from app.varga_intelligence import (
    select_vargas,
    build_selected_vargas,
)

from app.context_manager import build_inference_context


@pytest.mark.parametrize(
    "question, expected",
    [
        ("Analyse my career", [10]),
        ("When will I get a job?", [10]),
        ("Financial independence", [2, 10]),
        ("Analyse my education", [24]),
        ("Marriage prospects", [9]),
        ("Property purchase", [4]),
        ("My spiritual life", [9, 20]),
        ("Children and progeny", [7]),
        ("Tell me about my parents", [12]),
        ("Courage and initiative", [3]),
        ("Vehicle purchase", [16]),
        ("Career and marriage", [9, 10]),
        ("Show D9 and D10", [9, 10]),
        ("Analyse career using D24", [24]),
        ("D-20 chart", [20]),
        ("Show D60", [60]),
        ("Hello", []),
        ("Show my ascendant degree", []),
        ("Show D5", []),
    ],
)
def test_varga_selection(question, expected):
    assert select_vargas(question)["divisions"] == expected


CHART = {
    "chart_status": "calculated",
    "birth_details": {"timezone": "Asia/Kolkata"},
    "calculation_datetime": "2026-12-15T10:00:00+05:30",
    "birth_chart": {
        "ascendant": {
            "longitude_exact": 193.247499,
            "sign": "Libra",
        },
        "planets": {
            "Sun": {"longitude_exact": 53.5},
            "Moon": {"longitude_exact": 322.75},
        },
    },
}


def test_selected_chart_calculation():

    result = build_selected_vargas(CHART, "career")

    assert set(result["charts"]) == {"D10"}

    placements = result["charts"]["D10"]["placements"]

    assert placements["Ascendant"]["house"] == 1
    assert placements["Sun"]["sign"] == "Leo"


def test_multiple_domains():

    result = build_selected_vargas(
        CHART, "career and marriage"
    )

    assert set(result["charts"]) == {"D9", "D10"}


def test_unsupported_division():

    result = build_selected_vargas(CHART, "Show D5")

    assert result["selection"]["unsupported"] == [5]
    assert result["charts"] == {}


def test_d60_warning():

    result = build_selected_vargas(CHART, "Show D60")

    assert any(
        "not independently verified" in note
        for note in result["notes"]
    )


def test_no_chart_context():

    assert build_selected_vargas(None, "career") is None


def test_no_unnecessary_calculations():

    assert build_selected_vargas(CHART, "Hello") is None


def test_inference_context_integration():

    result = build_inference_context(CHART, "career")

    assert "birth_chart" in result

    assert "D10" in result[
        "selected_divisional_charts"
    ]["charts"]


def test_automatic_d60_excluded():

    assert 60 not in select_vargas(
        "spirituality and past life"
    )["divisions"]
