import json
from unittest.mock import patch
import pytest
from app.grounded_readings import (
    build_grounding, parse_grounded_answer, grounded_fallback, GroundingError,
    grounded_messages, GroundedAnswer,
)
from app import ollama_client as engine

QUESTION = "Mujhe meri kundali ke according career aur financial independence ke baare mein batao."
SELECTED = {
    "chart_status": "calculated",
    "birth_chart": {"ascendant": {"sign": "Sagittarius"},
        "planets": {"Venus": {"sign": "Taurus", "whole_sign_house": 6, "retrograde": False},
                    "Saturn": {"sign": "Virgo", "whole_sign_house": 10}}},
    "selected_divisional_charts": {"charts": {
        "D2": {"placements": {"Mars": {"sign": "Cancer", "house": 1}}},
        "D10": {"placements": {"Mercury": {"sign": "Scorpio", "house": 10}}},
    }},
    "current_mahadasha": {"lord": "Rahu", "start": "2020-01-01", "end": "2038-01-01"},
}
def grounding():
    return build_grounding(QUESTION, SELECTED)

def payload():
    return {"sections": [
        {"title": "Career direction", "evidence": ["D1.Saturn", "D10.Mercury"],
         "interpretation": "Traditional symbolism suggests sustained effort and analytical development. These are themes to reflect on, not assured events."},
        {"title": "Financial independence", "evidence": ["D2.Mars", "D1.Venus"],
         "interpretation": "Traditional symbolism emphasizes initiative and collaboration. It cannot establish a reliable income milestone."},
    ]}

def test_calculated_evidence_is_rendered_by_python():
    answer = parse_grounded_answer(json.dumps(payload()), grounding())
    assert isinstance(answer, GroundedAnswer)
    assert "D1 Venus: Taurus, House 6, Direct" in answer
    assert "D2 Mars: Cancer, House 1" in answer
    assert "D10 Mercury: Scorpio, House 10" in answer
    assert "Taurus" not in answer.model_text

@pytest.mark.parametrize("text", [
    "Venus is in Libra. This predicts steady professional success.",
    "Mars occupies Aquarius. This is a traditional reading.",
    "Mercury sits in the 10th house. The placement is strong.",
    "The next financial result is assured in 2028.",
    "Your D2 placement indicates a symbolic professional theme.",
    "Saturn is retrograde and gives delays in professional life.",
    "आपका मंगल कुंभ राशि में है और सफलता का योग है।",
    "Your Mahadasha starts in December and influences career.",
])
def test_free_text_cannot_inject_calculated_facts(text):
    p = payload()
    p["sections"][0]["interpretation"] = text
    with pytest.raises(GroundingError):
        parse_grounded_answer(json.dumps(p), grounding())

def test_unknown_evidence_rejected():
    p = payload()
    p["sections"][0]["evidence"] = ["D10.NotAPlanet"]
    with pytest.raises(GroundingError):
        parse_grounded_answer(json.dumps(p), grounding())

def test_missing_required_division_rejected():
    p = payload()
    p["sections"][1]["evidence"] = ["D1.Venus"]
    with pytest.raises(GroundingError, match="D2"):
        parse_grounded_answer(json.dumps(p), grounding())

def test_not_json_rejected():
    with pytest.raises(GroundingError):
        parse_grounded_answer("Saturn is in another sign.", grounding())

@pytest.mark.parametrize("question", [
    "Tarot for career", "KP career analysis", "My career in 2027",
    "State D10 Mercury sign and house for career", "Analyse my marriage",
    "Career current transits", "Numerology for financial independence",
])
def test_special_and_noncareer_routes_unchanged(question):
    assert build_grounding(question, SELECTED) is None

def test_correction_reuses_identical_evidence():
    g = grounding()
    first = grounded_messages(QUESTION, g)
    second = grounded_messages(QUESTION, g, correction_errors=["Invalid evidence"])
    assert first[1] == second[1]
    assert "CORRECTION REQUIREMENTS:" in second[2]["content"]

def test_fallback_is_labeled_and_grounded():
    text = grounded_fallback(grounding())
    assert "AI interpretation temporarily unavailable" in text
    assert "limited rule-based symbolic themes" in text
    assert "D2 Mars: Cancer, House 1" in text
    assert "D2 Mars: Aquarius" not in text

def test_engine_accepts_grounded_answer_and_validates_model_text():
    with patch.object(engine, "_select_context", return_value=SELECTED):
        with patch.object(engine, "_request_groq", return_value=json.dumps(payload())) as transport:
            with patch.object(engine, "validate_interpretation", return_value=(True, [])) as validation:
                result = engine.generate_response_result(QUESTION, chart_context=SELECTED)
    assert result["status"] == "success"
    assert result["attempts"] == 1
    assert "D2 Mars: Cancer" in result["answer"]
    assert "Cancer" not in validation.call_args.args[0]
    assert transport.call_count == 1

def test_invalid_answer_gets_only_one_corrective_attempt():
    p = payload()
    p["sections"][0]["interpretation"] = "Venus in Libra is the basis of this symbolic career reading."
    with patch.object(engine, "_select_context", return_value=SELECTED):
        with patch.object(engine, "_request_groq", side_effect=[json.dumps(p), json.dumps(payload())]) as transport:
            with patch.object(engine, "validate_interpretation", return_value=(True, [])):
                result = engine.generate_response_result(QUESTION, chart_context=SELECTED)
    assert result["status"] == "corrected"
    assert result["attempts"] == 2
    assert transport.call_count == 2
    assert "D1 Venus: Taurus" in result["answer"]

def test_two_invalid_answers_return_only_deterministic_reflection():
    with patch.object(engine, "_select_context", return_value=SELECTED):
        with patch.object(engine, "_request_groq", return_value="bad output Libra Aquarius") as transport:
            result = engine.generate_response_result(QUESTION, chart_context=SELECTED)
    assert result["status"] == "fallback"
    assert result["mode"] == "deterministic-python"
    assert result["attempts"] == 2
    assert "limited rule-based symbolic themes" in result["answer"]
    assert "Libra Aquarius" not in result["answer"]
    assert transport.call_count == 2

def test_existing_validator_not_bypassed():
    with patch.object(engine, "_select_context", return_value=SELECTED):
        with patch.object(engine, "_request_groq", return_value=json.dumps(payload())):
            with patch.object(engine, "validate_interpretation", return_value=(False, ["contradiction"])):
                result = engine.generate_response_result(QUESTION, chart_context=SELECTED)
    assert result["status"] == "fallback"

def test_grounded_transport_requests_strict_schema():
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    response = SimpleNamespace(
        choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=json.dumps(payload())))],
        usage=SimpleNamespace(total_tokens=100),
    )
    with patch.dict(engine.os.environ, {"GROQ_API_KEY": "mock-only"}):
        with patch.object(engine, "Groq") as factory:
            create = factory.return_value.__enter__.return_value.chat.completions.create
            create.return_value = response
            engine._request_groq(grounded_messages(QUESTION, grounding()), 1800)
            kwargs = create.call_args.kwargs
            assert kwargs["model"] == "openai/gpt-oss-120b"
            assert kwargs["response_format"]["json_schema"]["strict"] is True
            assert kwargs["response_format"]["type"] == "json_schema"
            engine._request_groq([{"role": "user", "content": "Explain Tarot"}], 1800)
            assert "response_format" not in create.call_args.kwargs

def test_429_never_retries_or_switches_model():
    with patch.object(engine, "_select_context", return_value=SELECTED):
        with patch.object(engine, "_request_groq", side_effect=engine.GroqGenerationError(429, "Wait")) as transport:
            with pytest.raises(engine.GroqGenerationError) as error:
                engine.generate_response_result(QUESTION, chart_context=SELECTED)
    assert error.value.status_code == 429
    assert transport.call_count == 1
