import json
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from app import grounded_readings as gr
from app import ollama_client as engine
from test_final_grounded_intelligence import Q, enriched, payload, context

def grounding():
    return gr.build_grounding(Q,enriched())

def with_text(text, section=0, heading=False):
    p=payload()
    p["sections"][section]["title" if heading else "interpretation"]=text
    return json.dumps(p)

@pytest.mark.parametrize("text",[
    "Your Libra ascendant brings a traditional emphasis on balance, cooperation and interpersonal abilities.",
    "Aapka Libra lagna collaboration aur balanced judgement ki symbolic theme se juda hai.",
    "Ascendant is Libra, traditionally associated with balance and cooperation.",
    "Aapka ascendAnt in Libra traditionally suggests a theme of balanced relationships and cooperation.",
    "तुला लग्न संतुलन और सहयोग की पारंपरिक प्रतीकात्मक थीम से जुड़ा है।",
    "Libra rising suggests an emphasis on cooperation and balance in symbolic career analysis.",
])
def test_verified_libra_ascendant_allowed(text):
    a=gr.parse_grounded_answer(with_text(text),grounding())
    assert "Libra ascendant" in a
    assert "D1 Ascendant: Libra" in a
    assert "Libra" not in a.model_text

@pytest.mark.parametrize("text",[
    "Your Scorpio ascendant indicates a symbolic inclination toward collaborative professional work.",
    "D1 Venus in Libra is the basis of your career symbolism and earning potential.",
    "D1 Saturn in Virgo suggests sustained professional development and practical work.",
    "D10 Saturn in Cancer suggests career growth through discipline and patience.",
    "D1 Saturn in Cancer, House 7 suggests career themes that develop through steady effort.",
    "Libra is your professional sign and guarantees substantial financial growth.",
    "D10 Libra ascendant gives you a traditional interest in collaborative professional growth.",
    "Your ascendant is not Libra and you favor cooperation in industry.",
    "Not Libra ascendant but a focus on tradition and balance is indicated.",
    "Libra ascendant in D10 suggests professional symbolic growth and balance.",
])
def test_wrong_or_ambiguous_claim_still_rejected(text):
    with pytest.raises(gr.GroundingError):
        gr.parse_grounded_answer(with_text(text),grounding())

def test_verified_natal_planet_and_house():
    a=gr.parse_grounded_answer(with_text("D1 Saturn in Cancer, House 10 suggests traditional themes of sustained professional discipline."),grounding())
    assert "Saturn in Cancer, House 10 (D1)" in a
    assert "Cancer" not in a.model_text

def test_verified_divisional_planet():
    a=gr.parse_grounded_answer(with_text("D10 Saturn in Scorpio points to traditional symbolism of patience and sustained professional development."),grounding())
    assert "Saturn in Scorpio (D10)" in a
    assert "Scorpio" not in a.model_text

def test_literal_reference_renders_python_fact():
    a=gr.parse_grounded_answer(with_text("Your [[D1.Ascendant]] is a traditional factor for reflecting on cooperation and balance."),grounding())
    assert "Libra ascendant" in a
    assert "D1 Ascendant: Libra" in a
    assert "[[" not in a

def test_invalid_inline_ref_rejected():
    with pytest.raises(gr.GroundingError,match="Unknown inline reference"):
        gr.parse_grounded_answer(with_text("Your [[D60.Mars]] indicates an important traditional career theme."),grounding())

def test_duplicate_ids_deduplicated():
    p=payload();p["sections"][0]["evidence"] += ["D1.Venus","D1.Venus"]
    sections,used=gr._parse(json.dumps(p),grounding().facts)
    assert sections[0]["evidence"].count("D1.Venus")==1

def test_formatting_only_id_normalized():
    p=payload();p["sections"][0]["evidence"][1]=" d1 / venus "
    sections,_=gr._parse(json.dumps(p),grounding().facts)
    assert "D1.Venus" in sections[0]["evidence"]

def test_invalid_id_not_invented_and_reported():
    p=payload();p["sections"][0]["evidence"][1]="D10.Neptune"
    with pytest.raises(gr.GroundingError,match="D10.Neptune"):
        gr.parse_grounded_answer(json.dumps(p),grounding())

def test_enum_contains_exact_calculated_ids():
    g=grounding()
    fmt=gr.grounded_response_format(gr.grounded_messages(Q,g))
    it=fmt["json_schema"]["schema"]["properties"]["sections"]["items"]["properties"]["evidence"]["items"]
    assert it["type"]=="string"
    assert set(it["enum"])==set(g.facts)
    assert "D10.Neptune" not in it["enum"]

def test_actual_transport_schema_constrains_ids():
    g=grounding()
    r=SimpleNamespace(choices=[SimpleNamespace(finish_reason="stop",message=SimpleNamespace(content=json.dumps(payload())))],usage=SimpleNamespace(total_tokens=100))
    with patch.dict(engine.os.environ,{"GROQ_API_KEY":"mock-only"}):
        with patch.object(engine,"Groq") as factory:
            create=factory.return_value.__enter__.return_value.chat.completions.create
            create.return_value=r
            engine._request_groq(gr.grounded_messages(Q,g),1800)
            schema=create.call_args.kwargs["response_format"]["json_schema"]["schema"]
            allowed=schema["properties"]["sections"]["items"]["properties"]["evidence"]["items"]["enum"]
            assert set(allowed)==set(g.facts)

def test_reported_libra_and_repeated_id_do_not_require_retry():
    p=payload()
    p["sections"][0]["interpretation"]="Your Libra ascendant symbolizes cooperation, while Venus and Saturn suggest creativity and sustained professional effort."
    p["sections"][0]["evidence"].append("D1.Venus")
    with patch.object(engine,"_select_context",return_value=enriched()):
        with patch.object(engine,"_request_groq",return_value=json.dumps(p)) as request:
            with patch.object(engine,"validate_interpretation",return_value=(True,[])) as valid:
                result=engine.generate_response_result(Q,chart_context=context())
    assert result["status"]=="success"
    assert request.call_count==1
    assert "Libra ascendant" in result["answer"]
    assert "Libra" not in valid.call_args.args[0]

def test_remainder_factual_guard_active():
    text="Your Libra ascendant symbolizes balance, but you will secure a job in 2028."
    with pytest.raises(gr.GroundingError,match="2028"):
        gr.parse_grounded_answer(with_text(text),grounding())
