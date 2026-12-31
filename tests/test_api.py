import httpx
import openai
from fastapi.testclient import TestClient

from regrag import api
from regrag.generation.schema import Answer, Citation

client = TestClient(api.app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_blank_question_is_rejected():
    assert client.post("/query", json={"question": "   "}).status_code == 422


def test_query_returns_the_checked_answer(monkeypatch):
    fake = Answer(status="answered", answer="30 per cent.", citations=[
        Citation(document_id="irac", title="IRAC Directions", page=12, quote="One to three years | 30")])
    monkeypatch.setattr(api, "answer_question", lambda conn, question: fake)
    body = client.post("/query", json={"question": "Doubtful for two years?"}).json()
    assert body["status"] == "answered"
    assert body["citations"][0]["page"] == 12


def test_model_outage_gives_503(monkeypatch):
    def broken(conn, question):
        raise openai.APIConnectionError(request=httpx.Request("POST", "http://model"))
    monkeypatch.setattr(api, "answer_question", broken)
    assert client.post("/query", json={"question": "Any question?"}).status_code == 503


def test_unknown_document_gives_404():
    assert client.get("/pdf/no-such-document").status_code == 404