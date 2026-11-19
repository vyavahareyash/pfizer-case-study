"""Shared loading and cleaning for the EDA notebooks.

Every notebook calls load_clean() so they all see the same data. Each cleaning rule is
logged (file, issue, rows affected) so 00_data_quality.ipynb can show what changed and why.
"""

from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
OUTPUTS = Path(__file__).resolve().parent / "outputs"

# The exports mix three date styles; day-month order is confirmed in 00_data_quality.
DATE_FORMATS = ["%d-%m-%Y", "%Y-%m-%d", "%d-%b-%Y"]
NO_SCHEME = {"", "NA", "-"}


def load_raw(name: str) -> pd.DataFrame:
    """Read a CSV exactly as exported: every value as text, blanks kept as ''."""
    return pd.read_csv(DATA / f"{name}.csv", dtype=str, keep_default_na=False)


def parse_dates(s: pd.Series) -> pd.Series:
    """Parse each value with the first format that fits. Anything else becomes NaT."""
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        missing = out.isna()
        out[missing] = pd.to_datetime(
            s[missing].str.strip(), format=fmt, errors="coerce"
        )
    return out


def to_number(s: pd.Series) -> pd.Series:
    """'3,936.80' -> 3936.8; blank -> NaN."""
    return pd.to_numeric(
        s.str.replace(",", "").str.strip().replace("", None), errors="coerce"
    )


def norm_code(s: pd.Series) -> pd.Series:
    """Codes are compared trimmed and upper-case ('stk0061 ' == 'STK0061')."""
    return s.str.strip().str.upper()


def fy_quarter(d: pd.Series) -> pd.Series:
    """Indian financial year quarter: Apr-Jun 2024 -> 'FY25Q1', Jan-Mar 2025 -> 'FY25Q4'."""
    fy = d.dt.year + (d.dt.month >= 4)
    q = ((d.dt.month - 4) % 12) // 3 + 1
    return (
        "FY"
        + (fy % 100).astype("Int64").astype(str).str.zfill(2)
        + "Q"
        + q.astype("Int64").astype(str)
    )


def inr(x: float) -> str:
    """Format rupees the way the QBR does: crore above 1 cr, lakh above 1 lakh."""
    if abs(x) >= 1e7:
        return f"₹{x / 1e7:,.2f} cr"
    if abs(x) >= 1e5:
        return f"₹{x / 1e5:,.2f} lakh"
    return f"₹{x:,.0f}"


class _Log:
    """Collects one row per cleaning rule applied."""

    def __init__(self):
        self.rows = []

    def add(self, file: str, issue: str, rows: int, rule: str):
        self.rows.append(
            {"file": file, "issue": issue, "rows_affected": int(rows), "rule": rule}
        )


def _codes(df, cols, file, log):
    for c in cols:
        changed = (df[c] != norm_code(df[c])).sum()
        if changed:
            log.add(
                file, f"{c}: lower-case or padded codes", changed, "trim + upper-case"
            )
        df[c] = norm_code(df[c])


def _dates(df, cols, file, log):
    for c in cols:
        raw = df[c]
        df[c] = parse_dates(raw)
        non_std = (~raw.str.match(r"^\d{2}-\d{2}-\d{4}$") & (raw != "")).sum()
        if non_std:
            log.add(
                file,
                f"{c}: mixed date formats",
                non_std,
                "parse dd-mm-yyyy, yyyy-mm-dd, dd-Mon-yyyy",
            )
        bad = (df[c].isna() & (raw.str.strip() != "")).sum()
        if bad:
            log.add(file, f"{c}: unparseable dates", bad, "left as NaT")


def _numbers(df, cols, file, log):
    for c in cols:
        commas = df[c].str.contains(",").sum()
        if commas:
            log.add(
                file,
                f"{c}: numbers stored with commas",
                commas,
                "remove commas, convert to number",
            )
        df[c] = to_number(df[c])


def _dedupe(df, file, log):
    # Compare after normalising, so rows that differ only in formatting count as repeats.
    dups = df.duplicated()
    if dups.any():
        log.add(
            file,
            "exact repeated rows (after normalising)",
            dups.sum(),
            "drop repeats, keep first",
        )
    return df[~dups].reset_index(drop=True)


def clean_all() -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Return (cleaned tables, cleaning log)."""
    log = _Log()
    t = {}

    sku = load_raw("sku_master")
    _codes(sku, ["sku_code"], "sku_master", log)
    _numbers(sku, ["shelf_life_months", "pts_inr", "mrp_inr"], "sku_master", log)
    t["sku"] = sku

    batch = load_raw("batch_master")
    _codes(batch, ["batch_no", "sku_code"], "batch_master", log)
    _dates(batch, ["mfg_date", "expiry_date"], "batch_master", log)
    _numbers(batch, ["batch_qty_packs"], "batch_master", log)
    t["batch"] = batch

    stockist = load_raw("stockist_master")
    _codes(stockist, ["stockist_code", "cnf_code"], "stockist_master", log)
    _dates(stockist, ["appointed_on"], "stockist_master", log)
    t["stockist"] = stockist

    sales = load_raw("primary_sales")
    _codes(
        sales,
        ["invoice_no", "cnf_code", "stockist_code", "sku_code", "batch_no"],
        "primary_sales",
        log,
    )
    _dates(sales, ["invoice_date"], "primary_sales", log)
    split = (sales["ordered_qty"].str.strip() == "").sum()
    log.add(
        "primary_sales",
        "ordered_qty blank on split-batch continuation rows",
        split,
        "set to 0 so ordered qty is counted once per order line",
    )
    sales["ordered_qty"] = sales["ordered_qty"].replace("", "0")
    _numbers(
        sales,
        ["ordered_qty", "invoiced_qty", "free_qty", "pts_inr", "net_value_inr"],
        "primary_sales",
        log,
    )
    no_scheme = sales["scheme_code"].str.strip().isin(NO_SCHEME)
    log.add(
        "primary_sales",
        "scheme_code 'no scheme' written as '', 'NA' or '-'",
        (no_scheme & (sales["scheme_code"] != "")).sum(),
        "set to blank",
    )
    sales["scheme_code"] = sales["scheme_code"].str.strip().where(~no_scheme, "")
    sales["not_supplied"] = sales["batch_no"] == ""
    sales = _dedupe(sales, "primary_sales", log)
    sales["fy_quarter"] = fy_quarter(sales["invoice_date"])
    # A split line's continuation rows follow its first row (the one with ordered_qty), so a running
    # count of first rows numbers each order line.
    sales["order_line"] = (sales["ordered_qty"] > 0).cumsum()
    t["sales"] = sales

    claims = load_raw("expiry_claims")
    _codes(
        claims,
        [
            "claim_no",
            "stockist_code",
            "cnf_code",
            "sku_code",
            "batch_no",
            "original_invoice_ref",
            "credit_note_no",
        ],
        "expiry_claims",
        log,
    )
    dashed = claims["sku_code"].str.match(r"^PFL-\d{4}$").sum()
    log.add(
        "expiry_claims", "sku_code written as PFL-1301", dashed, "remove the hyphen"
    )
    claims["sku_code"] = claims["sku_code"].str.replace(r"^PFL-", "PFL", regex=True)
    inv_dash = claims["original_invoice_ref"].str.startswith("INV-").sum()
    log.add(
        "expiry_claims", "invoice ref written as INV-E01/...", inv_dash, "INV- -> INV/"
    )
    claims["original_invoice_ref"] = claims["original_invoice_ref"].str.replace(
        r"^INV-", "INV/", regex=True
    )
    _dates(
        claims,
        ["claim_date", "expiry_date_as_claimed", "credit_note_date"],
        "expiry_claims",
        log,
    )
    _numbers(
        claims,
        ["qty_claimed", "claim_value_inr", "credit_value_inr"],
        "expiry_claims",
        log,
    )
    log.add(
        "expiry_claims",
        "claim_value_inr blank",
        claims["claim_value_inr"].isna().sum(),
        "left blank (not imputed); value from qty x PTS where needed",
    )
    claims = _dedupe(claims, "expiry_claims", log)
    claims["fy_quarter"] = fy_quarter(claims["claim_date"])
    # Policy values claims at PTS (D02 p.4) and PTS never changes in this data, so a blank value is
    # qty x PTS. This is the value that reproduces the QBR claim totals (notebook 01).
    pts = sku.set_index("sku_code")["pts_inr"]
    claims["value_computed"] = claims["claim_value_inr"].isna()
    claims["claim_value"] = claims["claim_value_inr"].fillna(
        claims["qty_claimed"] * claims["sku_code"].map(pts)
    )
    t["claims"] = claims

    snap = load_raw("cnf_stock_snapshot")
    _codes(snap, ["cnf_code", "sku_code", "batch_no"], "cnf_stock_snapshot", log)
    nohyphen = snap["cnf_code"].str.match(r"^CF[NEWS]\d{2}$").sum()
    log.add(
        "cnf_stock_snapshot", "cnf_code written as CFE01", nohyphen, "CFE01 -> CF-E01"
    )
    snap["cnf_code"] = snap["cnf_code"].str.replace(
        r"^CF([NEWS]\d{2})$", r"CF-\1", regex=True
    )
    _dates(snap, ["snapshot_date", "expiry_date"], "cnf_stock_snapshot", log)
    _numbers(
        snap,
        ["qty_on_hand_packs", "avg_monthly_outward_packs"],
        "cnf_stock_snapshot",
        log,
    )
    snap["stock_out"] = snap["batch_no"] == ""
    t["snapshot"] = _dedupe(snap, "cnf_stock_snapshot", log)

    emails = load_raw("claim_emails")
    _codes(emails, ["stockist_code_by_mailbox_rule"], "claim_emails", log)
    _dates(emails, ["received_date"], "claim_emails", log)
    t["emails"] = emails

    return t, pd.DataFrame(log.rows)


@lru_cache(maxsize=1)
def _cached():
    return clean_all()


def load_clean() -> dict[str, pd.DataFrame]:
    """Cleaned tables: sku, batch, stockist, sales, claims, snapshot, emails."""
    return {k: v.copy() for k, v in _cached()[0].items()}


def cleaning_log() -> pd.DataFrame:
    return _cached()[1].copy()


def save_findings(notebook: str, rows: list[dict]) -> pd.DataFrame:
    """Write a notebook's findings table to outputs/findings_<notebook>.csv and return it.

    Columns: question_id, finding, inr_per_year, method, evidence, owner, status.
    """
    OUTPUTS.mkdir(exist_ok=True)
    df = pd.DataFrame(
        rows,
        columns=[
            "question_id",
            "finding",
            "inr_per_year",
            "method",
            "evidence",
            "owner",
            "status",
        ],
    )
    df.to_csv(OUTPUTS / f"findings_{notebook}.csv", index=False)
    return df
