from app.interpretation_validator import validate_interpretation
CHART_CONTEXT = {
    "ascendant": {
        "sign": "Libra",
        "degrees_in_sign": 13.247499,
        "nakshatra": "Swati",
        "pada": 2,
    }
}
def test_correct_ascendant_facts_are_accepted():
    answer = (
        "Ascendant: Libra, 13.247499 degrees. "
        "Nakshatra: Swati, Pada 2."
    )
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_wrong_ascendant_sign_is_blocked():
    answer = "Ascendant: Virgo. Nakshatra: Swati, Pada 2."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert any("sign contradiction" in error.lower() for error in errors)
def test_wrong_hindi_ascendant_sign_is_blocked():
    answer = "लग्न कन्या राशि में है। नक्षत्र स्वाती, पाद 2 है।"
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert errors
def test_comparison_with_another_sign_is_not_a_contradiction():
    answer = (
        "Ascendant: Libra. Nakshatra: Swati, Pada 2. "
        "Virgo is an earth sign, whereas Libra is an air sign."
    )
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_missing_nakshatra_is_blocked():
    answer = "Ascendant: Libra, Pada 2."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert errors
def test_missing_pada_is_blocked():
    answer = "Ascendant: Libra. Nakshatra: Swati."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert errors
PLANET_CHART_CONTEXT = {
    "chart_status": "calculated",
    "birth_chart": {
        "ascendant": {
            "sign": "Libra",
            "nakshatra": "Swati",
            "pada": 2,
        },
        "planets": {
            "Sun": {
                "sign": "Taurus",
                "nakshatra": "Rohini",
                "pada": 4,
            }
        },
    },
}


def test_hindi_ascendant_sign_contradiction_in_labeled_section():
    answer = (
        "**1. लग्न (Ascendant)**\n"
        "* राशि: वृश्चिक (Libra)\n"
        "* नक्षत्र: स्वाती (Swati)\n"
        "* पाद: 2"
    )
    valid, errors = validate_interpretation(
        answer, PLANET_CHART_CONTEXT
    )
    assert valid is False
    assert any("ascendant sign contradiction" in e.lower() for e in errors)


def test_english_planet_sign_contradiction_in_labeled_section():
    answer = (
        "**2. Sun**\n"
        "* Sign: Gemini (Taurus)\n"
        "* Nakshatra: Rohini\n"
        "* Pada: 4"
    )
    valid, errors = validate_interpretation(
        answer, PLANET_CHART_CONTEXT
    )
    assert valid is False
    assert any("sun sign contradiction" in e.lower() for e in errors)


def test_missing_ascendant_sign_is_blocked():
    answer = "Ascendant: Nakshatra Swati, Pada 2."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert errors


def test_missing_planet_sign_is_blocked():
    answer = (
        "Sun: Nakshatra Rohini, Pada 4."
    )
    valid, errors = validate_interpretation(
        answer, PLANET_CHART_CONTEXT
    )
    assert valid is False
    assert errors