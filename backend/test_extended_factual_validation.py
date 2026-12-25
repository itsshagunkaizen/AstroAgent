
import pytest

from app.interpretation_validator import validate_interpretation


CONTEXT = {
    "birth_chart": {
        "planets": {
            "Saturn": {
                "sign": "Cancer",
                "whole_sign_house": 10,
                "retrograde": False,
            },
            "Venus": {
                "sign": "Cancer",
                "whole_sign_house": 10,
                "retrograde": False,
            },
            "Jupiter": {
                "sign": "Scorpio",
                "whole_sign_house": 2,
                "retrograde": True,
            },
        }
    },
    "current_mahadasha": {
        "lord": "Saturn"
    },
    "current_antardasha": {
        "antardasha_lord": "Venus"
    },
    "current_pratyantardasha": {
        "pratyantardasha_lord": "Venus"
    },
}


@pytest.mark.parametrize("answer, expected", [
    (
        "Saturn is retrograde.",
        "Saturn motion contradiction",
    ),
    (
        "Saturn's retrograde motion causes delays.",
        "Saturn motion contradiction",
    ),
    (
        "Jupiter is direct.",
        "Jupiter motion contradiction",
    ),
    (
        "Saturn is placed in the 7th house.",
        "Saturn house contradiction",
    ),
    (
        "Venus is in the 12th house.",
        "Venus house contradiction",
    ),
    (
        "Currently Jupiter Mahadasha is active.",
        "Current mahadasha contradiction",
    ),
    (
        "Currently Saturn Antardasha is active.",
        "Current antardasha contradiction",
    ),
    (
        "Currently Saturn Pratyantardasha is active.",
        "Current pratyantardasha contradiction",
    ),
])
def test_incorrect_extended_facts(answer, expected):
    valid, errors = validate_interpretation(
        answer, CONTEXT, question="Analyse my career."
    )

    assert not valid
    assert any(expected in error for error in errors)


@pytest.mark.parametrize("answer", [
    "Saturn is not retrograde.",
    "Jupiter is retrograde.",
    "Saturn is placed in the 10th house.",
    "Currently Saturn Mahadasha and Venus Antardasha are active.",
])
def test_correct_extended_facts(answer):
    valid, errors = validate_interpretation(
        answer, CONTEXT, question="Analyse my career."
    )

    assert valid, errors
