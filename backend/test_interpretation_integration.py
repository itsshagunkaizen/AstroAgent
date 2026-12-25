import json
import pytest
from unittest.mock import patch
from app import ollama_client
CHART_CONTEXT = {
    "ascendant": {
        "sign": "Libra",
        "nakshatra": "Swati",
        "pada": 2,
    }
}
class FakeResponse:
    def __init__(self, answer):
        self.answer = answer
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return json.dumps({
            "message": {
                "content": self.answer
            }
        }).encode("utf-8")
def test_generate_response_blocks_contradictory_ascendant():
    def fake_urlopen(request, timeout=None):
        return FakeResponse(
            "Ascendant: Virgo. Nakshatra: Swati. Pada 2."
        )
    with patch.object(
        ollama_client,
        "_request_groq",
        side_effect=_groq_test_adapter(fake_urlopen),
    ):
        with pytest.raises(
            RuntimeError,
            match="failed factual validation",
        ):
            ollama_client._generate_response_once(
                "What is my Ascendant?",
                chart_context=CHART_CONTEXT,
            )
def test_generate_response_allows_valid_ascendant():
    def fake_urlopen(request, timeout=None):
        return FakeResponse(
            "Ascendant: Libra. Nakshatra: Swati. Pada 2."
        )
    with patch.object(
        ollama_client,
        "_request_groq",
        side_effect=_groq_test_adapter(fake_urlopen),
    ):
        answer = ollama_client.generate_response(
            "What is my Ascendant?",
            chart_context=CHART_CONTEXT,
        )
    assert "Libra" in answer
PLANET_CHART_CONTEXT = {
    "birth_chart": {
        "planets": {
            "Sun": {"sign": "Taurus"},
            "Moon": {"sign": "Aquarius"},
        }
    }
}
def test_generate_response_blocks_wrong_planet_sign():
    def fake_urlopen(request, timeout=None):
        return FakeResponse(
            "Sun is in Virgo."
        )
    with patch.object(
        ollama_client,
        "_request_groq",
        side_effect=_groq_test_adapter(fake_urlopen),
    ):
        with pytest.raises(
            RuntimeError,
            match="failed factual validation",
        ):
            ollama_client._generate_response_once(
                "What is my Sun sign?",
                chart_context=PLANET_CHART_CONTEXT,
            )
def test_generate_response_allows_correct_planet_sign():
    def fake_urlopen(request, timeout=None):
        return FakeResponse(
            "Sun is in Taurus."
        )
    with patch.object(
        ollama_client,
        "_request_groq",
        side_effect=_groq_test_adapter(fake_urlopen),
    ):
        answer = ollama_client.generate_response(
            "What is my Sun sign?",
            chart_context=PLANET_CHART_CONTEXT,
        )
    assert "Taurus" in answer


def _groq_test_adapter(fake):
    import json
    from types import SimpleNamespace
    def invoke(messages, max_tokens):
        request = SimpleNamespace(data=json.dumps({"messages": messages}).encode("utf-8"))
        return json.loads(fake(request).read().decode("utf-8"))["message"]["content"]
    return invoke
