"""Cleaned tables, loaded once per process. Same cleaning rules as the EDA (ADR 0002)."""

from eda.common import _cached

# shortcut: reuses eda/common.py in place instead of moving it, so notebooks keep working; move it if eda/ is ever dropped from the deploy.


def tables() -> dict:
    """sku, batch, stockist, sales, claims, snapshot, emails. Shared, read-only: do not mutate."""
    return _cached()[0]
