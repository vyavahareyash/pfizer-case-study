"""Part C, quarter-end scheme review for one quarter (user: Arjun Sethi, NSM; Sales Ops).

load_orders ──┐
load_primary ─┼→ check_lines → group (per stockist, rank) → explain (model, one per stockist) → guard → END
load_claim_back ┘
A replay: each scheme order line is checked as if it were being approved on its order day, in date order.
Code sets every line's verdict; the model only explains each stockist's lines.
"""

import json
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

import config
from agent import rules as R
from agent import tools as T
from agent.graph import numbers_grounded, traced
from agent.llm import get_llm

SALES = "primary_sales.csv"


class State(TypedDict, total=False):
    quarter: str
    orders: list[dict]
    primary: float
    claim_back: dict
    lines: list[dict]
    summary: dict
    items: list[dict]
    problems: list[str]
    model_calls: int
    trace: Annotated[list[dict], operator.add]


@traced("code")
def load_orders(s: State) -> dict:
    if s["quarter"] not in T.scheme_quarters():
        return {
            "orders": [],
            "problems": [f"No scheme quarter {s['quarter']} with 3 months of history"],
        }
    return {"orders": T.scheme_orders(s["quarter"], config.SCHEME_HISTORY_MONTHS)}


@traced("code")
def load_primary(s: State) -> dict:
    return {"primary": T.quarter_primary(s["quarter"])}


@traced("code")
def load_claim_back(s: State) -> dict:
    start = T.quarter_start(s["quarter"])
    return {"claim_back": T.claim_back_rates(start) if start else {}}


@traced("code")
def check_lines(s: State) -> dict:
    """In order-date order: minimum order, then the running free goods against the cap (held lines add none)."""
    primary = s["primary"]
    committed = committed_all = 0.0
    crossed_at = crossed_at_all = None
    lines = []
    for o in s.get("orders", []):
        earn = R.free_if_filled(o["ordered_qty"], o["scheme_code"], o["pts_inr"])
        committed_all += earn
        if (
            crossed_at_all is None
            and committed_all > primary * config.SCHEME_CAP_PCT / 100
        ):
            crossed_at_all = o["invoice_no"]
        checks = [R.check_min_order(o["ordered_qty"], o["prev_months"])]
        if checks[0]["result"] == R.FAIL:
            checks.append(
                R._r(
                    "cap",
                    R.PASS,
                    "Terms held, so this order adds no free goods to the cap",
                )
            )
        else:
            committed += earn
            checks.append(R.check_cap(committed, primary))
            if crossed_at is None and checks[-1]["result"] == R.DOUBT:
                crossed_at = o["invoice_no"]
        checks.append(R.check_stock_norm())
        lines.append(
            {
                **o,
                "free_if_filled_inr": round(earn),
                "checks": checks,
                "verdict": R.decide_scheme_line(checks),
            }
        )
    pct = round(committed / primary * 100, 2) if primary else None
    pct_all = round(committed_all / primary * 100, 2) if primary else None
    return {
        "lines": lines,
        "summary": {
            "quarter_primary_inr": round(primary),
            "cap_pct": config.SCHEME_CAP_PCT,
            "free_if_all_filled_pct": pct_all,  # every order given terms, as happened
            "free_with_holds_pct": pct,  # terms held on orders below the minimum
            "cap_crossed_at_invoice_as_happened": crossed_at_all,
            "cap_crossed_at_invoice_with_holds": crossed_at,
        },
    }


def _line_row(ln: dict) -> dict:
    return {
        "source": SALES,
        "id": ln["invoice_no"],
        "values": {
            "invoice_date": ln["invoice_date"],
            "sku_code": ln["sku_code"],
            "ordered_qty": ln["ordered_qty"],
            "invoiced_total": ln["invoiced_total"],
            "free_total": ln["free_total"],
            "scheme_code": ln["scheme_code"],
        },
    }


@traced("code")
def group(s: State) -> dict:
    """One item per stockist: its lines, the worst line verdict, free goods held, claim-back evidence."""
    stockists = {}
    for ln in s.get("lines", []):
        stockists.setdefault(ln["stockist_code"], []).append(ln)
    items = []
    for code, lines in stockists.items():
        st = T.stockist_record(code)
        counts = {v: sum(ln["verdict"] == v for ln in lines) for v in R.SCHEME_SEVERITY}
        verdict = next(v for v in R.SCHEME_SEVERITY if counts[v])
        held = sum(
            ln["free_if_filled_inr"] for ln in lines if ln["verdict"] == R.HOLD_TERMS
        )
        cb = s["claim_back"].get(code)
        checks = [
            R._r(
                "min_order",
                R.FAIL if counts[R.HOLD_TERMS] else R.PASS,
                f"{counts[R.HOLD_TERMS]} of {len(lines)} orders below {config.SCHEME_MIN_ORDER_MULTIPLE}x the "
                f"3-month average; free goods held ₹{held} (Doc 02 p.5)",
            ),
            R._r(
                "cap",
                R.DOUBT if counts[R.CFO_APPROVAL] else R.PASS,
                f"{counts[R.CFO_APPROVAL]} orders placed after the quarter crossed the "
                f"{config.SCHEME_CAP_PCT:g}% cap (Doc 02 p.2)",
            ),
            R._r(
                "no_history",
                R.DOUBT if counts[R.NEEDS_PERSON] else R.PASS,
                f"{counts[R.NEEDS_PERSON]} orders with no purchases in the previous 3 months",
            ),
            R.check_stock_norm(),
            R._r(
                "claim_back",
                R.INFO,
                f"Evidence only: {cb['claimed_packs']} of {cb['scheme_batch_packs']} packs claimed back "
                f"({cb['rate_pct']}%) on scheme batches that expired before this quarter"
                if cb
                else "Evidence only: no expired scheme batches for this stockist before this quarter",
            ),
        ]
        items.append(
            {
                "kind": "stockist",
                "stockist_code": code,
                "title": f"{code} · {st.get('stockist_name', 'not in stockist master')}"
                f"{' · ' + st['city'] if st.get('city') else ''}",
                "verdict": verdict,
                "counts": counts,
                "free_held_inr": held,
                "free_if_filled_inr": sum(ln["free_if_filled_inr"] for ln in lines),
                "claim_back": cb,
                "checks": checks,
                "lines": lines,
                "evidence": [_line_row(ln) for ln in lines]
                + (
                    [
                        {
                            "source": "stockist_master.csv",
                            "id": code,
                            "values": {"name": st["stockist_name"]},
                        }
                    ]
                    if st["found"]
                    else []
                ),
            }
        )
    items.sort(
        key=lambda i: (
            R.SCHEME_SEVERITY.index(i["verdict"]),
            -i["free_held_inr"],
            i["stockist_code"],
        )
    )
    for n, it in enumerate(items, 1):
        it["id"] = f"C-{n:03d}"
    summary = {
        **s.get("summary", {}),
        "stockists": len(items),
        "order_lines": len(s.get("lines", [])),
        "lines_by_verdict": {
            v: sum(i["counts"][v] for i in items) for v in R.SCHEME_SEVERITY
        },
        "free_held_inr": sum(i["free_held_inr"] for i in items),
    }
    return {"items": items, "summary": summary}


EXPLAIN = (
    "You write for Arjun Sethi, National Sales Manager at Pfizer Limited, and his Sales Ops team. Given one "
    "stockist's quarter-end scheme orders and the checks behind them, explain in two or three plain sentences "
    "what the result is and what the team should do before confirming scheme terms. A person decides; do not "
    "change any verdict. Use only facts and numbers that appear in the input, written exactly as they appear "
    "there (dates as 2026-09-28)."
)


def _facts(item: dict) -> str:
    keep = {
        k: item[k]
        for k in (
            "stockist_code",
            "title",
            "verdict",
            "counts",
            "free_held_inr",
            "free_if_filled_inr",
            "claim_back",
        )
    }
    keep["checks"] = [
        {k: c[k] for k in ("check", "result", "reason")} for c in item["checks"]
    ]
    keep["lines"] = [
        {
            "invoice_no": ln["invoice_no"],
            "invoice_date": ln["invoice_date"],
            "sku_code": ln["sku_code"],
            "verdict": ln["verdict"],
            "min_order": ln["checks"][0]["reason"],
        }
        for ln in item["lines"]
    ]
    return json.dumps(
        keep, default=str, ensure_ascii=False
    )  # keep § and ₹ as characters for the guard


def template(item: dict) -> str:
    shown = [c["reason"] for c in item["checks"] if c["result"] != R.PASS]
    return f"{item['verdict']}: " + "; ".join(shown) + "."


@traced("model")
def explain(s: State) -> dict:
    items = s.get("items", [])
    if not items:
        return {"model_calls": 0}
    try:
        llm = get_llm()
    except ValueError:  # no key: the review stands, the template explains it
        return {"items": [{**i, "explanation": ""} for i in items], "model_calls": 0}
    replies = llm.batch(
        [[("system", EXPLAIN), ("human", _facts(i))] for i in items],
        config={"max_concurrency": 8},
        return_exceptions=True,
    )
    texts = [r.content if hasattr(r, "content") else "" for r in replies]
    return {
        "items": [{**i, "explanation": t} for i, t in zip(items, texts, strict=True)],
        "model_calls": len(items),
    }


@traced("code")
def guard(s: State) -> dict:
    out = []
    for i in s.get("items", []):
        text = i.get("explanation", "")
        if text and numbers_grounded(text, _facts(i)):
            out.append({**i, "explained_by": "model"})
        else:
            out.append({**i, "explanation": template(i), "explained_by": "template"})
    return {"items": out}


builder = StateGraph(State)
for fn in (
    load_orders,
    load_primary,
    load_claim_back,
    check_lines,
    group,
    explain,
    guard,
):
    builder.add_node(fn.__name__, fn)
for fn in (load_orders, load_primary, load_claim_back):
    builder.add_edge(START, fn.__name__)
builder.add_edge(["load_orders", "load_primary", "load_claim_back"], "check_lines")
builder.add_edge("check_lines", "group")
builder.add_edge("group", "explain")
builder.add_edge("explain", "guard")
builder.add_edge("guard", END)
scheme_graph = builder.compile()


def run_schemes(quarter: str) -> dict:
    final = scheme_graph.invoke({"quarter": quarter, "problems": []})
    return {
        "quarter": quarter,
        "problems": final.get("problems", []),
        "summary": final.get("summary", {}),
        "items": final.get("items", []),
        "model_calls": final.get("model_calls", 0),
        "trace": final["trace"],
    }
