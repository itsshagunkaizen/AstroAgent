from app.interpretation_validator import validate_interpretation
CHART_CONTEXT = {
    "birth_chart": {
        "planets": {
            "Sun": {"sign": "Taurus"},
            "Moon": {"sign": "Aquarius"},
            "Mars": {"sign": "Pisces"},
            "Jupiter": {"sign": "Scorpio"},
        }
    }
}
def test_correct_sun_sign_is_accepted():
    answer = "Sun is in Taurus."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_wrong_sun_sign_is_blocked():
    answer = "Sun is in Virgo."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert any("Sun sign contradiction" in error for error in errors)
def test_correct_moon_sign_is_accepted():
    answer = "Moon is placed in Aquarius."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_wrong_mars_sign_is_blocked():
    answer = "Mars is in Leo."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is False
    assert any("Mars sign contradiction" in error for error in errors)
def test_generic_sign_comparison_is_not_blocked():
    answer = "Virgo is an earth sign and Taurus is also an earth sign."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
def test_unmentioned_planet_is_not_required():
    answer = "The chart has several important planetary placements."
    valid, errors = validate_interpretation(answer, CHART_CONTEXT)
    assert valid is True
    assert errors == []
