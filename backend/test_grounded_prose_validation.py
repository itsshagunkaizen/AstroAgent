import json
import pytest
from unittest.mock import patch
from app import grounded_readings as gr
from app import ollama_client as engine
from test_final_grounded_intelligence import Q, enriched, payload, context

def grounding():
    return gr.build_grounding(Q, enriched())

def with_text(value, *, section=0, heading=False):
    data = payload()
    data["sections"][section]["title" if heading else "interpretation"] = value
    return json.dumps(data)

@pytest.mark.parametrize("text", [
    "Different aspects of career point towards flexibility. These are symbolic themes rather than fixed outcomes.",
    "Career house themes can be connected to discipline and collaboration, but success is not assured.",
    "D1 and D10 indicate a traditional focus on sustained work, creativity and professional development.",
    "उच्च शिक्षा और रचनात्मक कार्य के पहलू आत्मचिंतन में मदद कर सकते हैं। यह परिणाम की गारंटी नहीं है।",
    "The current dasha can be read symbolically, but it establishes no reliable outcome.",
])
def test_symbolic_language_allowed(text):
    answer = gr.parse_grounded_answer(with_text(text), grounding())
    assert text in answer

@pytest.mark.parametrize("title", [
    "1. Career and work",
    "2) D1 and D10 Career",
    "Current Dasha and Transit",
    "Professional aspects",
])
def test_heading_vocabulary_allowed(title):
    answer = gr.parse_grounded_answer(with_text(title, heading=True), grounding())
    assert "Career" in answer or "Professional" in answer or "Current Dasha" in answer

def test_correct_cited_periods_allowed():
    text = "Current Saturn Mahadasha and Venus Antardasha suggest patience and collaboration as traditional symbolic themes."
    a = gr.parse_grounded_answer(with_text(text, section=2), grounding())
    assert text in a

def test_reported_profile_period_labels_allowed():
    selected = enriched()
    selected["current_mahadasha"]["lord"] = "Rahu"
    selected["current_pratyantardasha"]["pratyantardasha_lord"] = "Saturn"
    g = gr.build_grounding(Q, selected)
    p = payload()
    p["sections"][2]["evidence"] = ["Current.MD", "Current.AD", "Current.PD", "Transit.Jupiter"]
    p["sections"][2]["title"] = "Current Dasha and Gochar"
    p["sections"][2]["interpretation"] = "Abhi Rahu Mahadasha, Venus Antardasha aur Saturn Pratyantardasha ko ambition, cooperation aur patience ke symbolic themes ke roop mein dekh sakte hain."
    answer = gr.parse_grounded_answer(json.dumps(p),g)
    assert "Rahu Mahadasha" in answer

def test_correct_next_period_in_scope_allowed():
    text = "Next Sun Antardasha symbolizes visibility and responsibility without promising a specific event."
    a = gr.parse_grounded_answer(with_text(text, section=2), grounding())
    assert text in a

@pytest.mark.parametrize("text", [
    "Current Venus Mahadasha points towards career advancement and financial independence.",
    "Current Saturn Antardasha points towards career advancement and financial independence.",
    "Next Venus Antardasha promises career advancement and financial independence.",
    "Current Rahu Mahadasha represents ambition and unconventional paths.",
    "Current Mahadasha is Venus and this signifies career development.",
    "Venus ki Mahadasha career mein steady development se jud sakti hai.",
    "Saturn is in Libra and professional success will follow.",
    "Saturn sits in the tenth house, symbolically indicating discipline.",
    "Mercury is placed in House 7 with significant symbolic influence.",
    "Saturn aspects Jupiter and this combination suggests success.",
    "Jupiter is retrograde and this is important for career prospects.",
    "Success is guaranteed in 2028 through sustained professional work.",
    "You will find employment within six months through sustained effort.",
    "The next period starts in December and influences work.",
    "D60 indicates major changes in professional life.",
])
def test_wrong_or_unsupported_facts_still_rejected(text):
    with pytest.raises(gr.GroundingError, match="Section 3 interpretation"):
        gr.parse_grounded_answer(with_text(text, section=2), grounding())

def test_named_period_must_be_in_same_section_evidence():
    text = "Current Saturn Mahadasha symbolically emphasizes discipline and steady professional growth."
    with pytest.raises(gr.GroundingError, match="Current.MD"):
        gr.parse_grounded_answer(with_text(text), grounding())

def test_correction_gets_exact_fragment():
    with pytest.raises(gr.GroundingError, match="Libra") as err:
        gr.parse_grounded_answer(with_text("Saturn is in Libra and this influences career development."), grounding())
    messages=gr.grounded_messages(Q,grounding(),correction_errors=err.value.errors)
    assert "Libra" in messages[2]["content"]
    assert "CORRECTION REQUIREMENTS:" in messages[2]["content"]

def test_previous_validator_remains_active():
    data = payload()
    data["sections"][0]["title"] = "Career aspects"
    with patch.object(engine,"_select_context",return_value=enriched()):
        with patch.object(engine,"_request_groq",return_value=json.dumps(data)):
            with patch.object(engine,"validate_interpretation",return_value=(False,["test contradiction"])) as validator:
                result=engine.generate_response_result(Q,chart_context=context())
    assert result["status"]=="fallback"
    assert validator.call_count==2

def test_successful_refined_prose_needs_one_request():
    data=payload()
    data["sections"][0]["title"]="1. D1 and D10 Career"
    data["sections"][2]["interpretation"]="Current Saturn Mahadasha and Venus Antardasha suggest patience and collaboration as traditional symbolic themes."
    with patch.object(engine,"_select_context",return_value=enriched()):
        with patch.object(engine,"_request_groq",return_value=json.dumps(data)) as request:
            with patch.object(engine,"validate_interpretation",return_value=(True,[])):
                result=engine.generate_response_result(Q,chart_context=context())
    assert result["status"]=="success"
    assert request.call_count==1
