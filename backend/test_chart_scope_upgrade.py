import pytest
from unittest.mock import patch
from app.chart_scope import isolate_natal_text
from app import varga_validator as vv
from app import ollama_client as engine

CTX = {"chart_status": "calculated", "birth_chart": {
    "ascendant": {"sign": "Libra"}, "planets": {
        "Mars": {"sign": "Pisces", "whole_sign_house": 6},
        "Jupiter": {"sign": "Scorpio", "whole_sign_house": 2},
        "Venus": {"sign": "Cancer", "whole_sign_house": 10},
    }
}}
CHARTS = {"charts": {
    "D10": {"placements": {
        "Mars": {"sign": "Gemini", "house": 5},
        "Jupiter": {"sign": "Capricorn", "house": 12},
        "Venus": {"sign": "Taurus", "house": 4},
    }},
    "D2": {"placements": {
        "Jupiter": {"sign": "Leo", "house": 1},
    }},
}}
@pytest.mark.parametrize("text", [
    "### Career (D10)\nMars is in Gemini.\nJupiter is in the 12th house.",
    "## D10\n### Interpretation\nMars in Gemini, 5th house.",
    "### Career (D\u202f10)\n| Planet | Sign | House |\n| Mars | Gemini | 5 |",
    "In D10, Mars is in Gemini.\nIn D2, Jupiter is in Leo.",
    "**D10:**\nVenus: Taurus, House 4",
])
def test_correct_divisional_scope(text):
    with patch.object(vv, "build_selected_vargas", return_value=CHARTS):
        assert vv.validate_varga_claims(text, CTX, "career") == []
    natal = isolate_natal_text(text)
    assert "Gemini" not in natal
    assert "Capricorn" not in natal
    assert "Taurus" not in natal
    assert "Leo" not in natal

@pytest.mark.parametrize("text,expected", [
    ("### Career (D10)\nMars in Aries.", "D10 Mars sign contradiction"),
    ("## D10\n### Interpretation\nJupiter in the 2nd house.", "D10 Jupiter house contradiction"),
    ("### D10\n| Mars | Gemini | 8 |", "D10 Mars house contradiction"),
    ("In D2, Jupiter in Scorpio.", "D2 Jupiter sign contradiction"),
    ("### D9\nMars in Gemini.", "without supplied"),
])
def test_wrong_divisional_placement_still_blocked(text, expected):
    with patch.object(vv, "build_selected_vargas", return_value=CHARTS):
        assert any(expected in e for e in vv.validate_varga_claims(text, CTX, "career"))

def test_integrated_validator_distinguishes_d1_and_vargas():
    from app.interpretation_validator import validate_interpretation
    correct = "### D1\nMars is in Pisces.\n### Career (D10)\nMars is in Gemini."
    wrong = correct.replace("Mars is in Gemini", "Mars is in Aries")
    with patch.object(vv, "build_selected_vargas", return_value=CHARTS):
        valid, errors = validate_interpretation(correct, CTX, question="Analyse career")
        assert valid, errors
        valid, errors = validate_interpretation(wrong, CTX, question="Analyse career")
        assert not valid
        assert any("D10 Mars sign contradiction" in e for e in errors)

def test_natal_scope_restored():
    text = "## D10\nMars in Gemini.\n## Summary\nMars in Pisces."
    natal = isolate_natal_text(text)
    assert "Gemini" not in natal
    assert "Pisces" in natal

def test_nested_natal_heading_overrides_division():
    text = "## D10\nMars in Gemini.\n### Natal chart\nMars in Pisces."
    assert "Pisces" in isolate_natal_text(text)

def test_truncated_correction_falls_back():
    with patch.object(engine, "_generate_response_once", side_effect=[
        engine.InterpretationValidationError(["contradiction"]),
        engine.IncompleteCompletionError(502, "Incomplete"),
    ]) as call:
        result = engine.generate_response_result("Analyse my career")
    assert call.call_count == 2
    assert result["status"] == "fallback"
    assert result["fallback_reason"] == "incomplete_correction"

def test_truncated_first_attempt_is_never_accepted():
    with patch.object(engine, "_generate_response_once", side_effect=
            engine.IncompleteCompletionError(502, "Incomplete")):
        result = engine.generate_response_result("Analyse my career")
    assert result["status"] == "fallback"
    assert result["attempts"] == 1
    assert result["validation_status"] == "not_completed"
