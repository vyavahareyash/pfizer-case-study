"""Claim checks from CO-POL-014 §5 (Doc 02 p.3-4) and allocation rules from the C&F agreement (Doc 03).
Plain functions, no data access, no model.

Each check returns {"check", "result", "reason"} with result PASS, FAIL (rule broken) or DOUBT (the data
pack cannot settle it, a person must look). decide() turns the six results into one verdict.
"""

import math
from datetime import date, timedelta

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


# ---------------------------------------------------------------------------------------------------------
# Part B: allocation. Norms from the C&F agreement (Doc 03 p.3); values in config.py. Plain functions.

MOVE, NO_SOURCE, STRANDED = "PROPOSE MOVE", "NO SOURCE", "RAISE WITH C&F"


def months_of_cover(qty: float, outward: float) -> float | None:
    """Stock ÷ average monthly outward. None when the C&F has no outward for the SKU (cover undefined)."""
    return round(qty / outward, 2) if outward and outward > 0 else None


def is_short(cover: float | None) -> bool:
    return cover is not None and cover < config.SHORT_COVER_MONTHS


def surplus_above_norm(qty: float, outward: float) -> int:
    """Packs above the 2-month top-up norm; all stock when there is no outward."""
    return max(0, int(qty - config.TOPUP_MONTHS * (outward or 0)))


def gap_to_norm(qty: float, outward: float) -> int:
    return max(0, math.ceil(config.TOPUP_MONTHS * outward - qty))


def shipment_cap(outward: float) -> int:
    return int(config.SHIPMENT_CAP_MONTHS * outward)


def arrives_pickable(expiry: date, as_of: date) -> bool:
    """After a return through CDC (up to RETURN_LEAD_DAYS) the batch must still be outside the 60-day block."""
    block = expiry - timedelta(days=config.BLOCK_DAYS_BEFORE_EXPIRY)
    return block >= as_of + timedelta(days=config.RETURN_LEAD_DAYS)


def is_stranded(qtys: list) -> bool:
    """Same non-zero qty on every one of the last STRANDED_SNAPSHOTS snapshots (nb03 D-04)."""
    return (
        len(qtys) == config.STRANDED_SNAPSHOTS
        and None not in qtys
        and qtys[0] > 0
        and len(set(qtys)) == 1
    )


def plan_moves(
    sku_code: str, pairs: list[dict], batches: list[dict], as_of: date
) -> list[dict]:
    """Proposals for one SKU. pairs: per C&F {cnf_code, qty, outward}; batches: on hand {cnf_code, batch_no,
    expiry_date, qty}. Each short C&F (lowest cover first) is topped up from C&Fs above the norm (largest
    usable surplus first), oldest pickable batches first, at most 1.2 months per shipment. No direct C&F
    transfer exists (Doc 04 p.2), so every move is a return to CDC and a fresh allocation."""
    by_cnf = {p["cnf_code"]: p for p in pairs}
    usable = {}  # sender → [batch dicts it may still send], oldest first
    excluded = {}
    for cnf, p in by_cnf.items():
        if surplus_above_norm(p["qty"], p["outward"]) <= 0:
            continue
        mine = sorted(
            (b for b in batches if b["cnf_code"] == cnf),
            key=lambda b: (b["expiry_date"], b["batch_no"]),
        )
        usable[cnf] = [
            dict(b) for b in mine if arrives_pickable(b["expiry_date"], as_of)
        ]
        excluded[cnf] = sum(
            b["qty"] for b in mine if not arrives_pickable(b["expiry_date"], as_of)
        )
    left = {
        cnf: min(
            surplus_above_norm(by_cnf[cnf]["qty"], by_cnf[cnf]["outward"]),
            sum(b["qty"] for b in bs),
        )
        for cnf, bs in usable.items()
    }

    out = []
    receivers = sorted(
        (p for p in pairs if is_short(months_of_cover(p["qty"], p["outward"]))),
        key=lambda p: (months_of_cover(p["qty"], p["outward"]), p["cnf_code"]),
    )
    for r in receivers:
        need = min(gap_to_norm(r["qty"], r["outward"]), shipment_cap(r["outward"]))
        base = {
            "sku_code": sku_code,
            "to_cnf": r["cnf_code"],
            "receiver": {**r, "cover": months_of_cover(r["qty"], r["outward"])},
            "gap": gap_to_norm(r["qty"], r["outward"]),
            "cap": shipment_cap(r["outward"]),
        }
        sent_any = False
        for s in sorted(left, key=lambda c: (-left[c], c)):
            if need <= 0 or left[s] <= 0 or s == r["cnf_code"]:
                continue
            packs, picked = min(need, left[s]), []
            todo = packs
            for b in usable[s]:
                take = min(todo, b["qty"])
                if take > 0:
                    picked.append(
                        {
                            "batch_no": b["batch_no"],
                            "expiry_date": b["expiry_date"],
                            "packs": take,
                        }
                    )
                    b["qty"] -= take
                    todo -= take
            left[s] -= packs
            need -= packs
            sent_any = True
            sp = by_cnf[s]
            out.append(
                {
                    **base,
                    "kind": MOVE,
                    "from_cnf": s,
                    "packs": packs,
                    "batches": picked,
                    "sender": {
                        **sp,
                        "cover": months_of_cover(sp["qty"], sp["outward"]),
                        "surplus": surplus_above_norm(sp["qty"], sp["outward"]),
                        "excluded_packs": excluded[s],
                    },
                }
            )
        if not sent_any and need > 0:
            # Was there surplus elsewhere that a shorter C&F already took?
            used_up = any(c != r["cnf_code"] for c in usable)
            out.append({**base, "kind": NO_SOURCE, "surplus_used_up": used_up})
    return out


def move_checks(p: dict) -> list[dict]:
    """The reasons behind one proposal, in the order a planner would check them."""
    r = p["receiver"]
    checks = [
        _r(
            "receiver_short",
            PASS,
            f"{p['to_cnf']} holds {r['qty']} packs = {r['cover']} months of cover; short is under "
            f"{config.SHORT_COVER_MONTHS} months (pilot threshold)",
        )
    ]
    if p["kind"] == NO_SOURCE:
        why = (
            "the surplus above the norm is already proposed for C&Fs with less cover"
            if p.get("surplus_used_up")
            else f"no other C&F holds pickable stock above the {config.TOPUP_MONTHS:g}-month norm (Doc 03 p.3)"
        )
        checks.append(_r("source", DOUBT, f"No move: {why}; needs a supply plan"))
        return checks
    s = p["sender"]
    sender_cover = (
        "no outward" if s["cover"] is None else f"{s['cover']} months of cover"
    )
    checks += [
        _r(
            "sender_long",
            PASS,
            f"{p['from_cnf']} holds {s['qty']} packs = {sender_cover}; {s['surplus']} packs above the "
            f"{config.TOPUP_MONTHS:g}-month norm (Doc 03 p.3)",
        ),
        _r(
            "pickable_on_arrival",
            PASS,
            f"{s['excluded_packs']} packs left out: batches that enter the {config.BLOCK_DAYS_BEFORE_EXPIRY}-day "
            f"block within the {config.RETURN_LEAD_DAYS}-day return (Doc 03 p.3)",
        ),
        _r(
            "shipment_size",
            PASS,
            f"{p['packs']} packs = the smallest of the gap to {config.TOPUP_MONTHS:g} months ({p['gap']}), "
            f"the {config.SHIPMENT_CAP_MONTHS} month shipment cap ({p['cap']}) and the usable surplus (Doc 03 p.3)",
        ),
        _r(
            "route",
            PASS,
            "No direct C&F transfer (Doc 04 p.2): return to CDC, then allocate; 10 to 14 days, Head of Supply "
            "Chain approves (Doc 03 p.3)",
        ),
    ]
    return checks


# ---------------------------------------------------------------------------------------------------------
# Part C: quarter-end scheme orders. Trade terms policy Doc 02; values in config.py. Plain functions.

INFO = "INFO"  # shown for transparency, never changes a verdict
APPROVE_TERMS, HOLD_TERMS, CFO_APPROVAL = (
    "APPROVE TERMS",
    "HOLD SCHEME TERMS",
    "NEEDS CFO APPROVAL",
)


def free_if_filled(ordered: int, scheme_code: str, pts_inr: float) -> float:
    """Free goods at PTS the order earns if filled in full (tier from the code's last letter)."""
    return ordered * config.SCHEME_FREE_PER_PACK.get(scheme_code[-1:], 0) * pts_inr


def check_min_order(ordered: int, prev_months: list[dict]) -> dict:
    """Doc 02 p.5: at least 1.5x the stockist's average monthly purchase of the SKU over the previous 3 months."""
    months = ", ".join(f"{m['month']}: {m['invoiced']}" for m in prev_months)
    avg = sum(m["invoiced"] for m in prev_months) / len(prev_months)
    if avg == 0:
        return _r(
            "min_order",
            DOUBT,
            f"No purchases of this SKU in the previous {len(prev_months)} months ({months}); the minimum cannot "
            "be set, a person decides",
        )
    multiple = round(ordered / avg, 2)
    minimum = math.ceil(config.SCHEME_MIN_ORDER_MULTIPLE * avg)
    verdict = PASS if multiple >= config.SCHEME_MIN_ORDER_MULTIPLE else FAIL
    return _r(
        "min_order",
        verdict,
        f"Ordered {ordered} = {multiple}x the 3-month average of {round(avg, 1)} ({months}); minimum is "
        f"{config.SCHEME_MIN_ORDER_MULTIPLE}x = {minimum} packs (Doc 02 p.5)",
    )


def check_cap(committed_after: float, quarter_primary: float) -> dict:
    """Doc 02 p.2: free goods in the quarter at PTS within 3% of the quarter's primary; above it needs the CFO."""
    pct = round(committed_after / quarter_primary * 100, 2) if quarter_primary else None
    over = pct is not None and pct > config.SCHEME_CAP_PCT
    return _r(
        "cap",
        DOUBT if over else PASS,
        f"Free goods committed this quarter incl. this order: ₹{round(committed_after)} = {pct}% of the "
        f"quarter's primary ₹{round(quarter_primary)}; cap {config.SCHEME_CAP_PCT:g}%"
        + (
            "; above the cap needs CFO approval as well as the NSM (Doc 02 p.2)"
            if over
            else " (Doc 02 p.2)"
        ),
    )


def check_stock_norm() -> dict:
    return _r(
        "stockist_stock",
        INFO,
        "Cannot be checked: no scheme if the stockist holds more than 2.5 months of secondary sales (Doc 02 p.3), "
        "but no secondary sales data is received",
    )


def decide_scheme_line(checks: list[dict]) -> str:
    """Below the minimum → hold terms; no history → a person; over the cap → CFO; else approve terms."""
    by = {c["check"]: c["result"] for c in checks}
    if by.get("min_order") == FAIL:
        return HOLD_TERMS
    if by.get("min_order") == DOUBT:
        return NEEDS_PERSON
    if by.get("cap") == DOUBT:
        return CFO_APPROVAL
    return APPROVE_TERMS


SCHEME_SEVERITY = [HOLD_TERMS, NEEDS_PERSON, CFO_APPROVAL, APPROVE_TERMS]
