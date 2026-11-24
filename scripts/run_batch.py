#!/usr/bin/env python3
"""The scheduled job: run one part (or all) and save the result with its run record under runs/<part>/.

In production this runs on a schedule (claims daily at 07:00, allocation on each monthly snapshot, schemes at
quarter-end). For the pilot the saved runs are committed so the screens open instantly.

    uv run python scripts/run_batch.py --part all
    uv run python scripts/run_batch.py --part allocation --as-of 2026-08-31
    uv run python scripts/run_batch.py --part schemes --quarter FY27Q1
"""

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import runs, tools


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--part",
        choices=["claims", "allocation", "schemes", "scenarios", "all"],
        default="all",
    )
    ap.add_argument(
        "--received-to",
        type=date.fromisoformat,
        help="claims: last email date (default: all)",
    )
    ap.add_argument(
        "--as-of",
        type=date.fromisoformat,
        help="allocation: snapshot date (default: latest)",
    )
    ap.add_argument("--quarter", help="schemes: e.g. FY27Q2 (default: latest)")
    a = ap.parse_args()

    jobs = {
        "claims": {"received_to": a.received_to},
        "allocation": {"as_of": a.as_of or tools.snapshot_dates()[-1]},
        "schemes": {"quarter": a.quarter or tools.scheme_quarters()[-1]},
        "scenarios": {},
    }
    for part in jobs if a.part == "all" else [a.part]:
        params = jobs[part]
        run = runs.run_part(part, params)
        if part == "claims":
            run_id = str(run["result"]["summary"]["received_to"])
        elif part == "scenarios":
            run_id = run["record"]["generated_at"][:10]  # the day the check set was run
            print(f"           score: {run['result']['score']}")
        else:
            run_id = str(params.get("as_of") or params.get("quarter"))
        path = runs.save(run, run_id)
        rec = run["record"]
        cost = rec["tokens_and_cost"]
        print(
            f"{part:<10} {run_id:<12} {rec['seconds']:>6}s  {rec['model_calls']:>4} model calls  "
            f"{cost['input_tokens'] + cost['output_tokens']:>7} tokens  ${cost['usd']}  -> {path.relative_to(runs.ROOT)}"
        )


if __name__ == "__main__":
    main()
