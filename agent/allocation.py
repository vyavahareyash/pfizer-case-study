"""Part B, allocation review for one snapshot date (users: Vaishali Kapoor, Kavita Rao).

load_stock ─┐
find_stranded ─┼→ plan_moves → decide (rank) → explain (model, one per item) → guard → END
measure_fefo ─┘
Code finds every short C&F, every proposal and every stranded batch; the model only explains each item.
"""

import itertools
import json
import operator
from datetime import date, timedelta
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

import config
from agent import rules as R
from agent import tools as T
from agent.graph import numbers_grounded, traced
from agent.llm import get_llm

SNAP = "cnf_stock_snapshot.csv"


class State(TypedDict, total=False):
    as_of: date
    stock: dict
    moves: list[dict]
    stranded: dict
    fefo: dict
    items: list[dict]
    problems: list[str]
    model_calls: int
    trace: Annotated[list[dict], operator.add]


def _row(source, row_id, **values):
    return {"source": source, "id": row_id, "values": values}


@traced("code")
def load_stock(s: State) -> dict:
    stock = T.cnf_stock(s["as_of"])
    if not stock["found"]:
        return {"stock": stock, "problems": [f"No stock snapshot on {s['as_of']}"]}
    return {"stock": stock}


@traced("code")
def find_stranded(s: State) -> dict:
    hist = T.batch_qty_history(s["as_of"], config.STRANDED_SNAPSHOTS)
    dates = hist["dates"]
    monthly = len(dates) == config.STRANDED_SNAPSHOTS and all(
        (b - a).days <= 31 for a, b in itertools.pairwise(dates)
    )
    if not monthly:
        return {
            "stranded": {
                "available": False,
                "dates": dates,
                "rows": [],
                "note": f"Needs {config.STRANDED_SNAPSHOTS} monthly snapshots up to {s['as_of']}",
            }
        }
    rows = [r for r in hist["rows"] if R.is_stranded(r["qtys"])]
    return {"stranded": {"available": True, "dates": dates, "rows": rows}}


@traced("code")
def measure_fefo(s: State) -> dict:
    return {"fefo": T.fefo_breach(s["as_of"])}


@traced("code")
def plan_moves(s: State) -> dict:
    stock = s["stock"]
    if not stock["found"]:
        return {"moves": []}
    pairs, batches = stock["pairs"], stock["batches"]
    moves = []
    for sku in sorted({p["sku_code"] for p in pairs}):
        moves += R.plan_moves(
            sku,
            [p for p in pairs if p["sku_code"] == sku],
            [b for b in batches if b["sku_code"] == sku],
            s["as_of"],
        )
    return {"moves": moves}


def _move_item(p: dict, as_of: date) -> dict:
    price = T.pts(p["sku_code"]) or 0
    r = p["receiver"]
    ev = [
        _row(
            SNAP,
            f"{as_of}|{p['to_cnf']}|{p['sku_code']}",
            qty=r["qty"],
            avg_monthly_outward=r["outward"],
        )
    ]
    item = {
        "kind": p["kind"],
        "sku_code": p["sku_code"],
        "to_cnf": p["to_cnf"],
        "title": f"{p['sku_code']}: {p['to_cnf']} is short",
        "checks": R.move_checks(p),
    }
    if p["kind"] == R.MOVE:
        sd = p["sender"]
        ev.append(
            _row(
                SNAP,
                f"{as_of}|{p['from_cnf']}|{p['sku_code']}",
                qty=sd["qty"],
                avg_monthly_outward=sd["outward"],
            )
        )
        ev += [
            _row(
                SNAP,
                f"{as_of}|{p['from_cnf']}|{b['batch_no']}",
                packs_to_move=b["packs"],
                expiry_date=b["expiry_date"],
            )
            for b in p["batches"]
        ]
        item.update(
            from_cnf=p["from_cnf"],
            packs=p["packs"],
            batches=p["batches"],
            value_inr=round(p["packs"] * price),
            title=f"Move {p['packs']} packs of {p['sku_code']} from {p['from_cnf']} to {p['to_cnf']}",
        )
    ev.append(_row("sku_master.csv", p["sku_code"], pts_inr=price))
    return {**item, "evidence": ev}


def _stranded_item(row: dict, dates: list, fefo: dict) -> dict:
    b = T.batch_record(row["batch_no"])
    expiry = b.get("expiry_date")
    block = expiry - timedelta(days=config.BLOCK_DAYS_BEFORE_EXPIRY) if expiry else None
    price = T.pts(b.get("sku_code", "")) or 0
    qty = row["qtys"][-1]
    breach = (
        fefo.get("breach_pct", {}).get(row["cnf_code"]) if fefo.get("found") else None
    )
    checks = [
        R._r(
            "unmoved",
            R.PASS,
            f"{qty} packs on every snapshot from {dates[0]} to {dates[-1]}: not picked (nb03 D-04 rule)",
        ),
        R._r(
            "block_date",
            R.DOUBT if block else R.PASS,
            f"Expires {expiry}; enters the {config.BLOCK_DAYS_BEFORE_EXPIRY}-day block on {block} and is then "
            "destroyed (Doc 03 p.3, Doc 02 p.4)"
            if block
            else "Batch not in the batch master",
        ),
    ]
    if breach is not None:
        checks.append(
            R._r(
                "fefo",
                R.FAIL if breach > 0 else R.PASS,
                f"{row['cnf_code']} dispatched {breach}% of packs past an older batch from {fefo['from']} to "
                f"{fefo['to']}; FEFO target is 100% (Doc 03 p.4)",
            )
        )
    return {
        "kind": R.STRANDED,
        "title": f"Batch {row['batch_no']} unmoved at {row['cnf_code']}",
        "cnf_code": row["cnf_code"],
        "batch_no": row["batch_no"],
        "sku_code": b.get("sku_code"),
        "packs": qty,
        "block_date": block,
        "value_inr": round(qty * price),
        "checks": checks,
        "evidence": [
            _row(SNAP, f"{d}|{row['cnf_code']}|{row['batch_no']}", qty=q)
            for d, q in zip(dates, row["qtys"])
        ]
        + [_row("batch_master.csv", row["batch_no"], expiry_date=expiry)],
    }


@traced("code")
def decide(s: State) -> dict:
    """Rank: moves by value, then SKUs with no source, then stranded batches by block date."""
    moves = [_move_item(p, s["as_of"]) for p in s.get("moves", [])]
    moves.sort(key=lambda i: (i["kind"] != R.MOVE, -i.get("value_inr", 0), i["title"]))
    st = s["stranded"]
    stranded = [_stranded_item(r, st["dates"], s["fefo"]) for r in st["rows"]]
    stranded.sort(key=lambda i: (i["block_date"] or date.max, i["batch_no"]))
    items = moves + stranded
    for n, it in enumerate(items, 1):
        it["id"] = f"B-{n:03d}"
        it["verdict"] = it["kind"]
    return {"items": items}


EXPLAIN = (
    "You write for the supply planning team at Pfizer Limited (Vaishali Kapoor, Kavita Rao). Given one item "
    "from the allocation review and the checks behind it, explain in two plain sentences what the item is "
    "and what the planner should do. A person approves every stock move. Use only facts and numbers that "
    "appear in the input, written exactly as they appear there (dates as 2027-03-01). Do not change the "
    "recommendation."
)


def _facts(item: dict) -> str:
    keep = {
        k: v
        for k, v in item.items()
        if k not in ("evidence", "explanation", "explained_by")
    }
    keep["checks"] = [
        {k: c[k] for k in ("check", "result", "reason")} for c in item["checks"]
    ]
    return json.dumps(
        keep, default=str, ensure_ascii=False
    )  # keep § and ₹ as characters for the guard


def template(item: dict) -> str:
    return f"{item['verdict']}: " + "; ".join(c["reason"] for c in item["checks"]) + "."


@traced("model")
def explain(s: State) -> dict:
    items = s.get("items", [])
    if not items:
        return {"model_calls": 0}
    try:
        llm = get_llm()
    except ValueError:  # no key: the review still stands, the template explains it
        return {"items": [{**i, "explanation": ""} for i in items], "model_calls": 0}
    replies = llm.batch(
        [[("system", EXPLAIN), ("human", _facts(i))] for i in items],
        config={"max_concurrency": 8},
        return_exceptions=True,
    )
    texts = [r.content if hasattr(r, "content") else "" for r in replies]
    return {
        "items": [{**i, "explanation": t} for i, t in zip(items, texts)],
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
for fn in (load_stock, find_stranded, measure_fefo, plan_moves, decide, explain, guard):
    builder.add_node(fn.__name__, fn)
for fn in (load_stock, find_stranded, measure_fefo):
    builder.add_edge(START, fn.__name__)
builder.add_edge("load_stock", "plan_moves")
builder.add_edge(["plan_moves", "find_stranded", "measure_fefo"], "decide")
builder.add_edge("decide", "explain")
builder.add_edge("explain", "guard")
builder.add_edge("guard", END)
allocation_graph = builder.compile()


def run_allocation(as_of: date) -> dict:
    final = allocation_graph.invoke({"as_of": as_of, "problems": []})
    stock, items = final["stock"], final.get("items", [])
    summary = {}
    if stock["found"]:
        pairs = stock["pairs"]
        by_cnf = {}
        for p in pairs:
            c = by_cnf.setdefault(
                p["cnf_code"], {"cnf_city": p["cnf_city"], "qty": 0, "outward": 0}
            )
            c["qty"] += p["qty"]
            c["outward"] += p["outward"]
        moves = [i for i in items if i["kind"] == R.MOVE]
        summary = {
            "national_cover": R.months_of_cover(
                sum(p["qty"] for p in pairs), sum(p["outward"] for p in pairs)
            ),
            "cover_by_cnf": {
                c: {**v, "cover": R.months_of_cover(v["qty"], v["outward"])}
                for c, v in sorted(by_cnf.items())
            },
            "short_pairs": sum(
                R.is_short(R.months_of_cover(p["qty"], p["outward"])) for p in pairs
            ),
            "moves": len(moves),
            "packs_to_move": sum(i["packs"] for i in moves),
            "value_to_move_inr": sum(i["value_inr"] for i in moves),
            "no_source": sum(i["kind"] == R.NO_SOURCE for i in items),
            "stranded": sum(i["kind"] == R.STRANDED for i in items),
            "stranded_value_inr": sum(
                i["value_inr"] for i in items if i["kind"] == R.STRANDED
            ),
        }
    return {
        "as_of": as_of,
        "problems": final.get("problems", []),
        "summary": summary,
        "stranded_note": final["stranded"].get("note"),
        "fefo": final["fefo"],
        "items": items,
        "model_calls": final.get("model_calls", 0),
        "trace": final["trace"],
    }
