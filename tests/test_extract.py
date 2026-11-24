"""Reading claim emails: code converts and verifies what the model copied. No model needed."""

from datetime import date

from agent.extract import (
    EmailRead,
    LineRead,
    fix_batch,
    parse_expiry,
    parse_invoice,
    parse_qty,
    verify,
)


def test_conversions_are_done_in_code():
    assert fix_batch("K23O0830") == "K2300830"  # nb06 E-01 typo
    assert parse_qty("43 boxes (10 strips each)") == 430
    assert parse_qty("147 strip") == 147
    assert parse_qty("2 x 10") is None  # ambiguous: a person decides
    assert parse_invoice("INV-S02-2510-053444") == "INV/S02/2510/053444"


def test_expiry_formats_from_the_inbox():
    oct26 = date(2026, 10, 31)
    for raw in ["Oct-26", "Oct 2026", "10/2026", "31-10-2026"]:
        assert parse_expiry(raw) == oct26, raw
    assert parse_expiry("Sep 2026") == date(2026, 9, 30)
    assert parse_expiry("soon") is None


BODY = "Albendazole batch K23O0830 exp Sep-26 qty 149, inv INV-S02-2510-053444."


def _line(**kw):
    base = {
        "batch_as_written": "K23O0830",
        "qty_as_written": "qty 149",
        "expiry_as_written": "Sep-26",
        "invoice_as_written": "INV-S02-2510-053444",
    }
    return LineRead(**{**base, **kw})


def test_verified_line_is_converted_and_noted():
    v = verify(EmailRead(kind="claim", lines=[_line()]), BODY)
    assert v["problems"] == []
    ln = v["lines"][0]
    assert (ln["batch_no"], ln["qty"], ln["invoice_ref"]) == (
        "K2300830",
        149,
        "INV/S02/2510/053444",
    )
    assert ln["expiry_claimed"] == date(2026, 9, 30)
    assert "read as K2300830" in ln["notes"][0]


def test_invented_field_goes_to_a_person():
    v = verify(EmailRead(kind="claim", lines=[_line(qty_as_written="qty 194")]), BODY)
    assert v["lines"] == [] and "not in the email" in v["problems"][0]


def test_model_and_patterns_must_agree_on_batches():
    two = BODY + " Also batch L2400579, 38 strips."
    v = verify(EmailRead(kind="claim", lines=[_line()]), two)  # model missed a line
    assert any("patterns read" in p for p in v["problems"])


def test_claim_without_batch_and_status_query():
    v = verify(EmailRead(kind="claim", lines=[]), "Amlo 5 near expiry, 168 strips")
    assert "no batch number" in v["problems"][0]
    q = verify(
        EmailRead(kind="status_query", claim_numbers_as_written=["CLM 260702627"]),
        "status of CLM 260702627?",
    )
    assert q == {"lines": [], "claim_numbers": ["CLM-2607-02627"], "problems": []}
