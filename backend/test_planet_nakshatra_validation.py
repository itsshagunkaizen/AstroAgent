from app.interpretation_validator import validate_interpretation
CHART_CONTEXT = {
    "birth_chart": {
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
        }
    }
}
def test_correct_sun_nakshatra_and_pada_are_accepted():
    answer = "Sun is in Rohini Nakshatra, Pada 4."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_wrong_sun_nakshatra_is_blocked():
    answer = "Sun is in Ashlesha Nakshatra, Pada 4."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert any("Sun nakshatra contradiction" in error for error in errors)
def test_wrong_sun_pada_is_blocked():
    answer = "Sun is in Rohini Nakshatra, Pada 2."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert any("Sun pada contradiction" in error for error in errors)
def test_multiword_moon_nakshatra_is_accepted():
    answer = "Moon is in Purva Bhadrapada Nakshatra, Pada 1."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_generic_nakshatra_discussion_is_not_blocked():
    answer = "Rohini and Ashlesha are different Nakshatras."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_unmentioned_planet_nakshatra_is_not_required():
    answer = "The chart contains several important planetary placements."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
