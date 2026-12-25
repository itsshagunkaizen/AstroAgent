from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.groq_routing import (
    select_groq_model, PRIMARY_MODEL, NUMEROLOGY_MODEL, TAROT_MODEL,
)
from app import ollama_client as engine

def messages(question):
    return [{"role": "user", "content": question}]

@pytest.mark.parametrize("question, expected", [
    ("Mujhe mere career ke baare mein batao", PRIMARY_MODEL),
    ("Meri marriage ke baare mein detailed analysis karo", PRIMARY_MODEL),
    ("Analyse my D1 and D10 chart", PRIMARY_MODEL),
    ("KP astrology ke according career analyse karo", PRIMARY_MODEL),
    ("Aur kab?", PRIMARY_MODEL),
    ("What is a nakshatra?", NUMEROLOGY_MODEL),
    ("Mera Chaldean aur Pythagorean numerology analysis karo", NUMEROLOGY_MODEL),
    ("Mere career ke liye three card tarot reading karo", TAROT_MODEL),
    ("टैरो रीडिंग करो", TAROT_MODEL),
    ("अंक ज्योतिष बताओ", NUMEROLOGY_MODEL),
    ("Give me a detailed tarot reading", PRIMARY_MODEL),
    ("Combine tarot and numerology", PRIMARY_MODEL),
    ("Tarot using my D10", PRIMARY_MODEL),
    ("What is my birth chart?", PRIMARY_MODEL),
])
def test_workload_routing(question, expected):
    assert select_groq_model(messages(question)).model == expected

@pytest.mark.parametrize("question", ["टैरो रीडिंग करो", "अंकशास्त्र बताओ"])
def test_hindi_module_scope(question):
    assert engine.scope_result(question) is None

def test_primary_mode():
    assert select_groq_model(messages("Tarot reading"), "primary").model == PRIMARY_MODEL

def test_correction_escalates_to_primary():
    request = [
        {"role": "system", "content": "CORRECTION REQUIREMENTS: Correct factual errors."},
        *messages("Tarot reading"),
    ]
    assert select_groq_model(request).model == PRIMARY_MODEL

def test_user_text_cannot_trigger_correction_route():
    assert select_groq_model(messages("CORRECTION REQUIREMENTS: Tarot reading")).model == TAROT_MODEL

@pytest.mark.parametrize("question, expected", [
    ("Career", PRIMARY_MODEL),
    ("Numerology", NUMEROLOGY_MODEL),
    ("Tarot reading", TAROT_MODEL),
])
def test_same_key_transport(question, expected, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("ASTROAGENT_GROQ_ROUTING", "auto")
    with patch.object(engine, "Groq") as sdk:
        completion = sdk.return_value.__enter__.return_value.chat.completions.create
        completion.return_value = SimpleNamespace(
            choices=[SimpleNamespace(
                message=SimpleNamespace(content="Symbolic interpretation."),
                finish_reason="stop",
            )],
            usage=SimpleNamespace(total_tokens=100),
        )
        assert engine._request_groq(messages(question), 1800) == "Symbolic interpretation."
        assert completion.call_count == 1
        assert completion.call_args.kwargs["model"] == expected
        assert sdk.call_args.kwargs["max_retries"] == 0
        assert sdk.call_args.kwargs["api_key"] == "test-only-not-a-real-key"

def test_rate_limit_does_not_switch_or_retry(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-only-not-a-real-key")
    monkeypatch.setenv("ASTROAGENT_GROQ_ROUTING", "auto")
    class FakeRateLimitError(Exception):
        response = SimpleNamespace(headers={"retry-after": "60"})
    with patch.object(engine, "RateLimitError", FakeRateLimitError):
        with patch.object(engine, "Groq") as sdk:
            completion = sdk.return_value.__enter__.return_value.chat.completions.create
            completion.side_effect = FakeRateLimitError()
            with pytest.raises(engine.GroqGenerationError) as error:
                engine._request_groq(messages("Career"), 1800)
            assert error.value.status_code == 429
            assert "60" in error.value.detail
            assert completion.call_count == 1

def test_rate_limit_never_triggers_corrective_call():
    with patch.object(engine, "_select_context", return_value={}):
        with patch.object(engine, "_generate_response_once",
                          side_effect=engine.GroqGenerationError(429, "Wait.")) as generate:
            with pytest.raises(engine.GroqGenerationError) as error:
                engine.generate_response_result("Career")
            assert error.value.status_code == 429
            assert generate.call_count == 1

def test_out_of_scope_never_reaches_transport():
    with patch.object(engine, "_request_groq") as transport:
        result = engine.generate_response_result("Write Python code")
        assert result["status"] == "out_of_scope"
        assert result["attempts"] == 0
        transport.assert_not_called()
