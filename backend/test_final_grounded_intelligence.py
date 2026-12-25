import json
import sys
from copy import deepcopy
from types import ModuleType
from unittest.mock import patch
import pytest
from app import grounded_readings as gr
from app import ollama_client as engine

Q = "Mujhe meri kundali ke according career aur financial independence ke baare mein batao."
SETTINGS = {"zodiac":"sidereal","ayanamsha":"Lahiri","house_system":"whole_sign"}
def context():
    return {
        "chart_status":"calculated",
        "calculation_datetime":"2026-12-23T20:00:00+05:30",
        "birth_details":{"date":"2007-06-08","latitude":30.3782,"longitude":76.7767,"timezone":"Asia/Kolkata"},
        "birth_chart":{
            "calculation_settings":dict(SETTINGS),
            "ascendant":{"sign":"Libra"},
            "planets":{"Venus":{"sign":"Cancer","whole_sign_house":10},
                       "Saturn":{"sign":"Cancer","whole_sign_house":10},
                       "Moon":{"sign":"Aquarius","whole_sign_house":5}},
        },
        "selected_divisional_charts":{"charts":{
            "D10":{"placements":{"Saturn":{"sign":"Scorpio","house":10}}},
            "D2":{"placements":{"Jupiter":{"sign":"Leo","house":1}}},
            "D9":{"placements":{"Venus":{"sign":"Virgo","house":9}}},
            "D24":{"placements":{"Mercury":{"sign":"Leo","house":3}}},
            "D20":{"placements":{"Jupiter":{"sign":"Pisces","house":4}}},
        }},
        "natal_house_lords":{"10":"Moon"},
        "current_mahadasha":{"lord":"Saturn","start":"2020-02-24T19:14:00+05:30","end":"2039-02-24T09:49:00+05:30",
            "antardashas":[{"antardasha_lord":"Sun","start":"2030-02-15T02:18:00+05:30","end":"2031-01-26T00:00:00+05:30"}]},
        "current_antardasha":{"antardasha_lord":"Venus","start":"2026-12-16T11:52:00+05:30","end":"2030-02-15T02:18:00+05:30"},
        "current_pratyantardasha":{"pratyantardasha_lord":"Venus","start":"2026-12-16T11:52:00+05:30","end":"2027-06-27T06:16:00+05:30"},
    }

def sample_snapshot(settings=None):
    return {"calculation_settings":dict(settings or SETTINGS),
            "ascendant":{"sign":"Aries"},
            "planets":{"Jupiter":{"sign":"Cancer","retrograde":True},
                       "Saturn":{"sign":"Pisces","retrograde":False}}}

def calculate_snapshot(raw, supplied=None):
    from unittest.mock import Mock
    module=ModuleType("app.astrology.chart")
    module.calculate_birth_chart=Mock(return_value=supplied or sample_snapshot())
    with patch.dict(sys.modules, {"app.astrology.chart":module}):
        result=gr._transit_snapshot(raw)
    return result, module.calculate_birth_chart

def enriched(transits=True):
    raw=context()
    with patch.object(gr, "_transit_snapshot", return_value={"Transit.Jupiter":"Transit Jupiter: Cancer, natal whole-sign House 10 (snapshot 2026-12-23T20:00:00+05:30)"} if transits else None):
        selected=gr.enrich_selected_context(raw, raw, Q)
    return selected

def payload(use_transit=True):
    return {"sections":[
        {"title":"Career direction","evidence":["D1.Lord10","D1.Venus","D10.Saturn"],
            "interpretation":"Venus and Saturn symbolically suggest balancing creativity with sustained professional discipline."},
        {"title":"Financial independence","evidence":["D2.Jupiter","D1.Saturn"],
            "interpretation":"Jupiter and Saturn symbolically suggest a tension between expansion and patience. This does not establish an income milestone."},
        {"title":"Current phase","evidence":["Current.MD","Current.AD","Next.AD"]+(["Transit.Jupiter"] if use_transit else []),
            "interpretation":"Saturn and Venus symbolize developing consistent work and collaboration. A concrete employment outcome cannot be determined."},
    ]}

def test_transits_use_natal_ascendant_not_snapshot_ascendant():
    result, calc=calculate_snapshot(context())
    assert "natal whole-sign House 10" in result["Transit.Jupiter"]
    assert "Retrograde" in result["Transit.Jupiter"]
    assert "natal whole-sign House 6" in result["Transit.Saturn"]
    assert calc.call_args.args[0]=="2026-12-23T20:00:00+05:30"

def test_transit_rejects_mismatched_ayanamsha():
    result,_=calculate_snapshot(context(), sample_snapshot(dict(SETTINGS,ayanamsha="Raman")))
    assert result is None

def test_no_transit_without_valid_details():
    raw=context();raw.pop("birth_details")
    result,_=calculate_snapshot(raw)
    assert result is None

def test_enrich_does_not_mutate_context():
    raw=context();old=deepcopy(raw)
    with patch.object(gr,"_transit_snapshot",return_value={}):
        result=gr.enrich_selected_context(raw,raw,Q)
    assert raw==old
    assert result is not raw
    assert "Next.AD" in result["_grounded_next"]

def test_next_period_is_exact_and_not_extrapolated():
    selected=enriched()
    facts=gr.build_grounding(Q,selected).facts
    assert "2030-02-15T02:18:00+05:30" in facts["Next.AD"]
    assert "Next.MD" not in facts
    assert "Next.PD" not in facts
    raw=context()
    raw["current_mahadasha"]["antardashas"][0]["start"]="2030-02-16T02:18:00+05:30"
    with patch.object(gr,"_transit_snapshot",return_value={}):
        result=gr.enrich_selected_context(raw,raw,Q)
    assert "Next.AD" not in result["_grounded_next"]

def test_period_date_precision_not_invented():
    only_dates=gr._period_label({"lord":"Saturn","start":"2020-01-01","end":"2039-01-01"},"lord","Current Mahadasha")
    assert "2020-01-01 to 2039-01-01" in only_dates
    exact=gr._period_label({"lord":"Saturn","start":"2020-01-01T01:02:03.123456+05:30","end":"2039-01-01T01:02:03.987654+05:30"},"lord","Current Mahadasha")
    assert "03.123456" in exact and "03.987654" in exact

def test_lord_placement_enriched():
    facts=gr.build_grounding(Q,context()).facts
    assert facts["D1.Lord10"]=="D1 House 10 lord: Moon | D1 Moon: Aquarius, House 5"

@pytest.mark.parametrize("question,division",[
    ("Meri shaadi ke baare mein batao.","D9"),
    ("Meri padhai kaise chalegi?","D24"),
    ("Meri spirituality ke baare mein batao.","D20"),
])
def test_new_domains_ground_only_supplied_charts(question,division):
    grounded=gr.build_grounding(question,context())
    assert division in grounded.required_charts
    raw=context();del raw["selected_divisional_charts"]["charts"][division]
    assert gr.build_grounding(question,raw) is None

@pytest.mark.parametrize("question",[
    "KP career","Tarot career","Numerology for finance","Career in 2028",
    "Show career house","Analyse my health and career","Marriage compatibility",
    "Spiritual past life","Career current transits",
])
def test_special_routes_unchanged(question):
    raw=context()
    with patch.object(gr,"_transit_snapshot") as transit:
        assert gr.enrich_selected_context(raw,raw,question) is raw
        transit.assert_not_called()

def test_short_followup_resolves_last_topic():
    history=[{"role":"user","content":Q},{"role":"assistant","content":"Unverified placements"}]
    q=gr.resolve_reading_question("Kab tak?",history)
    assert "career" in q and "finance" in q
    assert "Unverified placements" not in q
    assert gr.resolve_reading_question("Kab tak?",[{"role":"user","content":"Tarot career"}])=="Kab tak?"

def test_grounded_periods_and_transit_render_verified_facts():
    selected=enriched()
    grounding=gr.build_grounding(Q,selected)
    result=gr.parse_grounded_answer(json.dumps(payload()),grounding)
    assert "Next Antardasha: Sun (2030-02-15T02:18:00+05:30" in result
    assert "Transit Jupiter: Cancer, natal whole-sign House 10" in result
    assert "2030" not in result.model_text
    assert "Cancer" not in result.model_text

def test_missing_current_period_citations_blocked():
    grounding=gr.build_grounding(Q,enriched())
    p=payload();p["sections"][2]["evidence"].remove("Current.AD")
    with pytest.raises(gr.GroundingError,match="current major"):
        gr.parse_grounded_answer(json.dumps(p),grounding)

def test_missing_transit_citation_blocked_only_if_available():
    grounding=gr.build_grounding(Q,enriched())
    with pytest.raises(gr.GroundingError,match="transit"):
        gr.parse_grounded_answer(json.dumps(payload(False)),grounding)
    grounding=gr.build_grounding(Q,enriched(False))
    answer=gr.parse_grounded_answer(json.dumps(payload(False)),grounding)
    assert "No verified transit snapshot" in answer

def test_wrong_timing_prose_still_rejected():
    p=payload();p["sections"][2]["interpretation"]="You will definitely get a job in 2027 and become rich."
    with pytest.raises(gr.GroundingError):
        gr.parse_grounded_answer(json.dumps(p),gr.build_grounding(Q,enriched()))

def test_engine_uses_one_request_when_valid():
    selected=enriched()
    with patch.object(engine,"_select_context",return_value=selected):
        with patch.object(engine,"_request_groq",return_value=json.dumps(payload())) as transport:
            with patch.object(engine,"validate_interpretation",return_value=(True,[])):
                result=engine.generate_response_result(Q,chart_context=context())
    assert result["status"]=="success"
    assert result["attempts"]==1 and transport.call_count==1
    assert "Calculated period reference" in result["answer"]

def test_retry_does_not_recalculate_transits():
    selected=enriched()
    bad=payload();bad["sections"][2]["evidence"].remove("Transit.Jupiter")
    with patch.object(engine,"_select_context",return_value=selected) as select:
        with patch.object(engine,"_request_groq",side_effect=[json.dumps(bad),json.dumps(payload())]) as transport:
            with patch.object(engine,"validate_interpretation",return_value=(True,[])):
                result=engine.generate_response_result(Q,chart_context=context())
    assert result["status"]=="corrected"
    assert transport.call_count==2 and select.call_count==1
    assert transport.call_args_list[0].args[0][1]==transport.call_args_list[1].args[0][1]
