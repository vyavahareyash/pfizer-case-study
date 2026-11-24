"""The Scenario Lab: run any row of checks/check_set.csv through the real product code and compare it with
the expected result agreed by hand. The catalog is also the accuracy check set (accuracy bar rule 3): only
rows with agreed_by filled in count toward the score.

Expected values are a JSON object; each key names one fact about the result:
  outcome, lines, batch_no, qty, invoice_ref, status_found, status_claims, model_calls  (claim emails)
  verdict, explained_by, check:<name>                                                    (claim lines, items)
  from_cnf, packs, cnf_code, block_date, min_order, cap, summary.<field>, problems       (B and C)
A key ending in _contains passes when its text contains the expected words.
"""

import csv
import json
from datetime import date
from pathlib import Path

from agent import allocation, runs, schemes
from agent import graph as claims_graph
from agent.data import tables
from agent.llm import SIMULATE
from agent.simulate import MODES

CATALOG = Path(__file__).resolve().parent.parent / "checks" / "check_set.csv"
PART_RUN = {"A": "claims", "F": "claims", "B": "allocation", "C": "schemes"}
_review_cache: dict = {}  # code-only B and C reviews, one per date or quarter per process


def catalog() -> list[dict]:
    with open(CATALOG, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["input"] = json.loads(r["input"])
        r["expected"] = json.loads(r["expected"])
        r["agreed"] = bool(r["agreed_by"].strip())
    return rows


def _email(email_id: str) -> dict:
    e = tables()["emails"].set_index("email_id").loc[email_id]
    return {
        "received_date": e.received_date.date(),
        "stockist_code": e.stockist_code_by_mailbox_rule,
        "subject": e.subject,
        "body": e.body,
    }


def _claim(fields: dict) -> dict:
    c = dict(fields)
    for k in ("claim_date", "expiry_claimed"):
        if c.get(k):
            c[k] = date.fromisoformat(c[k])
    return c


def _checks_flat(checks: list[dict]) -> dict:
    out = {}
    for c in checks:
        out[f"check:{c['check']}"] = c["result"]
        out[f"check:{c['check']}_text"] = c["reason"]
    return out


def _summary_flat(summary: dict) -> dict:
    out = {}
    for k, v in summary.items():
        if k == "cover_by_cnf":
            out.update({f"summary.cover.{c}": x["cover"] for c, x in v.items()})
        elif not isinstance(v, dict):
            out[f"summary.{k}"] = v
    return out


def _review(kind: str, key) -> dict:
    """Code-only B or C review, cached: scenarios test the code's decisions, which do not need the model."""
    if (kind, key) not in _review_cache:
        fn, part = (
            (allocation.run_allocation, "allocation")
            if kind == "B"
            else (schemes.run_schemes, "schemes")
        )
        _review_cache[(kind, key)] = runs.record(part, {"key": str(key)}, fn, key)
    return _review_cache[(kind, key)]


def _matches(row: dict, sel: dict) -> bool:
    return all(row.get(k) == v for k, v in sel.items())


def _execute(inp: dict, part: str) -> tuple[dict, dict, dict]:
    """Run the scenario's input; return (facts for comparison, output to show, run record)."""
    if "email_id" in inp:
        r = runs.record(
            "claims",
            {"email_id": inp["email_id"]},
            claims_graph.run_email,
            _email(inp["email_id"]),
        )
        out = r["result"]
        first = out["lines"][0]["claim"] if out["lines"] else {}
        facts = {
            "outcome": out["outcome"],
            "lines": [ln["verdict"] for ln in out["lines"]],
            "batch_no": first.get("batch_no"),
            "qty": first.get("qty"),
            "invoice_ref": first.get("invoice_ref"),
            "status_found": [
                s.get("found", True) for s in out["status"] if "claims" not in s
            ],
            "status_claims": [len(s["claims"]) for s in out["status"] if "claims" in s],
            "problem_text": " ".join(out["problems"]),
            "model_calls": out["model_calls"],
        }
        return facts, out, r["record"]
    if "claim" in inp:
        r = runs.record(
            "claims",
            {"claim": inp["claim"]["batch_no"]},
            claims_graph.run_claim,
            _claim(inp["claim"]),
        )
        out = r["result"]
        facts = {
            "verdict": out["verdict"],
            "explained_by": out["explained_by"],
            "model_calls": out["model_calls"],
        }
        return facts | _checks_flat(out["checks"]), out, r["record"]
    if part == "B":
        r = _review("B", date.fromisoformat(inp["as_of"]))
        res = r["result"]
        if inp.get("summary"):
            facts = _summary_flat(res["summary"]) | {
                "stranded_note_text": res.get("stranded_note") or "",
                "problems_text": " ".join(res["problems"]),
            }
            return (
                facts,
                {
                    k: res[k]
                    for k in ("as_of", "summary", "problems", "stranded_note", "fefo")
                },
                r["record"],
            )
        item = next((i for i in res["items"] if _matches(i, inp["item"])), None)
        if item is None:
            return {"found": False}, {"not_found": inp["item"]}, r["record"]
        facts = {
            k: item.get(k)
            for k in ("kind", "from_cnf", "to_cnf", "packs", "cnf_code", "batch_no")
        }
        facts["block_date"] = (
            str(item["block_date"]) if item.get("block_date") else None
        )
        return facts | _checks_flat(item["checks"]), item, r["record"]
    if part == "C":
        r = _review("C", inp["quarter"])
        res = r["result"]
        if inp.get("summary"):
            facts = _summary_flat(res["summary"]) | {
                "problems_text": " ".join(res["problems"])
            }
            return (
                facts,
                {k: res[k] for k in ("quarter", "summary", "problems")},
                r["record"],
            )
        for item in res["items"]:
            line = next((ln for ln in item["lines"] if _matches(ln, inp["line"])), None)
            if line:
                facts = {
                    "verdict": line["verdict"],
                    "min_order_text": line["checks"][0]["reason"],
                    "cap_text": line["checks"][1]["reason"],
                }
                return (
                    facts,
                    {
                        "stockist": {k: v for k, v in item.items() if k != "lines"},
                        "line": line,
                    },
                    r["record"],
                )
        return {"found": False}, {"not_found": inp["line"]}, r["record"]
    raise ValueError(f"Scenario input not understood: {inp}")


def _compare(expected: dict, facts: dict) -> list[dict]:
    out = []
    for key, want in expected.items():
        if key.endswith("_contains"):
            base = key[: -len("_contains")].removesuffix(
                "s"
            )  # problems_contains → problem_text
            got = facts.get(f"{base}_text", facts.get(f"{base}s_text", ""))
            ok = str(want) in str(got)
        else:
            got = facts.get(key)
            ok = got == want
        out.append({"key": key, "expected": want, "actual": got, "ok": ok})
    return out


def run_scenario(scenario_id: str, model_available: bool = True) -> dict:
    row = next((r for r in catalog() if r["id"] == scenario_id), None)
    if row is None:
        return {"id": scenario_id, "error": "No such scenario"}
    inp = row["input"]
    mode = inp.get("simulate")
    head = {
        k: row[k]
        for k in (
            "id",
            "part",
            "category",
            "title",
            "why",
            "source",
            "agreed",
            "agreed_by",
            "agreed_on",
        )
    }
    head |= {
        "input": inp,
        "expected": row["expected"],
        "simulate": mode,
        "simulate_label": MODES.get(mode),
    }
    if row["needs_model"] == "yes" and not model_available:
        return {
            **head,
            "status": "SKIPPED",
            "reason": "Needs the model to read the email; no API key",
        }
    token = SIMULATE.set(mode)
    try:
        facts, output, record = _execute(inp, row["part"])
    finally:
        SIMULATE.reset(token)
    comparisons = _compare(row["expected"], facts)
    passed = all(c["ok"] for c in comparisons)
    return {
        **head,
        "status": "PASS" if passed else "FAIL",
        "comparisons": comparisons,
        "output": output,
        "record": record,
    }


def score(results: list[dict]) -> dict:
    agreed = [
        r for r in results if r.get("agreed") and r.get("status") in ("PASS", "FAIL")
    ]
    return {
        "agreed_run": len(agreed),
        "agreed_passed": sum(r["status"] == "PASS" for r in agreed),
        "drafts_run": sum(
            1
            for r in results
            if not r.get("agreed") and r.get("status") in ("PASS", "FAIL")
        ),
        "drafts_passed": sum(
            1 for r in results if not r.get("agreed") and r.get("status") == "PASS"
        ),
        "skipped": sum(1 for r in results if r.get("status") == "SKIPPED"),
    }


def run_all(model_available: bool = True) -> dict:
    """Every scenario in catalog order (the saved lab run). B and C reviews are shared, so their model calls,
    which are 0 in code-only mode, are not double counted."""
    results = [run_scenario(r["id"], model_available) for r in catalog()]
    calls = sum(
        r["record"]["model_calls"]
        for r in results
        if r.get("part") in ("A", "F") and r.get("record")
    )
    return {"results": results, "score": score(results), "model_calls": calls}
