"""Part A, claims checker. Two graphs:
- graph: one claim line → six checks in parallel → decide → explain → guard.
- email_graph: claim email → extract_claim (model) → verify_extraction → each line through graph,
  or a status lookup, or a person.

Code does every lookup, rule and route. The model only writes the explanation, and the guard throws that
text away if it holds a number that is not in the check results (architecture note §1).
"""

import functools
import json
import operator
import re
import time
from datetime import date
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

import config
from agent import rules as R
from agent import tools as T
from agent.extract import EXTRACT_PROMPT, RESEND, EmailRead, regex_batches, verify
from agent.llm import get_llm


class Claim(TypedDict):
    claim_no: str  # blank for a new claim
    claim_date: date
    stockist_code: str
    batch_no: str
    qty: int
    claim_type: str
    invoice_ref: str  # blank when the stockist gave none
    expiry_claimed: date | None
    # From an email only (optional): earlier lines of the same email, and the stockist saying "resend".
    earlier_in_email: list[dict]
    said_resend: bool


class State(TypedDict, total=False):
    claim: Claim
    checks: Annotated[
        list[dict], operator.add
    ]  # each check node appends its own result
    verdict: str
    explanation: str
    explained_by: str  # "model" or "template"
    model_calls: int
    trace: Annotated[list[dict], operator.add]  # one entry per node run (traced)


def _earlier(c: Claim) -> list[dict]:
    return T.claim_history(
        c["stockist_code"], c["batch_no"], before=c["claim_date"], exclude=c["claim_no"]
    ) + c.get("earlier_in_email", [])


def _invoice(c: Claim) -> dict | None:
    return T.invoice_record(c["invoice_ref"]) if c["invoice_ref"] else None


def traced(kind: str):
    """Record each node run in state['trace'] (node, code/model, ms, outcome) so the UI can show the process."""

    def wrap(fn):
        @functools.wraps(fn)
        def run(s):
            t0 = time.perf_counter()
            out = fn(s)
            step = {
                "node": fn.__name__,
                "kind": kind,
                "ms": round((time.perf_counter() - t0) * 1000),
            }
            if out.get("checks"):
                step["outcome"] = out["checks"][0]["result"]
            if out.get("read"):
                step["outcome"] = out["read"].kind
            if "problems" in out:
                n = len(out["problems"])
                step["outcome"] = f"{n} problem(s)" if n else "ok"
            if "lines" in out:
                step["outcome"] = f"{len(out['lines'])} line(s) checked"
            if "status" in out:
                step["outcome"] = f"{len(out['status'])} looked up"
            for key in ("verdict", "explained_by"):
                if key in out:
                    step["outcome"] = out[key]
            return {**out, "trace": [step]}

        return run

    return wrap


def _row(source: str, row_id: str, **values) -> dict:
    """One evidence row: the file, the row's id in it, and the values the check used."""
    return {"source": source, "id": row_id, "values": values}


def _claims_ev(earlier: list[dict]) -> list[dict]:
    return [
        _row(
            "this email" if c["status"] == "In this email" else "expiry_claims.csv",
            c["claim_no"],
            claim_date=c.get("claim_date"),
            qty_claimed=c["qty_claimed"],
            status=c["status"],
            credit_note_no=c.get("credit_note_no"),
        )
        for c in earlier
    ]


def _check(result: dict, evidence: list[dict]) -> dict:
    return {"checks": [{**result, "evidence": evidence}]}


@traced("code")
def check_stockist(s: State) -> dict:
    st = T.stockist_record(s["claim"]["stockist_code"])
    if not st["found"]:  # unknown or blank code: nothing to show as evidence
        return _check(R.check_stockist(st), [])
    keep = ("stockist_name", "cnf_code", "city", "state")
    ev = [_row("stockist_master.csv", st["stockist_code"], **{k: st[k] for k in keep})]
    return _check(R.check_stockist(st), ev)


@traced("code")
def check_batch(s: State) -> dict:
    c = s["claim"]
    b = T.batch_record(c["batch_no"])
    ev = [
        _row(
            "batch_master.csv",
            b["batch_no"],
            **{
                k: b.get(k)
                for k in ("sku_code", "product_description", "mfg_date", "expiry_date")
            },
        )
    ]
    return _check(R.check_batch(b, c["expiry_claimed"]), ev if b["found"] else [])


@traced("code")
def check_window(s: State) -> dict:
    c = s["claim"]
    b = T.batch_record(c["batch_no"])
    expiry = b["expiry_date"] if b["found"] else c["expiry_claimed"]
    inv = _invoice(c)
    inv_date = inv["invoice_date"] if inv and inv["found"] else None
    ev = []
    if b["found"]:
        ev.append(_row("batch_master.csv", b["batch_no"], expiry_date=expiry))
    if inv_date:
        ev.append(_row("primary_sales.csv", inv["invoice_no"], invoice_date=inv_date))
    result = R.check_window(c["claim_type"], c["claim_date"], expiry, inv_date)
    return _check(result, ev)


@traced("code")
def check_quantity(s: State) -> dict:
    c = s["claim"]
    supplied = T.supplied_packs(c["stockist_code"], c["batch_no"])
    earlier = _earlier(c)
    ev = [
        _row(
            "primary_sales.csv",
            r["invoice_no"],
            invoice_date=r["invoice_date"],
            invoiced_qty=r["invoiced_qty"],
            free_qty=r["free_qty"],
        )
        for r in supplied["invoices"]
    ] + _claims_ev(earlier)
    return _check(R.check_quantity(c["qty"], supplied, earlier), ev)


@traced("code")
def check_earlier_claims(s: State) -> dict:
    c = s["claim"]
    earlier = _earlier(c)
    result = R.check_earlier_claims(c["qty"], earlier, c.get("said_resend", False))
    return _check(result, _claims_ev(earlier))


@traced("code")
def check_invoice(s: State) -> dict:
    c = s["claim"]
    inv = _invoice(c)
    ev = []
    if inv and inv["found"]:
        ev.append(
            _row(
                "primary_sales.csv",
                inv["invoice_no"],
                invoice_date=inv["invoice_date"],
                stockist_code=inv["stockist_code"],
                cnf_code=inv["cnf_code"],
                batches=", ".join(inv["batches"]),
            )
        )
    result = R.check_invoice(c["invoice_ref"], inv, c["stockist_code"], c["batch_no"])
    return _check(result, ev)


CHECKS = [
    check_stockist,
    check_batch,
    check_window,
    check_quantity,
    check_earlier_claims,
    check_invoice,
]


@traced("code")
def decide(s: State) -> dict:
    return {"verdict": R.decide(s["checks"])}


EXPLAIN = (
    "You write for the expiry-claims team at Pfizer Limited, not for the stockist. Given a claim, the "
    "verdict and the check results, explain in two or three plain sentences why the claim got this verdict "
    "and what the team should do next. For REJECT, name the rule that was broken and say no credit note "
    "should be raised; for NEEDS A PERSON, say what they must check; for ELIGIBLE, say a person still "
    "approves the credit note. Use only facts and numbers that appear in the input. Do not change the verdict."
)


def _facts(s: State) -> str:
    """What the model sees and the guard checks against: claim, verdict, check reasons (no evidence rows)."""
    checks = [{k: c[k] for k in ("check", "result", "reason")} for c in s["checks"]]
    return json.dumps(  # ensure_ascii=False: "§5.2" must stay "§5.2", not "§5.2", for the guard
        {"claim": s["claim"], "verdict": s["verdict"], "checks": checks},
        default=str,
        ensure_ascii=False,
    )


@traced("model")
def explain(s: State) -> dict:
    try:
        llm = get_llm()
    except ValueError:  # no API key: the checks still stand, the template explains them
        return {"explanation": "", "model_calls": 0}
    try:
        reply = llm.invoke([("system", EXPLAIN), ("human", _facts(s))])
    except Exception:  # noqa: BLE001 — provider down or timed out: the verdict stands, the template explains
        return {"explanation": "", "model_calls": 1}
    return {"explanation": reply.content, "model_calls": 1}


def numbers_grounded(text: str, facts: str) -> bool:
    """Every digit run in the text must appear in the facts (accuracy bar rule 2).
    Digit-group commas are dropped first, so "18,002" and Indian "2,32,198" are checked as 18002 and 232198."""
    text = re.sub(r"(?<=\d),(?=\d{2})", "", text)
    return set(re.findall(r"\d+", text)) <= set(re.findall(r"\d+", facts))


def template(s: State) -> str:
    not_passed = [c for c in s["checks"] if c["result"] != R.PASS] or s["checks"]
    return f"{s['verdict']}: " + "; ".join(c["reason"] for c in not_passed) + "."


@traced("code")
def guard_explanation(s: State) -> dict:
    text = s["explanation"]
    if text and numbers_grounded(text, _facts(s)):
        return {"explained_by": "model"}
    return {"explanation": template(s), "explained_by": "template"}


builder = StateGraph(State)
for fn in CHECKS:
    builder.add_node(fn.__name__, fn)
    builder.add_edge(START, fn.__name__)
builder.add_node("decide", decide)
builder.add_edge([fn.__name__ for fn in CHECKS], "decide")  # wait for all six
builder.add_node("explain", explain)
builder.add_node("guard_explanation", guard_explanation)
builder.add_edge("decide", "explain")
builder.add_edge("explain", "guard_explanation")
builder.add_edge("guard_explanation", END)
graph = builder.compile()


def _claim_result(final: dict) -> dict:
    order = {fn.__name__.removeprefix("check_"): i for i, fn in enumerate(CHECKS)}
    return {
        "verdict": final["verdict"],
        "explanation": final["explanation"],
        "explained_by": final["explained_by"],
        "checks": sorted(final["checks"], key=lambda c: order[c["check"]]),
        "model_calls": final["model_calls"],
        "trace": final["trace"],
    }


def run_claim(claim: Claim) -> dict:
    return _claim_result(graph.invoke({"claim": claim, "checks": []}))


# ---------------------------------------------------------------------------------------------------------
# Claim email: extract_claim (model) → verify_extraction (code) → route → check each line / look up status.


class Email(TypedDict):
    received_date: date
    stockist_code: str  # from the mailbox rule; blank when the sender is unknown
    subject: str
    body: str


class EmailState(TypedDict, total=False):
    email: Email
    read: EmailRead | None
    verified: dict
    problems: list[str]
    lines: list[dict]
    status: list[dict]
    model_calls: int
    trace: Annotated[list[dict], operator.add]  # one entry per node run (traced)


@traced("model")
def extract_claim(s: EmailState) -> dict:
    """The only model call that fills a form code acts on. One retry on invalid output (architecture §4)."""
    e = s["email"]
    msgs = [
        ("system", EXTRACT_PROMPT),
        ("human", f"Subject: {e['subject']}\n\n{e['body']}"),
    ]
    try:
        llm = get_llm().with_structured_output(EmailRead)
    except ValueError:
        return {
            "read": None,
            "model_calls": 0,
            "problems": [
                "Model not configured, so the email cannot be read; enter the lines by hand"
            ],
        }
    for attempt in (1, 2):
        try:
            return {"read": llm.invoke(msgs), "model_calls": attempt}
        except Exception as err:  # noqa: BLE001 — bad output or provider down: a person reads it, never a 500
            last = err
    return {
        "read": None,
        "model_calls": 2,
        "problems": [f"Model could not read the email ({type(last).__name__})"],
    }


@traced("code")
def verify_extraction(s: EmailState) -> dict:
    if s["read"] is None:
        return {}
    v = verify(s["read"], s["email"]["body"])
    problems = v["problems"]
    if s["read"].kind == "other" and not problems:
        problems = ["Not a claim or a status query; a person should reply"]
    return {"verified": v, "problems": problems}


def route_email(s: EmailState) -> str:
    if s.get("problems"):
        return END
    return "lookup_claim" if s["read"].kind == "status_query" else "check_lines"


@traced("code")
def lookup_claim(s: EmailState) -> dict:
    """Status query: by claim number, or by stockist + batch when the stockist has no number (EML-026)."""
    e, v = s["email"], s["verified"]
    if v["claim_numbers"]:
        return {"status": [T.claim_status(n) for n in v["claim_numbers"]]}
    batches = regex_batches(e["body"])
    if not batches:
        return {"problems": ["Status query without a claim number or batch"]}
    return {
        "status": [
            {
                "stockist_code": e["stockist_code"],
                "batch_no": b,
                "claims": T.claim_history(e["stockist_code"], b),
            }
            for b in batches
        ]
    }


def _claim_type(line: dict, received: date) -> str:
    """Expiry claims are typed by date, in code; transit types only when the email says so."""
    if line["transit_claim"]:
        return line["transit_claim"]
    b = T.batch_record(line["batch_no"])
    expiry = b["expiry_date"] if b["found"] else line["expiry_claimed"]
    return config.EXPIRED if expiry and expiry < received else config.NEAR_EXPIRY


@traced("code")
def check_lines(s: EmailState) -> dict:
    e = s["email"]
    said_resend = bool(RESEND.search(e["subject"] + " " + e["body"]))
    vlines = s["verified"]["lines"]
    claims = [
        {
            "claim_no": "",
            "claim_date": e["received_date"],
            "stockist_code": e["stockist_code"],
            "batch_no": ln["batch_no"],
            "qty": ln["qty"],
            "claim_type": _claim_type(ln, e["received_date"]),
            "invoice_ref": ln["invoice_ref"],
            "expiry_claimed": ln["expiry_claimed"],
            # Earlier lines of this email on the same batch count as earlier claims (EML-013).
            "earlier_in_email": [
                {
                    "claim_no": f"line {j} of this email",
                    "qty_claimed": prev["qty"],
                    "status": "In this email",
                }
                for j, prev in enumerate(vlines[:i], 1)
                if prev["batch_no"] == ln["batch_no"]
            ],
            "said_resend": said_resend,
        }
        for i, ln in enumerate(vlines)
    ]
    finals = graph.batch([{"claim": c, "checks": []} for c in claims])
    lines = [
        {"claim": c, "reading_notes": ln["notes"], **_claim_result(f)}
        for c, ln, f in zip(claims, s["verified"]["lines"], finals)
    ]
    return {
        "lines": lines,
        "model_calls": s["model_calls"] + sum(ln["model_calls"] for ln in lines),
    }


email_builder = StateGraph(EmailState)
email_builder.add_node("extract_claim", extract_claim)
email_builder.add_node("verify_extraction", verify_extraction)
email_builder.add_node("lookup_claim", lookup_claim)
email_builder.add_node("check_lines", check_lines)
email_builder.add_edge(START, "extract_claim")
email_builder.add_edge("extract_claim", "verify_extraction")
email_builder.add_conditional_edges(
    "verify_extraction",
    route_email,
    {"lookup_claim": "lookup_claim", "check_lines": "check_lines", END: END},
)
email_builder.add_edge("lookup_claim", END)
email_builder.add_edge("check_lines", END)
email_graph = email_builder.compile()


def run_email(email: Email) -> dict:
    final = email_graph.invoke({"email": email, "problems": []})
    read = final.get("read")
    if final.get("problems"):
        outcome = R.NEEDS_PERSON
    else:
        outcome = "STATUS" if read.kind == "status_query" else "CLAIM LINES"
    return {
        "outcome": outcome,
        "problems": final.get("problems", []),
        "read": read.model_dump() if read else None,
        "lines": final.get("lines", []),
        "status": final.get("status", []),
        "model_calls": final.get("model_calls", 0),
        "trace": final.get("trace", []),
    }
