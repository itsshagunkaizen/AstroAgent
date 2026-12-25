import json
from unittest.mock import patch
import pytest
from app import grounded_readings as gr
from app import ollama_client as engine
from test_final_grounded_intelligence import Q, context, enriched, payload

def grounding():
    return gr.build_grounding(Q,enriched())

def data(text):
    p=payload()
    p["sections"][0]["evidence"] += ["D1.Saturn","D1.Moon"]
    p["sections"][0]["interpretation"]=text
    return json.dumps(p)

@pytest.mark.parametrize("text",[
    "D1 Saturn is in the 10th house, traditionally connected with sustained professional discipline.",
    "Saturn sits in the tenth house and suggests a reflective theme of sustained effort in career development.",
    "D1 Venus and Saturn occupy the 10th house and traditionally suggest sustained effort and cooperation.",
    "D1 Saturn: House 10 indicates a traditional theme of perseverance and professional responsibility.",
    "D10 Saturn in the 10th house symbolizes patience, responsibility and sustained work in professional life.",
    "D1 House 10 contains Venus and Saturn, traditionally connected with creativity and disciplined development.",
    "Venus and Saturn in the 10th house bring traditional themes of cooperation and long-term professional development.",
])
def test_correct_houses(text):
    answer=gr.parse_grounded_answer(data(text),grounding())
    assert "House 10 (" in answer
    assert "House 10 (" not in answer.model_text

@pytest.mark.parametrize("text",[
    "Moon is lord of the 10th house and traditionally represents adaptability in professional life.",
    "Moon, lord of the 10th house, symbolizes reflection and adaptability in career development.",
    "The 10th house lord is Moon and traditionally suggests adaptability and reflection in work.",
    "D1 Moon rules the 10th house, symbolically connecting work with adaptability and reflection.",
    "Lord of the 10th house: Moon traditionally suggests reflection and adaptability in professional life.",
    "D1 10th lord Moon brings a traditional emphasis on emotional awareness and reflective professional development.",
    "D1 House 10 is ruled by Moon and suggests reflective themes of adaptability and collaboration.",
])
def test_correct_house_lords(text):
    answer=gr.parse_grounded_answer(data(text),grounding())
    assert "Moon (D1 lord of House 10)" in answer
    assert "lord of" not in answer.model_text

@pytest.mark.parametrize("text",[
    "D1 Saturn in the 7th house suggests traditional themes of discipline and career advancement.",
    "D1 10th house contains Moon and Saturn, suggesting traditional themes of reflection and patience.",
    "D1 Venus and Moon occupy the 10th house, suggesting traditional themes of creativity and patience.",
    "Saturn is lord of the 10th house and symbolizes sustained effort in professional life.",
    "D10 Moon rules the 10th house and symbolizes sustained effort in professional life.",
    "D1 Saturn is the 10th lord and symbolizes sustained effort in professional life.",
    "The 10th house is ruled by Jupiter and symbolizes sustained growth in professional life.",
    "Moon is lord of the 7th house and symbolizes sustained growth in professional life.",
    "D10 Saturn in the 5th house traditionally indicates professional patience and structured growth.",
    "Moon is not lord of the 10th house and symbolizes adaptability in professional life.",
    "D1 Saturn occupies the 13th house and symbolizes discipline in professional life and growth.",
])
def test_wrong_houses_lords_rejected(text):
    with pytest.raises(gr.GroundingError):
        gr.parse_grounded_answer(data(text),grounding())

AMBIGUOUS = "The 10th house deserves a separate discussion."
GOOD_A = "The traditional interpretation emphasizes sustained effort, thoughtful collaboration and consistent professional development rather than quick, certain results."
GOOD_B = "These themes offer a way to reflect on working style and motivation, without establishing a concrete employment outcome."
MIXED = GOOD_A+" "+AMBIGUOUS+" "+GOOD_B

def test_strict_first_attempt_rejects_ambiguous():
    with pytest.raises(gr.GroundingError,match="10th"):
        gr.parse_grounded_answer(data(MIXED),grounding())

def test_correction_recovery_keeps_substantial_verified_text():
    answer=gr.parse_grounded_answer(data(MIXED),grounding(),recover_wording=True)
    assert answer.omitted_unverified_sentences==1
    assert "Partial AI interpretation" in answer
    assert GOOD_A in answer and GOOD_B in answer
    assert AMBIGUOUS not in answer
    assert AMBIGUOUS not in answer.model_text

def test_short_invalid_section_does_not_become_success():
    with pytest.raises(gr.GroundingError):
        gr.parse_grounded_answer(data(AMBIGUOUS+" "+GOOD_A),grounding(),recover_wording=True)

def test_known_contradiction_is_not_recovered():
    bad=GOOD_A+" D1 Saturn in House 7 shapes career. "+GOOD_B
    with pytest.raises(gr.GroundingError,match="contradiction"):
        gr.parse_grounded_answer(data(bad),grounding(),recover_wording=True)

def test_recovery_does_not_drop_specific_date_guard():
    bad=GOOD_A+" The 10th house deserves discussion in December. "+GOOD_B
    # On the original strict pass the first error may be numeric, but an
    # omitted ambiguous sentence must not appear anywhere in the result.
    answer=gr.parse_grounded_answer(data(bad),grounding(),recover_wording=True)
    assert "December" not in answer.model_text
    assert "deserves discussion in December" not in answer
    assert answer.omitted_unverified_sentences==1

def test_recovery_uses_two_calls_and_checks_retained_text():
    with patch.object(engine,"_select_context",return_value=enriched()):
        with patch.object(engine,"_request_groq",return_value=data(MIXED)) as transport:
            with patch.object(engine,"validate_interpretation",return_value=(True,[])) as validator:
                result=engine.generate_response_result(Q,chart_context=context())
    assert result["status"]=="corrected"
    assert result["attempts"]==2 and transport.call_count==2
    assert result["omitted_unverified_sentences"]==1
    assert "Partial AI interpretation" in result["answer"]
    assert AMBIGUOUS not in validator.call_args.args[0]

def test_legacy_validator_still_rejects_recovered_text():
    with patch.object(engine,"_select_context",return_value=enriched()):
        with patch.object(engine,"_request_groq",return_value=data(MIXED)) as transport:
            with patch.object(engine,"validate_interpretation",return_value=(False,["contradiction"])):
                result=engine.generate_response_result(Q,chart_context=context())
    assert result["status"]=="fallback"
    assert transport.call_count==2

def test_actual_legacy_validator_accepts_verified_house_and_lord_text():
    for text in [
        "D1 Saturn in the 10th house suggests sustained professional discipline and careful long-term development.",
        "Moon is lord of the 10th house, traditionally connected with adaptable professional themes.",
        MIXED,
    ]:
        a=gr.parse_grounded_answer(data(text),grounding(),recover_wording=True)
        valid,errors=engine.validate_interpretation(a.model_text,context(),question=Q)
        assert valid, errors

def test_extra_quota_error_not_retried():
    with patch.object(engine,"_select_context",return_value=enriched()):
        with patch.object(engine,"_request_groq",side_effect=engine.GroqGenerationError(429,"Wait")) as transport:
            with pytest.raises(engine.GroqGenerationError):
                engine.generate_response_result(Q,chart_context=context())
    assert transport.call_count==1
