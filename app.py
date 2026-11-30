"""FastAPI entrypoint. Vercel finds the FastAPI instance named `app` in app.py.

Run locally:   uvicorn app:app --reload        then open http://127.0.0.1:8000
On Vercel:     the files in public/ are served from the CDN; /api/* reaches this app.
"""

import os
from datetime import date
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

import config
from agent import runs, scenarios, tools
from agent.allocation import run_allocation
from agent.data import tables
from agent.graph import run_claim, run_email
from agent.schemes import run_schemes

app = FastAPI(title="Project Sankalp pilot")
ROOT = Path(__file__).resolve().parent


class ClaimIn(BaseModel):
    claim_no: str = ""
    claim_date: date
    stockist_code: str = Field(min_length=1)
    batch_no: str = Field(min_length=1)
    qty: int = Field(gt=0)
    claim_type: str
    invoice_ref: str = ""
    expiry_claimed: date | None = None


@app.get("/api/health")
def health():
    """Quick check that the deployment is alive and the key is configured."""
    return {"ok": True, "model_key_set": bool(os.getenv("OPENROUTER_API_KEY"))}


@app.post("/api/claim")
def claim(body: ClaimIn):
    """Check one claim line: verdict, explanation and each check's result. Works without a model key."""
    return _live("claims", {"claim": body.batch_no}, run_claim, body.model_dump())


class EmailIn(BaseModel):
    received_date: date
    stockist_code: str = ""  # from the mailbox rule; blank when unknown
    subject: str = ""
    body: str = Field(min_length=1, max_length=20_000)


@app.post("/api/email")
def email(body: EmailIn):
    """Read one claim email and check each claim line, or answer a status query, or hand it to a person."""
    return _live(
        "claims", {"email_received": body.received_date}, run_email, body.model_dump()
    )


@app.get("/api/emails")
def emails():
    """The claim inbox from the data pack (claim_emails.csv), newest first, for the claims team's screen."""
    e = tables()["emails"].sort_values(["received_date", "email_id"], ascending=False)
    return [
        {
            "email_id": r.email_id,
            "received_date": r.received_date.date(),
            "from_name": r.from_name,
            "stockist_code": r.stockist_code_by_mailbox_rule,
            "subject": r.subject,
            "body": r.body,
        }
        for r in e.itertuples()
    ]


@app.get("/api/allocation/dates")
def allocation_dates():
    """Snapshot dates that can be reviewed (monthly from Mar 2026, quarterly before)."""
    return tools.snapshot_dates()


class AllocationIn(BaseModel):
    as_of: date


@app.post("/api/allocation")
def allocation(body: AllocationIn):
    """Part B: allocation review for one snapshot date: moves, SKUs with no source, stranded batches."""
    return _live("allocation", {"as_of": body.as_of}, run_allocation, body.as_of)


@app.get("/api/schemes/quarters")
def scheme_quarters():
    """Quarters with scheme orders and 3 months of purchase history before them."""
    return tools.scheme_quarters()


class SchemesIn(BaseModel):
    quarter: str = Field(pattern=r"^FY\d{2}Q[1-4]$")


@app.post("/api/schemes")
def schemes(body: SchemesIn):
    """Part C: quarter-end scheme review (replay): every scheme order line checked, grouped by stockist."""
    return _live("schemes", {"quarter": body.quarter}, run_schemes, body.quarter)


def _live(part: str, params: dict, fn, *args) -> dict:
    """Run now and attach the run record (model, prompt versions, tokens, cost, seconds) to the result."""
    r = runs.record(part, params, fn, *args)
    return {**r["result"], "record": r["record"]}


@app.get("/api/runs")
def list_runs():
    """Every saved scheduled run's record, newest first per part (results not included)."""
    return runs.list_runs()


@app.get("/api/runs/{part}/{run_id}")
def get_run(part: str, run_id: str = "latest"):
    """One saved run with its results; run_id 'latest' for the newest. Unknown part or run → 404."""
    run = runs.load_run(part, run_id)
    if run is None:
        return JSONResponse({"error": f"No saved run {part}/{run_id}"}, status_code=404)
    return run


@app.get("/api/prompts")
def prompts():
    """Every prompt the model sees, with the version stamp the run records carry."""
    out = {}
    for spec in runs.PARTS.values():
        for name, text in spec["prompts"].items():
            out[name] = {"version": runs._short_hash(text.encode()), "text": text}
    return out


@app.get("/api/policy")
def policy():
    """The policy words behind each check (config.POLICY_QUOTES), copied word for word from the PDFs."""
    return {
        check: [
            {
                "doc": d,
                "doc_title": config.POLICY_DOCS[d],
                "page": p,
                "section": s,
                "quote": q,
            }
            for d, p, s, q in quotes
        ]
        for check, quotes in config.POLICY_QUOTES.items()
    }


@app.get("/api/system")
def system():
    """How it is built, for the landing page: each graph's steps (code or model), data files, check-set score."""
    from agent.allocation import allocation_graph
    from agent.graph import email_graph, graph
    from agent.schemes import scheme_graph

    model_nodes = {"explain", "extract_claim"}
    graphs = []
    for name, part, g in [
        ("email_graph", "A", email_graph),
        ("claims_graph", "A", graph),
        ("allocation_graph", "B", allocation_graph),
        ("scheme_graph", "C", scheme_graph),
    ]:
        nodes = [n for n in g.get_graph().nodes if not n.startswith("__")]
        graphs.append(
            {
                "name": name,
                "part": part,
                "image": f"/graphs/{name}.png",
                "nodes": [
                    {"id": n, "kind": "model" if n in model_nodes else "code"}
                    for n in nodes
                ],
            }
        )
    lab = runs.load_run("scenarios")
    return {
        "graphs": graphs,
        "data_files": runs._data_files(runs.PARTS["scenarios"]["data"]),
        "check_set": lab["result"]["score"] | {"run_id": lab["run_id"]}
        if lab
        else None,
        "runs": runs.list_runs(),
    }


@app.get("/api/scenarios")
def list_scenarios():
    """The scenario catalog = the check set: input, expected result, why, and who agreed it."""
    return [
        {k: v for k, v in r.items() if k != "agreed_by" or v}
        for r in scenarios.catalog()
    ]


@app.post("/api/scenarios/{scenario_id}/run")
def run_scenario(scenario_id: str):
    """Run one scenario through the real product code: expected vs actual, the output and its run record."""
    out = scenarios.run_scenario(
        scenario_id, model_available=bool(os.getenv("OPENROUTER_API_KEY"))
    )
    if "error" in out:
        return JSONResponse(out, status_code=404)
    return out


@app.get("/")
def index():
    return FileResponse(ROOT / "public" / "index.html")


# On Vercel the public/ folder is served by the platform, and Vercel's docs say not to
# mount it. On your laptop nothing serves it, so mount it only when not on Vercel.
if not os.getenv("VERCEL"):
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=ROOT / "public"), name="public")
