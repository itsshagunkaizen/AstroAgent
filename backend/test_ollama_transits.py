import json
from unittest.mock import patch
from app import ollama_client
def test_current_transits_are_serialized_into_ollama_payload():
    fake_transits = {
        "calculation_time": "2026-10-17T06:00:00+00:00",
        "planets": [
            {
                "planet": "Venus",
                "sign": "Libra",
                "house": 1,
                "retrograde": True,
            }
        ],
    }
    captured = {}
    class FakeResponse:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({
                "message": {"content": "Transit test response"}
            }).encode("utf-8")
    def fake_urlopen(request, timeout=None):
        captured["payload"] = json.loads(
            request.data.decode("utf-8")
        )
        return FakeResponse()
    chart_context = {
        "chart_status": "calculated",
        "current_transits": fake_transits,
    }
    with patch.object(ollama_client, "_request_groq", side_effect=_groq_test_adapter(fake_urlopen)):
        answer = ollama_client.generate_response(
            "Explain my current transits",
            chart_context=chart_context,
        )
    assert answer == "Transit test response"
    messages = captured["payload"]["messages"]
    context_messages = [
        item["content"]
        for item in messages
        if item["role"] == "system"
    ]
    assert any(
        '"current_transits"' in content
        and '"Venus"' in content
        and '"Libra"' in content
        for content in context_messages
    )


def _groq_test_adapter(fake):
    import json
    from types import SimpleNamespace
    def invoke(messages, max_tokens):
        request = SimpleNamespace(data=json.dumps({"messages": messages}).encode("utf-8"))
        return json.loads(fake(request).read().decode("utf-8"))["message"]["content"]
    return invoke
