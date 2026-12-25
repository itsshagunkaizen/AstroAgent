import pytest

from app.varga_validator import validate_varga_claims
from app.varga_intelligence import build_selected_vargas
from app.interpretation_validator import validate_interpretation
from test_varga_intelligence import CHART


@pytest.mark.parametrize(
    "answer",
    [
        "In D10, Sun is in Taurus.",
        "In D10, Sun is placed in Aries.",
        "D10: Sun: Scorpio.",
        "In D10, Ascendant is in Pisces.",
        "## D10\nSun is in Taurus.",
        "In D10, Surya is in Taurus.",
        "In D10, Sun is in the 13th house.",
    ],
)
def test_wrong_varga_claims(answer):

    errors = validate_varga_claims(
        answer, CHART, "career"
    )

    assert errors
    assert "contradiction" in errors[0]


@pytest.mark.parametrize(
    "answer",
    [
        "In D10, Sun is in Leo.",
        "D10: Sun: Leo.",
        "## D10\nSun is in Leo.",
        "In D10, Surya is in Leo.",
    ],
)
def test_correct_varga_claims(answer):

    assert validate_varga_claims(
        answer, CHART, "career"
    ) == []


@pytest.mark.parametrize("division", [9, 10, 24, 20])
def test_correct_calculated_house(division):

    question = f"Analyse D{division}"

    selected = build_selected_vargas(
        CHART, question
    )

    house = selected["charts"][
        f"D{division}"
    ]["placements"]["Sun"]["house"]

    answer = (
        f"In D{division}, Sun is in "
        f"the {house} house."
    )

    assert validate_varga_claims(
        answer, CHART, question
    ) == []


@pytest.mark.parametrize("division", [9, 10, 24, 20])
def test_wrong_calculated_house(division):

    question = f"Analyse D{division}"

    selected = build_selected_vargas(
        CHART, question
    )

    house = selected["charts"][
        f"D{division}"
    ]["placements"]["Sun"]["house"]

    wrong = house % 12 + 1

    answer = (
        f"In D{division}, Sun is in "
        f"the {wrong} house."
    )

    errors = validate_varga_claims(
        answer, CHART, question
    )

    assert errors
    assert "house contradiction" in errors[0]


def test_unavailable_divisional_claim():

    errors = validate_varga_claims(
        "In D9, Sun is in Leo.",
        CHART,
        "career",
    )

    assert errors
    assert "without supplied" in errors[0]


def test_unsupported_division_claim():

    errors = validate_varga_claims(
        "In D5, Sun is in Leo.",
        CHART,
        "Analyse D5",
    )

    assert errors


@pytest.mark.parametrize(
    "answer",
    [
        "Sun is in Taurus.",
        "In D1, Sun is in Taurus.",
        "In D10, Sun is not in Taurus.",
        "In D10, Sun rules Leo.",
        "In D10, Sun aspects Taurus.",
        "In D10 and D9, Sun is in Leo.",
        "If Sun is in Taurus in D10, results may differ.",
    ],
)
def test_nonplacement_or_ambiguous_claims(answer):

    assert validate_varga_claims(
        answer, CHART, "career"
    ) == []


def test_heading_scope_reset():

    answer = (
        "## D10\n"
        "Sun is in Leo.\n"
        "## Natal chart\n"
        "Sun is in Taurus."
    )

    assert validate_varga_claims(
        answer, CHART, "career"
    ) == []


def test_missing_context():

    assert validate_varga_claims(
        "In D10, Sun is in Leo.",
        None,
        "career",
    ) == []


def test_validator_integration():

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
