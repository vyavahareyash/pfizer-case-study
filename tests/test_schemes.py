"""Part C: one test per scheme rule, the Fact Book numbers the review must reproduce, and the API."""

import statistics

import pytest
from fastapi.testclient import TestClient

import agent.schemes as C
from agent import rules as R
from agent import tools as T
from app import app


def _months(*qty):
    return [{"month": f"2026-0{i + 6}", "invoiced": q} for i, q in enumerate(qty)]


def test_minimum_order_is_one_and_a_half_times_the_3_month_average():
    prev = _months(100, 100, 100)
    assert R.check_min_order(150, prev)["result"] == R.PASS
    assert R.check_min_order(149, prev)["result"] == R.FAIL
    assert (
        R.check_min_order(10, _months(0, 0, 0))["result"] == R.DOUBT
    )  # no history: a person


def test_free_goods_follow_the_tier():
    assert R.free_if_filled(100, "QS-FY27Q2-A", 10) == pytest.approx(200)  # 10+2
    assert R.free_if_filled(100, "QS-FY27Q2-B", 10) == pytest.approx(100)  # 10+1


def test_cap_needs_cfo_approval_only_above_three_percent():
    assert R.check_cap(300, 10_000)["result"] == R.PASS  # exactly 3%
    over = R.check_cap(301, 10_000)
    assert over["result"] == R.DOUBT and "CFO" in over["reason"]


def test_line_verdict_order():
    p, f, d = R.PASS, R.FAIL, R.DOUBT
    line = lambda mo, cap: [
        {"check": "min_order", "result": mo},
        {"check": "cap", "result": cap},
    ]
    assert R.decide_scheme_line(line(f, d)) == R.HOLD_TERMS
    assert R.decide_scheme_line(line(d, p)) == R.NEEDS_PERSON
    assert R.decide_scheme_line(line(p, d)) == R.CFO_APPROVAL
    assert R.decide_scheme_line(line(p, p)) == R.APPROVE_TERMS
    assert R.check_stock_norm()["result"] == R.INFO


# --- Fact Book ---------------------------------------------------------------------------------------------


def test_f030_minimum_order_met_by_47_percent_of_11320_lines():
    """nb02 S-06 counts lines with no history (average 0) as meeting the minimum; the product sends them to
    a person instead, so the reproduction uses nb02's convention."""
    multiples = []
    for q in T.scheme_quarters():
        for o in T.scheme_orders(q):
            avg = sum(m["invoiced"] for m in o["prev_months"]) / 3
            multiples.append(o["ordered_qty"] / avg if avg else float("inf"))
    assert len(multiples) == 11320
    assert round(sum(m >= 1.5 for m in multiples) / len(multiples) * 100, 1) == 47.0
    assert round(statistics.median(multiples), 2) == 1.45


@pytest.fixture(scope="module")
def fy27q2():
    def no_key():
        raise ValueError("no key")

    real, C.get_llm = C.get_llm, no_key
    try:
        yield C.run_schemes("FY27Q2")
    finally:
        C.get_llm = real


def test_f027_fy27q2_free_goods_would_be_7_08_percent_if_filled(fy27q2):
    s = fy27q2["summary"]
    assert s["free_if_all_filled_pct"] == 7.08
    assert s["free_with_holds_pct"] < s["free_if_all_filled_pct"]
    assert s["order_lines"] == 1319 and s["stockists"] == 156


def test_f031_stk0007_montelukast_order_is_held(fy27q2):
    st = next(i for i in fy27q2["items"] if i["stockist_code"] == "STK0007")
    line = next(ln for ln in st["lines"] if ln["sku_code"] == "PFL1301")
    assert line["verdict"] == R.HOLD_TERMS and "1.37x" in line["checks"][0]["reason"]


def test_every_stockist_has_checks_evidence_and_ranked_verdicts(fy27q2):
    items = fy27q2["items"]
    ranks = [R.SCHEME_SEVERITY.index(i["verdict"]) for i in items]
    assert ranks == sorted(ranks)
    assert all(
        i["checks"] and i["evidence"] and i["explained_by"] == "template" for i in items
    )


def test_schemes_api(monkeypatch):
    monkeypatch.setattr(
        C, "get_llm", lambda: (_ for _ in ()).throw(ValueError("no key"))
    )
    c = TestClient(app)
    assert c.get("/api/schemes/quarters").json()[-1] == "FY27Q2"
    assert c.post("/api/schemes", json={"quarter": "FY25Q1"}).json()[
        "problems"
    ]  # no history before it
    assert c.post("/api/schemes", json={"quarter": "Q2"}).status_code == 422
