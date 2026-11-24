"""One test per claim rule (CO-POL-014 §5), plus one real claim from the register."""

from datetime import date

from agent import rules as R
from agent import tools as T

D = date(2026, 5, 12)


def test_stockist_unknown_needs_a_person():
    assert (
        R.check_stockist({"found": False, "stockist_code": "STK9999"})["result"]
        == R.DOUBT
    )
    assert (
        R.check_stockist(
            {"found": True, "stockist_code": "STK0025", "stockist_name": "X"}
        )["result"]
        == R.PASS
    )


def test_batch_missing_or_expiry_mismatch_needs_a_person():
    b = {
        "found": True,
        "batch_no": "B1",
        "sku_code": "S",
        "expiry_date": date(2026, 5, 31),
    }
    assert R.check_batch(b, date(2026, 5, 31))["result"] == R.PASS
    assert R.check_batch(b, date(2026, 6, 30))["result"] == R.DOUBT
    assert R.check_batch({"found": False, "batch_no": "B1"}, None)["result"] == R.DOUBT


def test_window_hard_cutoff_90_days_after_expiry():
    exp = date(2026, 1, 1)
    assert (
        R.check_window("Expired", date(2026, 4, 1), exp, None)["result"] == R.PASS
    )  # day 90
    assert (
        R.check_window("Expired", date(2026, 4, 2), exp, None)["result"] == R.FAIL
    )  # day 91
    assert (
        R.check_window("Short supply", date(2026, 4, 2), exp, date(2026, 4, 1))[
            "result"
        ]
        == R.FAIL
    )  # any type


def test_window_near_expiry_opens_90_days_before():
    exp = date(2026, 5, 31)
    assert (
        R.check_window("Near expiry", date(2026, 3, 2), exp, None)["result"] == R.PASS
    )  # 90 days before
    assert (
        R.check_window("Near expiry", date(2026, 3, 1), exp, None)["result"] == R.FAIL
    )  # 91 days before
    assert (
        R.check_window("Near expiry", date(2026, 6, 5), exp, None)["result"] == R.DOUBT
    )  # after expiry
    assert (
        R.check_window("Expired", date(2026, 5, 1), exp, None)["result"] == R.DOUBT
    )  # not yet expired


def test_window_transit_claims_within_7_days_of_invoice():
    exp = date(2027, 1, 1)
    assert (
        R.check_window("Breakage in transit", date(2026, 5, 8), exp, date(2026, 5, 1))[
            "result"
        ]
        == R.PASS
    )
    assert (
        R.check_window("Breakage in transit", date(2026, 5, 9), exp, date(2026, 5, 1))[
            "result"
        ]
        == R.FAIL
    )
    assert R.check_window("Short supply", D, exp, None)["result"] == R.DOUBT


def test_quantity_counts_free_packs_and_earlier_claims():
    supplied = {"supplied": 100}
    earlier = [
        {"qty_claimed": 60, "status": "Credited"},
        {"qty_claimed": 50, "status": "Rejected"},
    ]
    assert (
        R.check_quantity(40, supplied, earlier)["result"] == R.PASS
    )  # 60 + 40 = 100; rejected one ignored
    assert R.check_quantity(41, supplied, earlier)["result"] == R.FAIL
    assert R.check_quantity(1, {"supplied": 0}, [])["result"] == R.DOUBT


def test_earlier_claims_same_qty_is_a_repeat():
    first = {"claim_no": "C1", "qty_claimed": 272, "status": "Credited"}
    assert R.check_earlier_claims(272, [first])["result"] == R.FAIL
    assert R.check_earlier_claims(100, [first])["result"] == R.DOUBT
    assert (
        R.check_earlier_claims(272, [{**first, "status": "Rejected"}])["result"]
        == R.PASS
    )
    assert R.check_earlier_claims(272, [])["result"] == R.PASS
    # Stockist says "resend" but the register has nothing: a person checks the inbox (EML-022).
    assert R.check_earlier_claims(272, [], said_resend=True)["result"] == R.DOUBT


def test_invoice_must_match_stockist_and_batch():
    inv = {"found": True, "stockist_code": "STK1", "batches": ["B1"], "invoice_date": D}
    assert (
        R.check_invoice("", None, "STK1", "B1")["result"] == R.DOUBT
    )  # §5.4 needs AM approval
    assert R.check_invoice("INV/1", {"found": False}, "STK1", "B1")["result"] == R.DOUBT
    assert R.check_invoice("INV/1", inv, "STK2", "B1")["result"] == R.FAIL
    # Sender with no stockist code (EML-011): cannot say the invoice is someone else's.
    assert R.check_invoice("INV/1", inv, "", "B1")["result"] == R.DOUBT
    assert R.check_invoice("INV/1", inv, "STK1", "B2")["result"] == R.FAIL
    assert R.check_invoice("INV/1", inv, "STK1", "B1")["result"] == R.PASS


def test_decide_fail_beats_doubt_beats_pass():
    p, d, f = {"result": R.PASS}, {"result": R.DOUBT}, {"result": R.FAIL}
    assert R.decide([p, p]) == R.ELIGIBLE
    assert R.decide([p, d]) == R.NEEDS_PERSON
    assert R.decide([d, f]) == R.REJECT


def test_real_repeat_claim_from_the_register_is_rejected():
    """F-039: CLM-2605-04488 repeats CLM-2603-01616 (same stockist, batch, 272 packs); both were credited."""
    earlier = T.claim_history("STK0025", "F2440122", before=D, exclude="CLM-2605-04488")
    r = R.check_earlier_claims(272, earlier)
    assert r["result"] == R.FAIL and "CLM-2603-01616" in r["reason"]


def test_lookups_return_found_false_instead_of_guessing():
    assert T.batch_record("NOPE")["found"] is False
    assert T.stockist_record("NOPE")["found"] is False
    assert T.invoice_record("NOPE")["found"] is False
    assert T.claim_status("NOPE")["found"] is False
    assert T.batch_record(" k2300101 ")["expiry_date"] == date(2025, 9, 30)
