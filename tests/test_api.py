"""The claim endpoint runs every check in code; the model only explains. Fakes keep it free."""

from datetime import date

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import agent.graph as g
from agent.extract import EmailRead, LineRead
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


# --- /api/email: the fake model returns a fixed reading; everything after it is real code and data.
class FakeReader(FakeLLM):
    def __init__(self, read, text="Explained."):
        super().__init__(text)
        self.read = read

    def with_structured_output(self, schema):
        reader = self

        class _R:
            def invoke(self, messages):
                return reader.read

        return _R()


def _email(monkeypatch, llm, **email):
    monkeypatch.setattr(g, "get_llm", lambda: llm)
    r = TestClient(app).post("/api/email", json=email)
    assert r.status_code == 200
    return r.json()


EML_013 = (
    "1. Cetirizine syp, batch L2430266, exp Oct-26, 61 strips, inv INV/S02/2504/036190\n"
    * 2
)


def test_same_line_twice_in_one_email_rejects_the_second(monkeypatch):
    line = LineRead(
        batch_as_written="L2430266",
        qty_as_written="61 strips",
        expiry_as_written="Oct-26",
        invoice_as_written="INV/S02/2504/036190",
    )
    body = _email(
        monkeypatch,
        FakeReader(EmailRead(kind="claim", lines=[line, line])),
        received_date="2026-10-08",
        stockist_code="STK0146",
        body=EML_013,
    )
    assert body["outcome"] == "CLAIM LINES"
    assert [ln["verdict"] for ln in body["lines"]] == ["ELIGIBLE", "REJECT"]
    assert "line 1 of this email" in body["lines"][1]["checks"][4]["reason"]
    assert body["model_calls"] == 3  # one reading + one explanation per line


def test_status_query_for_unknown_claim_says_not_found(monkeypatch):
    read = EmailRead(kind="status_query", claim_numbers_as_written=["CLM-2609-99999"])
    body = _email(
        monkeypatch,
        FakeReader(read),
        received_date="2026-10-10",
        stockist_code="STK0099",
        body="Status of claim CLM-2609-99999 please.",
    )
    assert body["outcome"] == "STATUS"
    assert body["status"] == [{"found": False, "claim_no": "CLM-2609-99999"}]


def test_email_without_model_key_goes_to_a_person(monkeypatch):
    def no_key():
        raise ValueError("OPENROUTER_API_KEY is not set.")

    monkeypatch.setattr(g, "get_llm", no_key)
    r = TestClient(app).post(
        "/api/email", json={"received_date": "2026-10-10", "body": "batch K2300101"}
    )
    assert r.json()["outcome"] == "NEEDS A PERSON"
    assert r.json()["model_calls"] == 0


def test_claim_result_carries_evidence_rows_and_a_trace(monkeypatch):
    body = _post(monkeypatch, None)
    earlier = next(c for c in body["checks"] if c["check"] == "earlier_claims")
    assert {"source": "expiry_claims.csv", "id": "CLM-2603-01616"}.items() <= earlier[
        "evidence"
    ][0].items()
    nodes = [t["node"] for t in body["trace"]]
    assert set(nodes[:6]) == {f.__name__ for f in g.CHECKS}  # the six ran first
    assert nodes[6:] == ["decide", "explain", "guard_explanation"]
    assert {t["kind"] for t in body["trace"]} == {"code", "model"}


def test_inbox_lists_the_30_emails_newest_first():
    inbox = TestClient(app).get("/api/emails").json()
    assert len(inbox) == 30
    assert inbox[0]["received_date"] >= inbox[-1]["received_date"]


def test_number_guard_reads_thousands_separators_but_stays_strict():
    facts = '{"packs": 18002, "date": "2027-03-01"}'
    assert g.numbers_grounded("Move 18,002 packs by 2027-03-01.", facts)
    assert g.numbers_grounded("Hold ₹2,32,198.", '{"held": 232198}')  # Indian grouping
    assert not g.numbers_grounded("Move 18,003 packs.", facts)
    assert not g.numbers_grounded(
        "Blocked from 1 March 2027.", facts
    )  # "1" is not in the facts


def test_sender_without_stockist_code_is_checked_not_crashed(monkeypatch):
    """EML-011: personal email, no mailbox stockist code. Every check runs; the stockist has no evidence."""
    monkeypatch.setattr(
        g, "get_llm", lambda: (_ for _ in ()).throw(ValueError("no key"))
    )
    out = g.run_claim(
        {
            "claim_no": "",
            "claim_date": date(2026, 10, 12),
            "stockist_code": "",
            "batch_no": "L2360245",
            "qty": 119,
            "claim_type": "Near expiry",
            "invoice_ref": "INV/N01/2406/005417",
            "expiry_claimed": date(2026, 10, 31),
        }
    )
    assert out["verdict"] == "NEEDS A PERSON"
    stockist = next(c for c in out["checks"] if c["check"] == "stockist")
    assert stockist["result"] == "DOUBT" and stockist["evidence"] == []


def test_guard_sees_policy_clauses_and_rupees_as_written():
    """json.dumps would escape § as \\u00a7 (hiding the 5 in §5.4 and adding a fake 00); facts must keep it."""
    state = {
        "claim": {"batch_no": "X"},
        "verdict": "NEEDS A PERSON",
        "checks": [
            {"check": "invoice", "result": "DOUBT", "reason": "needs approval (§5.4)"}
        ],
    }
    facts = g._facts(state)
    assert "§5.4" in facts
    assert g.numbers_grounded("Needs Area Manager approval under §5.4.", facts)
    assert not g.numbers_grounded(
        "Rule 00 applies.", facts
    )  # no fake digits from escapes


def test_prompts_and_system_overview():
    c = TestClient(app)
    p = c.get("/api/prompts").json()
    assert {
        "extract_claim",
        "explain_claim",
        "explain_allocation",
        "explain_scheme",
    } <= set(p)
    assert all(len(v["version"]) == 12 and v["text"] for v in p.values())
    s = c.get("/api/system").json()
    kinds = {n["id"]: n["kind"] for g in s["graphs"] for n in g["nodes"]}
    assert (
        kinds["extract_claim"] == "model"
        and kinds["explain"] == "model"
        and kinds["decide"] == "code"
    )
    assert {g["image"] for g in s["graphs"]} == {
        "/graphs/email_graph.png",
        "/graphs/claims_graph.png",
        "/graphs/allocation_graph.png",
        "/graphs/scheme_graph.png",
    }


def test_every_screen_is_served():
    c = TestClient(app)
    for page in [
        "/",
        "/claims.html",
        "/allocation.html",
        "/schemes.html",
        "/lab.html",
        "/ui.js",
        "/graphs/email_graph.png",
    ]:
        assert c.get(page).status_code == 200, page
