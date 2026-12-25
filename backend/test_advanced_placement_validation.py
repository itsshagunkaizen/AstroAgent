
import pytest

from app.interpretation_validator import validate_interpretation


CONTEXT = {
    "birth_chart": {
        "ascendant": {
            "sign": "Libra",
            "nakshatra": "Swati",
            "pada": 2,
            "longitude_exact": 193.247499,
            "degrees_in_sign": 13.247499,
        },
        "planets": {
            "Sun": {
                "sign": "Taurus",
                "nakshatra": "Rohini",
                "pada": 4,
            },
            "Moon": {
                "sign": "Aquarius",
                "nakshatra": "Purva Bhadrapada",
                "pada": 1,
            },
        },
    }
}


ANSWER = """
### Ascendant
Sign: Libra
Nakshatra: Swati
Pada: 2
Degree: 13.247499 degrees

### Sun
Sign: Taurus
Nakshatra: Rohini
Pada: 4

### Moon
Sign: Aquarius
Nakshatra: Purva Bhadrapada
Pada: 1
"""


def test_valid_advanced_placement():
    valid, errors = validate_interpretation(
        ANSWER, CONTEXT
    )
    assert valid, errors


@pytest.mark.parametrize(
    "old,new,expected_error",
    [
        (
            "Nakshatra: Rohini",
            "Nakshatra: Ashlesha",
            "Sun nakshatra contradiction",
        ),
        (
            "Pada: 4",
            "Pada: 3",
            "Sun pada contradiction",
        ),
        (
            "Pada: 1",
            "Pada: 3",
            "Moon pada contradiction",
        ),
        (
            "Pada: 2",
            "Pada: 3",
            "Ascendant pada contradiction",
        ),
        (
            "13.247499 degrees",
            "13.4 degrees",
            "Ascendant degree contradiction",
        ),
        (
            "13.247499 degrees",
            "13\u00b024'",
            "Ascendant degree contradiction",
        ),
        (
            "Degree: 13.247499 degrees",
            "Sidereal longitude: 13.247499 degrees",
            "Ascendant degree contradiction",
        ),
        (
            "Nakshatra: Swati",
            "Nakshatra: Chitra",
            "Ascendant nakshatra contradiction",
        ),
    ],
)
def test_incorrect_facts_are_blocked(
    old, new, expected_error
):
    answer = ANSWER.replace(old, new)
    valid, errors = validate_interpretation(
        answer, CONTEXT
    )

    assert not valid
    assert any(
        expected_error in error
        for error in errors
    ), errors


def test_correct_dms_degree():
    answer = ANSWER.replace(
        "13.247499 degrees",
        "13\u00b014'51\u2033",
    )

    valid, errors = validate_interpretation(
        answer, CONTEXT
    )
    assert valid, errors


def test_correct_absolute_longitude():
    answer = ANSWER.replace(
        "Degree: 13.247499 degrees",
        "Sidereal longitude: 193.247499 degrees",
    )

    valid, errors = validate_interpretation(
        answer, CONTEXT
    )
    assert valid, errors


def test_rounded_degree():
    answer = ANSWER.replace(
        "13.247499 degrees",
        "13.25 degrees",
    )

    valid, errors = validate_interpretation(
        answer, CONTEXT
    )
    assert valid, errors


def test_other_planet_cannot_mask_ascendant_pada():
    answer = ANSWER.replace(
        "Pada: 2", "Pada: 3"
    ).replace(
        "Pada: 4", "Pada: 2"
    )

    valid, errors = validate_interpretation(
        answer, CONTEXT
    )

    assert not valid
    assert any(
        "Ascendant pada contradiction" in error
        for error in errors
    ), errors
