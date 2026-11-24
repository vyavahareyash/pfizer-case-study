"""Part A, claims checker: claim → six checks in parallel → decide → explain → guard.

Code does every lookup, rule and route. The model only writes the explanation, and the guard throws that
text away if it holds a number that is not in the check results (architecture note §1).
"""

import json
import operator
import re
from datetime import date
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from agent import rules as R
from agent import tools as T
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


class State(TypedDict, total=False):
    claim: Claim
    checks: Annotated[
        list[dict], operator.add
    ]  # each check node appends its own result
    verdict: str
    explanation: str
    explained_by: str  # "model" or "template"
    model_calls: int


def _earlier(c: Claim) -> list[dict]:
    return T.claim_history(
        c["stockist_code"], c["batch_no"], before=c["claim_date"], exclude=c["claim_no"]
    )


def _invoice(c: Claim) -> dict | None:
    return T.invoice_record(c["invoice_ref"]) if c["invoice_ref"] else None


def check_stockist(s: State) -> dict:
    return {
        "checks": [R.check_stockist(T.stockist_record(s["claim"]["stockist_code"]))]
    }


def check_batch(s: State) -> dict:
    c = s["claim"]
    return {
        "checks": [R.check_batch(T.batch_record(c["batch_no"]), c["expiry_claimed"])]
    }


def check_window(s: State) -> dict:
    c = s["claim"]
    b = T.batch_record(c["batch_no"])
    expiry = b["expiry_date"] if b["found"] else c["expiry_claimed"]
    inv = _invoice(c)
    inv_date = inv["invoice_date"] if inv and inv["found"] else None
    return {
        "checks": [R.check_window(c["claim_type"], c["claim_date"], expiry, inv_date)]
    }


def check_quantity(s: State) -> dict:
    c = s["claim"]
    supplied = T.supplied_packs(c["stockist_code"], c["batch_no"])
    return {"checks": [R.check_quantity(c["qty"], supplied, _earlier(c))]}


def check_earlier_claims(s: State) -> dict:
    c = s["claim"]
    return {"checks": [R.check_earlier_claims(c["qty"], _earlier(c))]}


def check_invoice(s: State) -> dict:
    c = s["claim"]
    return {
        "checks": [
            R.check_invoice(
                c["invoice_ref"], _invoice(c), c["stockist_code"], c["batch_no"]
            )
        ]
    }


CHECKS = [
    check_stockist,
    check_batch,
    check_window,
    check_quantity,
    check_earlier_claims,
    check_invoice,
]


def decide(s: State) -> dict:
    return {"verdict": R.decide(s["checks"])}


EXPLAIN = (
    "You write for the expiry-claims team at Pfizer Limited. Given a claim, the verdict and the check "
    "results, explain in two or three plain sentences why the claim got this verdict and what the person "
    "should do next. For REJECT, name the rule that was broken; for NEEDS A PERSON, say what they must "
    "check. Use only facts and numbers that appear in the input. Do not change the verdict."
)


def _facts(s: State) -> str:
    return json.dumps(
        {"claim": s["claim"], "verdict": s["verdict"], "checks": s["checks"]},
        default=str,
    )


def explain(s: State) -> dict:
    try:
        reply = get_llm().invoke([("system", EXPLAIN), ("human", _facts(s))])
    except ValueError:  # no API key: the checks still stand, the template explains them
        return {"explanation": "", "model_calls": 0}
    return {"explanation": reply.content, "model_calls": 1}


def numbers_grounded(text: str, facts: str) -> bool:
    """Every digit run in the text must appear in the facts (accuracy bar rule 2)."""
    return set(re.findall(r"\d+", text)) <= set(re.findall(r"\d+", facts))


def template(s: State) -> str:
    not_passed = [c for c in s["checks"] if c["result"] != R.PASS] or s["checks"]
    return f"{s['verdict']}: " + "; ".join(c["reason"] for c in not_passed) + "."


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


def run_claim(claim: Claim) -> dict:
    final = graph.invoke({"claim": claim, "checks": []})
    order = {fn.__name__.removeprefix("check_"): i for i, fn in enumerate(CHECKS)}
    return {
        "verdict": final["verdict"],
        "explanation": final["explanation"],
        "explained_by": final["explained_by"],
        "checks": sorted(final["checks"], key=lambda c: order[c["check"]]),
        "model_calls": final["model_calls"],
    }
