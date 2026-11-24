"""Claim checks from CO-POL-014 §5 (Doc 02 p.3-4). Plain functions, no data access, no model.

Each check returns {"check", "result", "reason"} with result PASS, FAIL (rule broken) or DOUBT (the data
pack cannot settle it, a person must look). decide() turns the six results into one verdict.
"""

from datetime import date

import config

PASS, FAIL, DOUBT = "PASS", "FAIL", "DOUBT"
ELIGIBLE, NEEDS_PERSON, REJECT = "ELIGIBLE", "NEEDS A PERSON", "REJECT"


def _r(check: str, result: str, reason: str) -> dict:
    return {"check": check, "result": result, "reason": reason}


def check_stockist(stockist: dict) -> dict:
    if not stockist["found"]:
        return _r(
            "stockist",
            DOUBT,
            f"Stockist {stockist['stockist_code']} not in the stockist master",
        )
    return _r(
        "stockist", PASS, f"{stockist['stockist_code']} is {stockist['stockist_name']}"
    )


def check_batch(batch: dict, claimed_expiry: date | None) -> dict:
    if not batch["found"]:
        # Q-005: batches made before Oct 2023 are not in the data pack.
        return _r(
            "batch",
            DOUBT,
            f"Batch {batch['batch_no']} not in the batch master; cannot be verified from the data pack",
        )
    if claimed_expiry and claimed_expiry != batch["expiry_date"]:
        return _r(
            "batch",
            DOUBT,
            f"Claimed expiry {claimed_expiry} differs from batch master expiry {batch['expiry_date']}",
        )
    return _r(
        "batch",
        PASS,
        f"Batch {batch['batch_no']} of {batch['sku_code']}, expiry {batch['expiry_date']}",
    )


def check_window(
    claim_type: str, claim_date: date, expiry: date | None, invoice_date: date | None
) -> dict:
    """§5.2 windows. Any claim more than 90 days after expiry is a hard reject."""
    if expiry is not None:
        days_to_expiry = (expiry - claim_date).days  # negative = after expiry
        if days_to_expiry < -config.EXPIRED_DAYS_AFTER:
            return _r(
                "window",
                FAIL,
                f"Claimed {-days_to_expiry} days after expiry; the cut-off is {config.EXPIRED_DAYS_AFTER} days (§5.2)",
            )
    if claim_type in config.TRANSIT_TYPES:
        if invoice_date is None:
            return _r(
                "window",
                DOUBT,
                "Invoice date unknown, so the 7-day window cannot be checked",
            )
        days = (claim_date - invoice_date).days
        if days > config.TRANSIT_CLAIM_DAYS:
            return _r(
                "window",
                FAIL,
                f"Raised {days} days after the invoice; the limit is {config.TRANSIT_CLAIM_DAYS} days (§5.2)",
            )
        return _r("window", PASS, f"Raised {days} days after the invoice")
    if claim_type not in (config.NEAR_EXPIRY, config.EXPIRED):
        return _r("window", DOUBT, f"Unknown claim type '{claim_type}'")
    if expiry is None:
        return _r(
            "window", DOUBT, "Expiry date unknown, so the window cannot be checked"
        )
    if claim_type == config.NEAR_EXPIRY:
        if days_to_expiry > config.NEAR_EXPIRY_DAYS_BEFORE:
            return _r(
                "window",
                FAIL,
                f"Raised {days_to_expiry} days before expiry; near-expiry claims open {config.NEAR_EXPIRY_DAYS_BEFORE} days before (§5.2)",
            )
        if days_to_expiry < 0:
            return _r(
                "window",
                DOUBT,
                f"Filed as near expiry but raised {-days_to_expiry} days after expiry; should be an expired claim",
            )
        return _r("window", PASS, f"Raised {days_to_expiry} days before expiry")
    if days_to_expiry > 0:
        return _r(
            "window",
            DOUBT,
            f"Filed as expired but the batch expires in {days_to_expiry} days",
        )
    return _r("window", PASS, f"Raised {-days_to_expiry} days after expiry")


def check_quantity(qty: int, supplied: dict, earlier: list[dict]) -> dict:
    """§5.5: packs claimed on a batch, this claim plus earlier non-rejected ones, must not exceed packs
    invoiced to the stockist including free packs."""
    if supplied["supplied"] == 0:
        return _r(
            "quantity",
            DOUBT,
            "No supply of this batch to this stockist found in the sales data (from Apr 2024)",
        )
    before = sum(c["qty_claimed"] for c in earlier if c["status"] != "Rejected")
    total = before + qty
    if total > supplied["supplied"]:
        return _r(
            "quantity",
            FAIL,
            f"{total} packs claimed ({qty} now + {before} before) against {supplied['supplied']} supplied (§5.5)",
        )
    return _r(
        "quantity",
        PASS,
        f"{total} packs claimed against {supplied['supplied']} supplied",
    )


def check_earlier_claims(
    qty: int, earlier: list[dict], said_resend: bool = False
) -> dict:
    """§5.6: look for an earlier claim on the same stockist and batch. Same quantity, not rejected = a repeat.
    `earlier` may include earlier lines of the same email; `said_resend` is the stockist saying it is a resend."""
    live = [c for c in earlier if c["status"] != "Rejected"]
    same = [c for c in live if c["qty_claimed"] == qty]
    if same:
        return _r(
            "earlier_claims",
            FAIL,
            f"Repeats {same[0]['claim_no']} ({same[0]['status']}) for the same {qty} packs (§5.6)",
        )
    if live:
        return _r(
            "earlier_claims",
            DOUBT,
            f"Earlier claim(s) on this batch: {', '.join(c['claim_no'] for c in live)}",
        )
    if said_resend:
        return _r(
            "earlier_claims",
            DOUBT,
            "Stockist says this is a resend, but no earlier claim is in the register; check the inbox before crediting",
        )
    return _r("earlier_claims", PASS, "No earlier claim on this stockist and batch")


def check_invoice(
    invoice_ref: str, invoice: dict | None, stockist_code: str, batch_no: str
) -> dict:
    if not invoice_ref:
        return _r(
            "invoice",
            DOUBT,
            "No invoice reference; needs Area Manager written approval to verify on the stockist ledger (§5.4)",
        )
    if not invoice["found"]:
        return _r(
            "invoice",
            DOUBT,
            f"Invoice {invoice_ref} not in the sales data (it may predate Apr 2024)",
        )
    if not stockist_code:
        return _r(
            "invoice",
            DOUBT,
            f"Invoice {invoice_ref} was billed to {invoice['stockist_code']}; the sender has no stockist code, so confirm it is them",
        )
    if invoice["stockist_code"] != stockist_code:
        return _r(
            "invoice",
            FAIL,
            f"Invoice {invoice_ref} was billed to {invoice['stockist_code']}, not {stockist_code}",
        )
    if batch_no not in invoice["batches"]:
        return _r("invoice", FAIL, f"Batch {batch_no} is not on invoice {invoice_ref}")
    return _r(
        "invoice",
        PASS,
        f"Invoice {invoice_ref} dated {invoice['invoice_date']} carries batch {batch_no}",
    )


def decide(results: list[dict]) -> str:
    """Any hard fail → REJECT; any doubt → NEEDS A PERSON; else ELIGIBLE."""
    outcomes = {r["result"] for r in results}
    if FAIL in outcomes:
        return REJECT
    if DOUBT in outcomes:
        return NEEDS_PERSON
    return ELIGIBLE
