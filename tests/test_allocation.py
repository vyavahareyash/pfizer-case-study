"""Part B: one test per allocation rule, the Fact Book numbers the review must reproduce, and the API."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

import agent.allocation as A
from agent import rules as R
from agent import tools as T
from app import app

SEP = date(2026, 9, 30)


def test_cover_is_undefined_without_outward_and_short_below_half_a_month():
    assert R.months_of_cover(30, 0) is None
    assert R.months_of_cover(49, 100) == 0.49
    assert R.is_short(0.49) and not R.is_short(0.5) and not R.is_short(None)


def test_norm_gap_and_shipment_cap():
    assert R.surplus_above_norm(250, 100) == 50  # 2-month top-up norm
    assert R.surplus_above_norm(30, 0) == 30  # no outward: all stock is surplus
    assert R.gap_to_norm(20, 100) == 180
    assert R.shipment_cap(100) == 120  # 1.2 months per shipment


def test_batch_must_arrive_outside_the_60_day_block():
    # Block starts 60 days before expiry; the return takes up to 14 days.
    assert R.arrives_pickable(date(2026, 12, 13), SEP)  # block 14 Oct = 30 Sep + 14
    assert not R.arrives_pickable(date(2026, 12, 12), SEP)


def test_stranded_needs_the_same_nonzero_qty_three_times():
    assert R.is_stranded([40, 40, 40])
    assert not R.is_stranded([40, 40, 39])
    assert not R.is_stranded([40, 40, None])
    assert not R.is_stranded([40, 40])


def _batch(cnf, no, expiry, qty):
    return {"cnf_code": cnf, "batch_no": no, "expiry_date": expiry, "qty": qty}


def test_plan_moves_caps_the_shipment_and_skips_batches_near_the_block():
    pairs = [
        {
            "cnf_code": "N",
            "qty": 10,
            "outward": 100,
        },  # 0.1 months: short; gap 190, cap 120
        {"cnf_code": "E", "qty": 500, "outward": 100},  # 300 above the norm
    ]
    batches = [
        _batch(
            "E", "OLD", date(2026, 11, 1), 200
        ),  # enters block before arrival: excluded
        _batch("E", "NEW", date(2027, 6, 30), 300),
    ]
    [m] = R.plan_moves("SKU", pairs, batches, SEP)
    assert (m["kind"], m["from_cnf"], m["to_cnf"], m["packs"]) == (
        R.MOVE,
        "E",
        "N",
        120,
    )
    assert m["batches"] == [
        {"batch_no": "NEW", "expiry_date": date(2027, 6, 30), "packs": 120}
    ]
    assert m["sender"]["excluded_packs"] == 200


def test_plan_moves_serves_the_shortest_first_then_reports_no_source():
    pairs = [
        {"cnf_code": "A", "qty": 40, "outward": 100},  # 0.4
        {"cnf_code": "B", "qty": 0, "outward": 100},  # 0.0: served first
        {"cnf_code": "E", "qty": 300, "outward": 100},  # 100 above the norm
    ]
    out = R.plan_moves("SKU", pairs, [_batch("E", "X", date(2027, 6, 30), 300)], SEP)
    assert [(o["kind"], o["to_cnf"]) for o in out] == [
        (R.MOVE, "B"),
        (R.NO_SOURCE, "A"),
    ]
    assert out[0]["packs"] == 100 and out[1]["surplus_used_up"] is True
    assert R.move_checks(out[1])[-1]["result"] == R.DOUBT


# --- Fact Book: the review must reproduce what the EDA found at 30 Sep 2026 -----------------------------


@pytest.fixture(scope="module")
def review():
    def no_key():
        raise ValueError("no key")

    real, A.get_llm = A.get_llm, no_key
    try:
        yield A.run_allocation(SEP)
    finally:
        A.get_llm = real


def test_f035_months_of_cover_by_cnf(review):
    cover = {c: v["cover"] for c, v in review["summary"]["cover_by_cnf"].items()}
    assert cover["CF-N02"] == 0.24 and cover["CF-E01"] == 3.8
    assert review["summary"]["national_cover"] == 1.9  # F-038


def test_f038_north_short_while_hooghly_long():
    pairs = T.cnf_stock(SEP)["pairs"]
    cover = {
        (p["cnf_code"], p["sku_code"]): R.months_of_cover(p["qty"], p["outward"])
        for p in pairs
    }
    skus = {p["sku_code"] for p in pairs}

    def short_north(s):  # is_short: no outward (cover None) is never short, as in nb07
        return any(R.is_short(cover.get((c, s))) for c in ("CF-N01", "CF-N02"))

    def long_hooghly(
        s,
    ):  # no outward with stock on hand is above any norm (nb07: qty / 0 = inf)
        c = cover.get(("CF-E01", s), 0)
        return c is None or c > 2

    north = [s for s in skus if short_north(s)]
    assert len(north) == 23
    assert sum(long_hooghly(s) for s in north) == 18


def test_f033_fourteen_stranded_batches_at_hooghly(review):
    st = [i for i in review["items"] if i["kind"] == R.STRANDED]
    assert len(st) == 14 and {i["cnf_code"] for i in st} == {"CF-E01"}
    assert round(review["summary"]["stranded_value_inr"] / 1e5, 2) == 22.56
    assert (st[0]["batch_no"], st[0]["block_date"]) == ("E2520531", date(2027, 3, 1))


def test_fefo_breaches_only_at_hooghly(review):
    pct = review["fefo"]["breach_pct"]
    assert 63 <= pct["CF-E01"] <= 81  # nb03 D-03 range
    assert all(v == 0 for c, v in pct.items() if c != "CF-E01")


def test_every_item_has_reasons_evidence_and_a_template_explanation(review):
    for i in review["items"]:
        assert i["checks"] and i["evidence"] and i["explained_by"] == "template"
    nodes = {t["node"] for t in review["trace"]}
    assert {"load_stock", "plan_moves", "decide", "explain", "guard"} <= nodes


def test_allocation_api(monkeypatch):
    def no_key():
        raise ValueError("no key")

    monkeypatch.setattr(A, "get_llm", no_key)
    c = TestClient(app)
    assert "2026-09-30" in c.get("/api/allocation/dates").json()
    body = c.post("/api/allocation", json={"as_of": "2026-04-30"}).json()
    assert body["stranded_note"].startswith("Needs 3 monthly snapshots")
    assert body["model_calls"] == 0 and body["items"]
    missing = c.post("/api/allocation", json={"as_of": "2026-09-29"}).json()
    assert missing["problems"] == ["No stock snapshot on 2026-09-29"]
