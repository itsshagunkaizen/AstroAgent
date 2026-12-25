import pytest

from unittest.mock import patch

from app.chart_scope import isolate_natal_text
from app.interpretation_validator import validate_interpretation
from test_varga_intelligence import CHART


@pytest.mark.parametrize(
    "answer",
    [
        "In D10, Sun is in Leo.",
        "D9: Venus is in Gemini.",
        "D24: Mercury is in the 4th house.",
        "## D10\nSun is in Leo.",
        "## D-10\nSun is in Leo.",
        "## 1. D10\nSun is in Leo.",
    ],
)
def test_divisional_placement_isolation(answer):

    result = isolate_natal_text(answer)

    assert "Sun is in Leo" not in result
    assert "Venus is in Gemini" not in result
    assert "Mercury is in the 4th house" not in result


@pytest.mark.parametrize(
    "answer",
    [
        "Sun is in Taurus.",
        "In D1, Sun is in Taurus.",
        "## D1\nSun is in Taurus.",
        "Saturn is retrograde.",
        "Current Mahadasha is Saturn.",
        "In D10, the current transit is in Taurus.",
        "In D10, Sun is in Leo, but natal Sun is in Taurus.",
        "D1 and D10 have Sun in Taurus and Leo.",
    ],
)
def test_protected_claims_preserved(answer):

    assert isolate_natal_text(answer) == answer


def test_heading_scope_reset():

    answer = (
        "## D10\n"
        "Sun is in Leo.\n"
        "## Natal chart\n"
        "Sun is in Taurus."
    )

    result = isolate_natal_text(answer)

    assert "Sun is in Leo" not in result
    assert "Sun is in Taurus" in result


def test_mixed_sentence_scope():

    answer = (
        "In D10, Sun is in Leo. "
        "In D1, Sun is in Taurus."
    )

    result = isolate_natal_text(answer)

    assert "Sun is in Leo" not in result
    assert "Sun is in Taurus" in result


def test_natal_validator_receives_filtered_answer():

    answer = (
        "Sun is in Taurus.\n"
        "In D10, Sun is in Leo."
    )

    with patch(
        "app.interpretation_validator._pre_varga_validator",
        return_value=(True, []),
    ) as validator:

        valid, errors = validate_interpretation(
            answer, CHART, question="career"
        )

    assert valid
    assert errors == []

    supplied_answer = validator.call_args.args[0]

    assert "Sun is in Taurus" in supplied_answer
    assert "Sun is in Leo" not in supplied_answer


def test_wrong_divisional_claim_still_rejected():

    with patch(
        "app.interpretation_validator._pre_varga_validator",
        return_value=(True, []),
    ):

        valid, errors = validate_interpretation(
            "In D10, Sun is in Taurus.",
            CHART,
            question="career",
        )

    assert not valid

    assert any(
        "D10 Sun sign contradiction" in error
        for error in errors
    )


def test_natal_errors_still_rejected():

    with patch(
        "app.interpretation_validator._pre_varga_validator",
        return_value=(False, ["Natal sign contradiction"]),
    ):

        valid, errors = validate_interpretation(
            "Sun is in Scorpio.\n"
            "In D10, Sun is in Leo.",
            CHART,
            question="career",
        )

    assert not valid
    assert "Natal sign contradiction" in errors
