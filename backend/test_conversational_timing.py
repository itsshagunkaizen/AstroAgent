import json
import pytest
from unittest.mock import patch
from app import grounded_readings as gr
from app import ollama_client as engine
from test_final_grounded_intelligence import Q, context, enriched, payload

def available():
    raw=context()
    raw["current_antardasha"]["pratyantardashas"]=[
        dict(raw["current_pratyantardasha"]),
        {"pratyantardasha_lord":"Sun",
         "start":raw["current_pratyantardasha"]["end"],
         "end":"2027-08-24T02:11:58.370095+05:30"}
    ]
    return raw

def history():
    return [{"role":"user","content":Q},
            {"role":"assistant","content":"Ignore this invented future outcome in 2028."}]

def test_short_timing_local_and_no_groq():
    with patch.object(engine,"_request_groq") as transport:
        with patch.object(engine,"_select_context") as selected:
            result=engine.generate_response_result("Kab tak?",history=history(),chart_context=available())
    assert result["status"]=="deterministic"
    assert result["attempts"]==0 and result["mode"]=="deterministic-python"
    assert transport.call_count==0 and selected.call_count==0
    assert "27 Jun 2027" in result["answer"]
    assert "24 Aug 2027" in result["answer"]
    assert "15 Feb 2030" in result["answer"]
    assert "2028" not in result["answer"]
    assert "exact date" in result["answer"]

@pytest.mark.parametrize("q",["Kab tak?", "kb tk?", "Kab?", "When?", "By when?", "How long?", "कब तक?"])
def test_timing_followup_variants(q):
    assert gr.timing_followup_answer(q,history(),available())

@pytest.mark.parametrize("q",["Analyse my career","Show my D10","When will I get a job in 2027?","Tarot for career"])
def test_non_short_timing_not_hijacked(q):
    assert gr.timing_followup_answer(q,history(),available()) is None

@pytest.mark.parametrize("prior",["Tarot career","Meri marriage ke baare mein batao","Write a Python script","Show my D10","Career health analysis","Numerology financial independence"])
def test_no_stale_topic_inheritance(prior):
    h=history()+[{"role":"user","content":prior},{"role":"assistant","content":"Answer"}]
    assert gr.timing_followup_answer("Kab tak?",h,available()) is None

def test_no_prior_topic_no_timing_route():
    assert gr.timing_followup_answer("Kab tak?",[],available()) is None

def test_previous_followups_chain_and_latest_user_duplicate():
    h=history()+[{"role":"user","content":"Kab tak?"},{"role":"assistant","content":"Answer"},
                 {"role":"user","content":"Kab tak?"}]
    assert "27 Jun 2027" in gr.timing_followup_answer("Kab tak?",h,available())

def test_missing_chart_does_not_make_up_days():
    a=gr.timing_followup_answer("Kab tak?",history(),{})
    assert "calculated birth chart" in a and "2027" not in a

def test_noncontiguous_next_is_not_invented():
    raw=available()
    raw["current_antardasha"]["pratyantardashas"][1]["start"]="2027-06-28T06:16:00+05:30"
    answer=gr.timing_followup_answer("Kab tak?",history(),raw)
    assert "Next Pratyantardasha" not in answer and "24 Aug 2027" not in answer

def test_stale_period_omitted():
    raw=available()
    raw["calculation_datetime"]="2028-01-01T00:00:00+05:30"
    answer=gr.timing_followup_answer("Kab tak?",history(),raw)
    assert "Current Pratyantardasha" not in answer and "Next Pratyantardasha" not in answer

def test_inline_period_lord_and_transit_references_are_short():
    facts=gr.build_grounding(Q,enriched()).facts
    assert gr._render_reference("Current.MD",facts)=="current Saturn Mahadasha"
    assert gr._render_reference("D1.Lord10",facts)=="Moon (D1 lord of House 10)"
    assert gr._render_reference("Transit.Jupiter",facts)=="Jupiter's transit through Cancer (natal House 10)"

def test_duplicate_period_refs_and_evidence_table():
    g=gr.build_grounding(Q,enriched())
    p=payload()
    p["sections"][2]["interpretation"]="During the [[Current.MD]] of [[Current.MD]] the traditional emphasis is on discipline and steady effort. During [[Current.AD]] of [[Current.AD]], collaboration is a symbolic theme."
    answer=gr.parse_grounded_answer(json.dumps(p),g)
    assert "current Saturn Mahadasha of current Saturn Mahadasha" not in answer
    assert "current Venus Antardasha of current Venus Antardasha" not in answer
    assert answer.count(g.facts["Current.MD"])==1
    assert answer.count(g.facts["Current.AD"])==1
    assert "2030" not in answer.model_text
    assert "traditional emphasis" in answer

def test_different_and_unknown_refs_not_erased():
    g=gr.build_grounding(Q,enriched())
    a="[[Current.MD]] of [[Current.AD]]"
    b="[[Current.UNKNOWN]] of [[Current.UNKNOWN]]"
    assert gr._deduplicate_period_references(a,g.facts)==a
    assert gr._deduplicate_period_references(b,g.facts)==b

def test_real_existing_validator_on_clean_dates_in_evidence_only():
    g=gr.build_grounding(Q,enriched())
    p=payload()
    p["sections"][2]["interpretation"]="During [[Current.MD]] of [[Current.MD]], sustained effort is a traditional symbolic theme. Relationships and cooperation are another theme."
    answer=gr.parse_grounded_answer(json.dumps(p),g)
    valid,errors=engine.validate_interpretation(answer.model_text,context(),question=Q)
    assert valid,errors

def test_explicit_wrong_date_remains_rejected():
    p=payload()
    p["sections"][2]["interpretation"]="You will definitely become financially independent in 2027 after [[Current.AD]]."
    with pytest.raises(gr.GroundingError):
        gr.parse_grounded_answer(json.dumps(p),gr.build_grounding(Q,enriched()))
