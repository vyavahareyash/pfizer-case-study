"""FastAPI entrypoint. Vercel finds the FastAPI instance named `app` in app.py.

Run locally:   uvicorn app:app --reload        then open http://127.0.0.1:8000
On Vercel:     the files in public/ are served from the CDN; /api/* reaches this app.
"""

import os
from datetime import date
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from agent import tools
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
    return run_claim(body.model_dump())


class EmailIn(BaseModel):
    received_date: date
    stockist_code: str = ""  # from the mailbox rule; blank when unknown
    subject: str = ""
    body: str = Field(min_length=1, max_length=20_000)


@app.post("/api/email")
def email(body: EmailIn):
    """Read one claim email and check each claim line, or answer a status query, or hand it to a person."""
    return run_email(body.model_dump())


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
    return run_allocation(body.as_of)


@app.get("/api/schemes/quarters")
def scheme_quarters():
    """Quarters with scheme orders and 3 months of purchase history before them."""
    return tools.scheme_quarters()


class SchemesIn(BaseModel):
    quarter: str = Field(pattern=r"^FY\d{2}Q[1-4]$")


@app.post("/api/schemes")
def schemes(body: SchemesIn):
    """Part C: quarter-end scheme review (replay): every scheme order line checked, grouped by stockist."""
    return run_schemes(body.quarter)


@app.get("/")
def index():
    return FileResponse(ROOT / "public" / "index.html")


# On Vercel the public/ folder is served by the platform, and Vercel's docs say not to
# mount it. On your laptop nothing serves it, so mount it only when not on Vercel.
if not os.getenv("VERCEL"):
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=ROOT / "public"), name="public")
