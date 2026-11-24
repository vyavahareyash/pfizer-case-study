"""Tools read the data pack. Exact facts come from here, never from the model.

Each lookup is a plain function over the cleaned tables (agent/data.py) and returns the ids of the rows it
used (invoice_no, claim_no) so every number on screen has its evidence.
"""

import pandas as pd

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
    per_invoice = (
        rows.groupby(["invoice_no", "invoice_date"], as_index=False)[
            ["invoiced_qty", "free_qty"]
        ]
        .sum()
        .sort_values("invoice_date")
    )
    return {
        "invoiced": invoiced,
        "free": free,
        "supplied": invoiced + free,
        "invoices": [_plain(r) for _, r in per_invoice.iterrows()],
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


# ---------------------------------------------------------------------------------------------------------
# Part B: C&F stock (cnf_stock_snapshot.csv). Quantities are summed per batch; outward is per C&F x SKU and
# repeats on every batch row, so it is taken once (nb03 D-04, nb07 A-03).


def snapshot_dates() -> list:
    return sorted(d.date() for d in tables()["snapshot"].snapshot_date.unique())


def cnf_stock(as_of) -> dict:
    """Stock at every C&F on one snapshot date: per C&F x SKU (qty, outward) and per batch on hand."""
    snap = tables()["snapshot"]
    s = snap[snap.snapshot_date == pd.Timestamp(as_of)]
    if s.empty:
        return {"found": False, "as_of": as_of}
    pairs = s.groupby(["cnf_code", "sku_code"], as_index=False).agg(
        cnf_city=("cnf_city", "first"),
        qty=("qty_on_hand_packs", "sum"),
        outward=("avg_monthly_outward_packs", "first"),
    )
    on_hand = s[~s.stock_out]
    batches = (
        on_hand.groupby(["cnf_code", "batch_no"], as_index=False)
        .agg(
            sku_code=("sku_code", "first"),
            expiry_date=("expiry_date", "first"),
            qty=("qty_on_hand_packs", "sum"),
        )
        .astype({"qty": int})
    )
    return {
        "found": True,
        "as_of": pd.Timestamp(as_of).date(),
        "pairs": [_plain(r) for _, r in pairs.astype({"qty": int}).iterrows()],
        "batches": [_plain(r) for _, r in batches.iterrows()],
    }


def batch_qty_history(as_of, n: int) -> dict:
    """Qty per (C&F, batch) on the last n snapshot dates up to as_of: {"dates": [...], "rows": [...]}."""
    dates = [d for d in snapshot_dates() if d <= pd.Timestamp(as_of).date()][-n:]
    snap = tables()["snapshot"]
    s = snap[snap.snapshot_date.isin(pd.to_datetime(dates)) & ~snap.stock_out]
    q = s.pivot_table(
        index=["cnf_code", "batch_no"],
        columns="snapshot_date",
        values="qty_on_hand_packs",
        aggfunc="sum",
    )
    rows = [
        {"cnf_code": c, "batch_no": b, "qtys": [_num(v) for v in r.tolist()]}
        for (c, b), r in q.iterrows()
    ]
    return {"dates": dates, "rows": rows}


def _num(v):
    return None if pd.isna(v) else int(v)


def fefo_breach(as_of) -> dict:
    """Share of packs each C&F dispatched in the month before as_of while an older batch of the same SKU stayed
    on hand from the start to the end of the month (nb03 D-03). Needs the previous snapshot."""
    dates = [d for d in snapshot_dates() if d <= pd.Timestamp(as_of).date()][-2:]
    if (
        len(dates) < 2 or (dates[1] - dates[0]).days > 31
    ):  # before Mar 2026 snapshots are quarterly
        return {
            "found": False,
            "as_of": as_of,
            "note": "Needs the previous month's snapshot",
        }
    start, end = (pd.Timestamp(d) for d in dates)
    t = tables()
    snap, sales, batch = t["snapshot"], t["sales"], t["batch"]
    inv = (
        snap[snap.snapshot_date.isin([start, end]) & ~snap.stock_out]
        .groupby(["snapshot_date", "cnf_code", "batch_no"], as_index=False)
        .agg(sku_code=("sku_code", "first"), expiry=("expiry_date", "first"))
    )
    stayed = inv[inv.snapshot_date == start].merge(
        inv[inv.snapshot_date == end], on=["cnf_code", "batch_no", "sku_code"]
    )
    oldest = stayed.groupby(["cnf_code", "sku_code"]).expiry_x.min().rename("oldest")
    lines = sales[
        ~sales.not_supplied & (sales.invoice_date > start) & (sales.invoice_date <= end)
    ].copy()
    lines["packs"] = lines.invoiced_qty + lines.free_qty
    lines["expiry"] = lines.batch_no.map(batch.set_index("batch_no").expiry_date)
    m = lines.join(oldest, on=["cnf_code", "sku_code"])
    m["breach"] = m.expiry > m.oldest
    per = m.groupby("cnf_code").apply(
        lambda d: round(d[d.breach].packs.sum() / d.packs.sum() * 100, 1),
        include_groups=False,
    )
    return {
        "found": True,
        "from": start.date(),
        "to": end.date(),
        "breach_pct": {k: float(v) for k, v in per.items()},
    }


def pts(sku_code: str) -> float | None:
    hit = tables()["sku"].set_index("sku_code").pts_inr.get(_code(sku_code))
    return None if hit is None or pd.isna(hit) else float(hit)
