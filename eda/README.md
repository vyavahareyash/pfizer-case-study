# EDA

Exploratory data analysis for Project Sankalp. The questions live in [EDA_QUESTIONS.md](EDA_QUESTIONS.md);
the notebooks answer them.

## Layout

| # | Notebook | Questions | Depends on |
|---|---|---|---|
| 00 | `00_data_quality.ipynb`: raw problems, cleaning rules, coverage limits | T-01…T-11 | none |
| 01 | `01_baseline_scorecard.ipynb`: rebuild the QBR | B-01…B-04 | 00 |
| 02 | `02_schemes_and_expiry.ipynb`: scheme loading → expiry | S-01…S-08 | 00 |
| 03 | `03_dispatch_rsl_fefo.ipynb`: RSL, FEFO, Hooghly | D-01…D-06 | 00 |
| 04 | `04_allocation_fill_rate.ipynb`: allocation, fill rate, lost sales | A-01, A-02, A-04…A-07, F-02 | 00 |
| 05 | `05_claim_integrity.ipynb`: duplicates, windows, quantities | C-01…C-11, N-01 | 00 |
| 06 | `06_claim_emails.ipynb`: email parsing, check-set candidates | E-01…E-04 | 05 |
| 07 | `07_synthesis_ranking.ipynb`: attribution, ranked problems, ADR 0001 verdict | A-03, F-01, F-03 | 01–06 |
| 08 | `08_recoverable_value.ipynb`: ₹ per year each pilot part can recover (low–high) | Reader's Guide §05 | 00 |

Order of work: 00 → 01 → checkpoint (do we match the QBR?) → 05 → 02 → 03 → 04 → 06 → 07 → 08.
**Status:** all nine notebooks done and run in sequence; results recorded in `case_details/FACT_BOOK.md`
(F-010–F-048, H-001–H-008, Q-005–Q-013). Ranked problems in notebook 07; recoverable value in notebook 08.

## Shared code

- `common.py`: `load_clean()` returns the cleaned tables (`sku`, `batch`, `stockist`, `sales`, `claims`,
  `snapshot`, `emails`); `cleaning_log()` lists every rule applied; helpers `fy_quarter`, `inr`,
  `save_findings`. Tested in `tests/test_eda_common.py`.
- `outputs/findings_XX.csv`: each notebook's findings table, read by notebook 07.

## Notebook conventions

1. Header cell: purpose, question IDs, inputs, "run top to bottom".
2. Per question: markdown (question, source such as *D04 p.2*, what would confirm or refute it) → short
   commented code → output → a few raw rows behind the number.
3. **Every number comes from a code output.** Markdown interprets and never introduces a number that is not
   printed above it.
4. Last cell: findings table via `save_findings()` (question_id, finding, inr_per_year, method, evidence,
   owner, status).
5. Money at PTS, shown in lakh / crore; Indian financial-year quarters (Q1 = Apr–Jun).
6. After each notebook, record what it verified in `case_details/FACT_BOOK.md`: facts as F-rows,
   belief tests as H-row status updates, data limits and client questions as Q-rows. Each row cites the
   notebook and section; only numbers printed in the notebook go in.
7. Committed with outputs, after Restart & Run All. Headless check:
   `uv run jupyter nbconvert --to notebook --execute --inplace eda/<notebook>.ipynb`
