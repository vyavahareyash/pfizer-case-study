"""Runs and their record: what produced a result (data files, model, prompt versions, code commit) and what it
cost (model calls, tokens, estimated ₹/$, seconds). Saved runs live in runs/<part>/<run_id>.json; the
scheduled job (scripts/run_batch.py) writes them, the API serves them.
"""

import hashlib
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

from langchain_core.callbacks import get_usage_metadata_callback

import config
from agent import allocation, extract, schemes
from agent import graph as claims_graph
from agent.data import tables
from agent.llm import DEFAULT_MODEL

ROOT = Path(__file__).resolve().parent.parent
DATA, RUNS = ROOT / "data", ROOT / "runs"

PARTS = {
    "claims": {
        "schedule": "daily 07:00: emails received since the last run",
        "data": [
            "claim_emails.csv",
            "expiry_claims.csv",
            "primary_sales.csv",
            "batch_master.csv",
            "sku_master.csv",
            "stockist_master.csv",
        ],
        "prompts": {
            "extract_claim": extract.EXTRACT_PROMPT,
            "explain_claim": claims_graph.EXPLAIN,
        },
    },
    "allocation": {
        "schedule": "monthly: on each new C&F stock snapshot",
        "data": [
            "cnf_stock_snapshot.csv",
            "primary_sales.csv",
            "batch_master.csv",
            "sku_master.csv",
        ],
        "prompts": {"explain_allocation": allocation.EXPLAIN},
    },
    "schemes": {
        "schedule": "quarter-end: from the 22nd of the last month, as scheme orders arrive",
        "data": [
            "primary_sales.csv",
            "expiry_claims.csv",
            "batch_master.csv",
            "stockist_master.csv",
        ],
        "prompts": {"explain_scheme": schemes.EXPLAIN},
    },
    "scenarios": {
        "schedule": "on every change, and before the panel: the whole check set",
        "data": [
            "claim_emails.csv",
            "expiry_claims.csv",
            "primary_sales.csv",
            "batch_master.csv",
            "sku_master.csv",
            "stockist_master.csv",
            "cnf_stock_snapshot.csv",
        ],
        "prompts": {
            "extract_claim": extract.EXTRACT_PROMPT,
            "explain_claim": claims_graph.EXPLAIN,
            "explain_allocation": allocation.EXPLAIN,
            "explain_scheme": schemes.EXPLAIN,
        },
    },
}


def _short_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def _data_files(names: list[str]) -> list[dict]:
    out = []
    for n in names:
        raw = (DATA / n).read_bytes()
        out.append(
            {"file": n, "rows": raw.count(b"\n") - 1, "sha256": _short_hash(raw)}
        )
    return out


def _commit() -> str:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--", "agent", "config.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        return sha + ("+uncommitted" if dirty else "")
    except (
        OSError,
        subprocess.CalledProcessError,
    ):  # no git on the host (e.g. Vercel): say so
        return "unknown"


def _cost(usage: dict) -> dict:
    inp = sum(u.get("input_tokens", 0) for u in usage.values())
    out = sum(u.get("output_tokens", 0) for u in usage.values())
    price_in, price_out = config.MODEL_PRICE_USD_PER_M.get(DEFAULT_MODEL, (None, None))
    usd = (
        None if price_in is None else round((inp * price_in + out * price_out) / 1e6, 5)
    )
    return {
        "input_tokens": inp,
        "output_tokens": out,
        "usd": usd,
        "inr": None if usd is None else round(usd * config.USD_INR, 2),
    }


def record(part: str, params: dict, fn, *args) -> dict:
    """Run fn(*args) and return {"record": ..., "result": ...}. Tokens come from LangChain's usage callback."""
    spec = PARTS[part]
    tables()  # load data before timing, so seconds measure the run, not the first CSV read
    t0 = time.perf_counter()
    with get_usage_metadata_callback() as cb:
        result = fn(*args)
    seconds = round(time.perf_counter() - t0, 1)
    rec = {
        "part": part,
        "schedule": spec["schedule"],
        "params": params,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "seconds": seconds,
        "model": DEFAULT_MODEL,
        "model_calls": _model_calls(result),
        "tokens_and_cost": _cost(cb.usage_metadata),
        "price_basis": "list price in config.py; check the provider's current price",
        "prompts": {k: _short_hash(v.encode()) for k, v in spec["prompts"].items()},
        "data_files": _data_files(spec["data"]),
        "code_commit": _commit(),
    }
    return {"record": rec, "result": result}


def _model_calls(result) -> int:
    if isinstance(result, list):
        return sum(r.get("model_calls", 0) for r in result)
    return result.get("model_calls", 0)


# --- the three scheduled jobs ---------------------------------------------------------------------------


def claims_inbox(received_to=None) -> dict:
    """Daily claims run: every email in the inbox received up to `received_to` (whole inbox if None)."""
    e = tables()["emails"]
    if received_to is not None:
        e = e[e.received_date.dt.date <= received_to]
    emails = []
    for r in e.sort_values(["received_date", "email_id"]).itertuples():
        out = claims_graph.run_email(
            {
                "received_date": r.received_date.date(),
                "stockist_code": r.stockist_code_by_mailbox_rule,
                "subject": r.subject,
                "body": r.body,
            }
        )
        emails.append(
            {
                "email_id": r.email_id,
                "received_date": r.received_date.date(),
                "from_name": r.from_name,
                "stockist_code": r.stockist_code_by_mailbox_rule,
                "subject": r.subject,
                "body": r.body,
                **out,
            }
        )
    lines = [ln for em in emails for ln in em["lines"]]
    return {
        "emails": emails,
        "summary": {
            "emails": len(emails),
            "received_from": min((em["received_date"] for em in emails), default=None),
            "received_to": max((em["received_date"] for em in emails), default=None),
            "claim_lines": len(lines),
            "lines_by_verdict": {
                v: sum(ln["verdict"] == v for ln in lines)
                for v in ("REJECT", "NEEDS A PERSON", "ELIGIBLE")
            },
            "status_queries": sum(em["outcome"] == "STATUS" for em in emails),
            "emails_to_a_person": sum(
                em["outcome"] == "NEEDS A PERSON" for em in emails
            ),
        },
        "model_calls": sum(em["model_calls"] for em in emails),
    }


def run_part(part: str, params: dict) -> dict:
    if part == "claims":
        return record(part, params, claims_inbox, params.get("received_to"))
    if part == "allocation":
        return record(part, params, allocation.run_allocation, params["as_of"])
    if part == "schemes":
        return record(part, params, schemes.run_schemes, params["quarter"])
    if part == "scenarios":
        from agent import scenarios  # imports this module, so loaded here

        return record(
            part, params, scenarios.run_all, params.get("model_available", True)
        )
    raise ValueError(f"Unknown part {part}")


# --- saved runs -----------------------------------------------------------------------------------------


def save(run: dict, run_id: str) -> Path:
    path = RUNS / run["record"]["part"] / f"{run_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(run, default=str, indent=1, ensure_ascii=False))
    return path


def list_runs() -> list[dict]:
    """Every saved run's record (not its results), newest first per part."""
    out = []
    for p in sorted(RUNS.glob("*/*.json"), reverse=True):
        rec = json.loads(p.read_text())["record"]
        out.append({"run_id": p.stem, **rec})
    return out


def load_run(part: str, run_id: str = "latest") -> dict | None:
    if part not in PARTS:
        return None
    files = sorted((RUNS / part).glob("*.json"))
    if run_id == "latest":
        path = files[-1] if files else None
    else:
        path = RUNS / part / f"{run_id}.json"
        path = path if path in files else None  # only names that exist: no path tricks
    return {"run_id": path.stem, **json.loads(path.read_text())} if path else None
