"""Tools read the data pack. Exact facts come from here, never from the model.

Each lookup is a plain function over the cleaned tables (agent/data.py) and returns the ids of the rows it
used (invoice_no, claim_no) so every number on screen has its evidence.
"""

import pandas as pd
from langchain_core.tools import tool

from agent.data import tables


def _code(s: str) -> str:
    return (s or "").strip().upper()


def _plain(row: pd.Series) -> dict:
    """Row → dict with dates as datetime.date and blanks as None, so results compare and serialise cleanly."""
    out = {}
    for k, v in row.items():
        if isinstance(v, pd.Timestamp):
            v = v.date()
        elif v is pd.NaT or (isinstance(v, float) and pd.isna(v)):
            v = None
        elif hasattr(v, "item"):  # numpy scalar
            v = v.item()
        out[k] = v
    return out


def batch_record(batch_no: str) -> dict:
    t = tables()
    hit = t["batch"][t["batch"].batch_no == _code(batch_no)]
    if hit.empty:
        return {
            "found": False,
            "batch_no": batch_no,
            "reason": "No such batch in the batch master",
        }
    row = hit.iloc[0]
    sku = t["sku"][t["sku"].sku_code == row.sku_code]
    return {
        "found": True,
        **(_plain(sku.iloc[0]) if not sku.empty else {}),
        **_plain(row),
    }


def stockist_record(stockist_code: str) -> dict:
    t = tables()
    hit = t["stockist"][t["stockist"].stockist_code == _code(stockist_code)]
    if hit.empty:
        return {"found": False, "stockist_code": stockist_code}
    return {"found": True, **_plain(hit.iloc[0])}


def supplied_packs(stockist_code: str, batch_no: str) -> dict:
    """Packs of a batch invoiced to a stockist, paid plus free (§5.5)."""
    s = tables()["sales"]
    rows = s[
        (s.stockist_code == _code(stockist_code)) & (s.batch_no == _code(batch_no))
    ]
    invoiced, free = int(rows.invoiced_qty.sum()), int(rows.free_qty.sum())
    return {
        "invoiced": invoiced,
        "free": free,
        "supplied": invoiced + free,
        "invoices": sorted(rows.invoice_no.unique()),
    }


def claim_history(
    stockist_code: str, batch_no: str, before=None, exclude: str = ""
) -> list[dict]:
    """Claims on this stockist and batch, oldest first; only those dated on/before `before` if given."""
    c = tables()["claims"]
    rows = c[
        (c.stockist_code == _code(stockist_code))
        & (c.batch_no == _code(batch_no))
        & (c.claim_no != _code(exclude))
    ]
    if before is not None:
        rows = rows[rows.claim_date <= pd.Timestamp(before)]
    cols = [
        "claim_no",
        "claim_date",
        "qty_claimed",
        "claim_type",
        "status",
        "credit_note_no",
    ]
    return [
        _plain(r)
        for _, r in rows.sort_values(["claim_date", "claim_no"])[cols].iterrows()
    ]


def invoice_record(invoice_no: str) -> dict:
    s = tables()["sales"]
    rows = s[s.invoice_no == _code(invoice_no)]
    if rows.empty:
        return {"found": False, "invoice_no": invoice_no}
    first = rows.iloc[0]
    return {
        "found": True,
        "invoice_no": first.invoice_no,
        "invoice_date": first.invoice_date.date(),
        "stockist_code": first.stockist_code,
        "cnf_code": first.cnf_code,
        "batches": sorted(b for b in rows.batch_no.unique() if b),
    }


def claim_status(claim_no: str) -> dict:
    c = tables()["claims"]
    hit = c[c.claim_no == _code(claim_no)]
    if hit.empty:
        return {"found": False, "claim_no": claim_no}
    cols = [
        "claim_no",
        "claim_date",
        "status",
        "credit_note_no",
        "credit_note_date",
        "credit_value_inr",
        "remarks",
    ]
    return {"found": True, **_plain(hit.iloc[0][cols])}


@tool
def lookup_batch(batch_no: str) -> dict:
    """Look up one batch in the batch master. Returns the SKU, product, manufacturing date,
    expiry date and price to stockist, or found=False if the batch does not exist.
    Use it whenever a question mentions a batch number."""
    return batch_record(batch_no)


TOOLS = [lookup_batch]
