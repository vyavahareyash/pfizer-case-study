"""The claim endpoint runs every check in code; the model only explains. Fakes keep it free."""

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import agent.graph as g
from app import app

# F-039: CLM-2605-04488 repeats CLM-2603-01616 (STK0025, batch F2440122, 272 packs).
REPEAT = {
    "claim_no": "CLM-2605-04488",
    "claim_date": "2026-05-12",
    "stockist_code": "STK0025",
    "batch_no": "F2440122",
    "qty": 272,
    "claim_type": "Near expiry",
    "invoice_ref": "",
    "expiry_claimed": "2026-05-31",
}


class FakeLLM:
    def __init__(self, text):
        self.text = text

    def invoke(self, messages):
        return AIMessage(content=self.text)


def _post(monkeypatch, llm, claim=REPEAT):
    def get_llm():
        if llm is None:
            raise ValueError("OPENROUTER_API_KEY is not set.")
        return llm

    monkeypatch.setattr(g, "get_llm", get_llm)
    r = TestClient(app).post("/api/claim", json=claim)
    assert r.status_code == 200
    return r.json()


def test_repeat_claim_is_rejected_and_model_text_kept_when_grounded(monkeypatch):
    body = _post(
        monkeypatch, FakeLLM("Reject: it repeats CLM-2603-01616 for 272 packs.")
    )
    assert body["verdict"] == "REJECT"
    assert [c["check"] for c in body["checks"]] == [
        "stockist",
        "batch",
        "window",
        "quantity",
        "earlier_claims",
        "invoice",
    ]
    assert body["explained_by"] == "model"
    assert body["model_calls"] == 1


def test_invented_number_falls_back_to_template(monkeypatch):
    body = _post(monkeypatch, FakeLLM("Reject: it repeats a claim for 500 packs."))
    assert body["explained_by"] == "template"
    assert "CLM-2603-01616" in body["explanation"]


def test_no_model_key_still_checks_the_claim(monkeypatch):
    body = _post(monkeypatch, None)
    assert body["verdict"] == "REJECT"
    assert body["explained_by"] == "template"
    assert body["model_calls"] == 0


def test_bad_input_is_refused_before_the_graph():
    r = TestClient(app).post("/api/claim", json={**REPEAT, "qty": 0})
    assert r.status_code == 422


def test_health():
    assert TestClient(app).get("/api/health").json()["ok"] is True
