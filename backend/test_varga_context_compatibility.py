from copy import deepcopy

import pytest

from app.varga_intelligence import build_selected_vargas
from app.varga_validator import validate_varga_claims
from app.context_manager import build_inference_context
from test_varga_intelligence import CHART


PARTIAL_CHART = {
    "chart_status": "calculated",
    "birth_chart": {
        "ascendant": {
            "sign": "Libra",
            "nakshatra": "Swati",
            "pada": 2,
        },
        "planets": {
            "Saturn": {
                "sign": "Cancer",
                "whole_sign_house": 10,
                "retrograde": False,
            }
        },
    },
}


def test_partial_context_does_not_crash():

    result = build_selected_vargas(
        PARTIAL_CHART, "career"
    )

    assert result["charts"] == {}
    assert "unavailable" in result["notes"][0]


def test_partial_context_preserves_natal_claims():

    errors = validate_varga_claims(
        "Saturn is not retrograde.",
        PARTIAL_CHART,
        "career",
    )

    assert errors == []


def test_partial_context_rejects_invented_varga():

    errors = validate_varga_claims(
        "In D10, Saturn is in Cancer.",
        PARTIAL_CHART,
        "career",
    )

    assert errors
    assert "without supplied" in errors[0]


def test_partial_inference_context():

    result = build_inference_context(
        PARTIAL_CHART, "career"
    )

    assert "birth_chart" in result

    assert result[
        "selected_divisional_charts"
    ]["charts"] == {}


@pytest.mark.parametrize(
    "invalid",
    [None, float("nan"), float("inf"), True, "123.5"],
)
def test_invalid_longitude(invalid):

    context = deepcopy(CHART)

    context["birth_chart"]["planets"]["Sun"][
        "longitude_exact"
    ] = invalid

    result = build_selected_vargas(
        context, "career"
    )

    assert result["charts"] == {}


def test_complete_context_still_calculates():

    result = build_selected_vargas(
        CHART, "career"
    )

    assert "D10" in result["charts"]
    assert result["charts"]["D10"][
        "placements"
    ]["Sun"]["sign"] == "Leo"
