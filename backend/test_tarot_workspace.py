"""Offline regression tests for Tarot workspace (never use Groq)."""
import json
import sys
import types
import unittest
from unittest.mock import Mock, patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.tarot_workspace import router, DECK

class FakeGroqError(RuntimeError):
    def __init__(self, code, detail):
        self.status_code = code
        self.detail = detail

class TarotWorkspaceTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)
        self.url = "/api/readings/tarot/workspace"
        self.cards = [{"card":"The Fool","orientation":"Upright"},
                      {"card":"Ace of Cups","orientation":"Reversed"}]
        self.engine = types.ModuleType("app.ollama_client")
        self.engine.GroqGenerationError = FakeGroqError
        self.engine.scope_result = Mock(return_value=None)
        self.engine._request_groq = Mock(return_value=json.dumps({
            "interpretations":[{"index":1,"reflection":"Explore possibilities deliberately."},
                               {"index":2,"reflection":"Reflect on emotions before deciding."}],
            "summary":"Consider the themes as reflection, not prediction.",
        }))
    def post_reading(self, **overrides):
        data={"question":"Meri career journey ke liye tarot guidance", "cards":self.cards,"spread":"custom"}
        data.update(overrides)
        with patch.dict(sys.modules, {"app.ollama_client":self.engine}):
            return self.client.post(self.url+"/interpret",json=data)
    def test_deck_has_78_unique_cards(self):
        data=self.client.get(self.url+"/deck").json()
        assert len(DECK)==78==len(set(data["cards"]))
    def test_draw_excludes_previous_and_uses_upright_if_requested(self):
        result=self.client.post(self.url+"/draw",json={"count":3,"exclude":["The Fool","Ace of Cups"],"allow_reversed":False})
        assert result.status_code==200,result.text
        cards=result.json()["cards"]
        assert len({c["card"] for c in cards})==3
        assert not {"The Fool","Ace of Cups"} & {c["card"] for c in cards}
        assert all(c["orientation"]=="Upright" for c in cards)
    def test_invalid_cards_and_counts(self):
        assert self.client.post(self.url+"/draw",json={"count":11}).status_code==422
        assert self.client.post(self.url+"/draw",json={"count":1,"exclude":["Not a card"]}).status_code==422
        assert self.post_reading(cards=[self.cards[0],self.cards[0]]).status_code==422
        assert self.post_reading(spread="three").status_code==422
        assert self.post_reading(question="   ").status_code==422
        self.engine._request_groq.assert_not_called()
    def test_interpret_uses_exact_cards_without_redraw(self):
        result=self.post_reading()
        assert result.status_code==200,result.text
        returned=result.json()
        sent=json.loads(self.engine._request_groq.call_args.args[0][-1]["content"].split("(data): ",1)[1])
        assert sent["question"].startswith("Meri career")
        assert [{k:c[k] for k in ("card","orientation")} for c in sent["cards"]]==self.cards
        assert sent["cards"]==returned["cards"]
        assert [r["index"] for r in returned["interpretations"]]==[1,2]
        self.engine._request_groq.assert_called_once()
    def test_rate_limit_does_not_retry(self):
        self.engine._request_groq.side_effect=FakeGroqError(429,"Quota reached")
        result=self.post_reading()
        assert result.status_code==429
        self.engine._request_groq.assert_called_once()
    def test_invalid_response_does_not_return_partial_or_retry(self):
        self.engine._request_groq.return_value=json.dumps({"interpretations":[{"index":2,"reflection":"Wrong index"}],"summary":"Wrong"})
        result=self.post_reading()
        assert result.status_code==502
        self.engine._request_groq.assert_called_once()
    def test_scope_blocked(self):
        self.engine.scope_result.return_value={"status":"out_of_scope","answer":"Astrology and Tarot only."}
        result=self.post_reading(question="Write Python code")
        assert result.status_code==422
        self.engine._request_groq.assert_not_called()

if __name__ == "__main__":
    unittest.main()
