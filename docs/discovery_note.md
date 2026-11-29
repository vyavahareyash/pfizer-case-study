# Project Sankalp · Discovery Note

**Version 2.0 · 26 Nov 2026** · Deliverable 1 · For Rohan Mehta (CFO) and the Sankalp SteerCo.
Markdown copy of [submission/discovery_note_submission.html](../submission/discovery_note_submission.html) (PDF:
[submission/discovery_note_submission.pdf](../submission/discovery_note_submission.pdf)); the submission files are
the source of truth.

## Short and long at the same time, and the forecast is not why

Claims rose from 0.33% to 3.05% of primary (FY25 H1 → FY27 H1) and the fill rate fell. Both are real, but the
money is lost to quarter-end schemes, a frozen allocation split, an unchecked warehouse system and unchecked claims.

## 1. Ranked problems

₹ at PTS per year, FY26Q3–FY27Q2, unless one-off. Ranked by ₹. Kinds of money differ, so the figures are never
added. Evidence gives the data file and rows, or the document and page. D01–D06 are the client documents, VN the
voice notes, and nb00–nb08 the analysis notebooks in `eda/`.

| # | Problem | ₹ a year | Evidence | Owner |
|---|---|---|---|---|
| 1 | **The North runs out while its orders grow.** Lucknow's share of orders rose from 15.3% to 20.7% (FY25 → FY27 H1). On 30 Sep 2026 it had 0.24 months of cover and 23 of 36 SKUs at zero. | **12.68 cr** revenue at risk: regular orders not supplied | primary_sales: order lines by C&F, FY25–FY27Q2 · cnf_stock_snapshot: 30 Sep 2026, CF-N02 · D05 p.4 (20 of 36 out in July) · D04 p.1 (split set in FY25, never reviewed) · nb04 | Vaishali Kapoor, Kavita Rao |
| 2 | **Scheme stock comes back as expiry claims.** Claimed at 7.47% of packs vs 1.16% without a scheme, a median 13 months later. This is 88.4% of claim value. | **4.83 cr** credit notes | primary_sales: 12,610 scheme lines × expiry_claims × batch_master: 9,994 stockist-batch pairs with closed windows · D04 p.1 · VN AUD-20261003 · nb02, nb07 | Arjun Sethi, Rohan Mehta |
| 3 | **Stock sits in the wrong place.** Hooghly holds more than 2 months of 18 of the 23 SKUs the North lacks. National cover is 1.9 months. | **1.47 cr** one-off, stock above norm | cnf_stock_snapshot: 30 Sep 2026, CF-E01 vs CF-N01/N02 · D03 p.3 (2-month norm) · D04 p.2 (no direct transfer between C&Fs) · nb07 | Kavita Rao |
| 4 | **Free goods above the 3% cap** in every quarter from FY25Q3 to FY27Q1 (peak 4.95%). FY27Q2 fell to 2.82% only because scheme orders were 50.2% filled. | **68.26 lakh** trade spend | primary_sales: free_qty × PTS by quarter · D02 p.2 (3% cap, CFO approval) · D05 p.3–4 ("Approved, last time") · nb02 | Rohan Mehta |
| 5 | **Hooghly's new warehouse system breaks FEFO.** 63–81% of packs shipped past an older batch every month Apr–Sep 2026 (0% elsewhere). 14 batches unmoved Jul–Sep. | **22.56 lakh** one-off, stock at risk | cnf_stock_snapshot: Apr–Sep 2026, CF-E01 · D03 p.2 (FEFO rule), p.4 (scorecard FEFO "Yes") · VN AUD-20261014 · nb03 | Subhajit Banerjee |
| 6 | **Claims credited against policy.** 61 repeats were credited twice (e.g. CLM-2605-04488 repeats CLM-2603-01616). 64 were credited after the 90-day cut-off, rising each quarter. | **20.42 lakh** credit notes | expiry_claims: 4,503 claims, same stockist + batch + qty; claim date vs batch_master expiry · D02 p.3 (cut-off, qty ≤ supplied) · D05 p.2 · nb05 | Neha Bansal |

**Root causes**

- *Incentive and scheme design* (#2, #4). Field payout only at 100% of quarterly primary ("At 96%, it's zero",
  VN AUD-20261003). From FY25Q3, schemes went from 10 to 15 SKUs and last-ten-day billing rose from a fifth to a
  third of the quarter. Only 47% of scheme orders met the 1.5× minimum (D02 p.5). No rule outside the company
  limits it, and the maker must take back expired stock, so stockists bear no expiry risk (DPCO 2013 para 4;
  CBIC Circ. 92/11/2019; CDSCO WI/01/DCC-P-25).
- *A frozen allocation split* (#1, #3). C&F shares were set in FY25 and never reviewed (D04 p.1) while demand
  moved to six new UP stockists. Moving stock between C&Fs means a return to the central warehouse first: "two
  returns to CDC last year" (D04 p.2).
- *An unchecked system change* (#5). The new WMS picks by bin. The scorecard counts FEFO as "picks matching the
  WMS proposal" (D03 p.4), so it reports "Yes"; FEFO is CDSCO's standard (GDP cl. 9.12).
- *No check against history* (#6). Two people settle about 4,000 claim lines a year (D04 p.2).

**Can the numbers be trusted?** We rebuilt the QBR from raw rows for FY26Q1–FY27Q1. 7 of its 8 lines match in all
five quarters. Fill rate does not. The QBR shows 99.5% for FY26Q1, and raw packs invoiced ÷ ordered give 91.7%,
falling to 80.3% in FY27Q2. We quote our figure with its method (nb01).

**Limits.** 971 claims are on batches made before Oct 2023 and cannot be verified from the pack. There is no
forecast or allocation file, and no secondary sales (nb00).

## 2. Our view on the CFO's ask

> "I want an AI forecasting tool in place before the Q4 scheme cycle starts in January." Rohan Mehta, CFO · D01 p.5

A forecasting tool would recover at most **₹42.89 lakh a year**. That is the ordinary-expiry bucket, 7.9% of the
₹5.46 cr claim bill. It would recover none of the ₹12.68 cr revenue problem.

- **Expiry is scheme-driven.** 88.4% of claim value sits on scheme stock. No forecast stops end-of-quarter
  loading, which an incentive drives.
- **The shortage is about place, not quantity.** National cover is 1.9 months. "The forecast is national. The
  allocation sheet splits it." (D04 p.3)
- **Its benefit can't be measured.** No forecast data is in the pack. The MAPE "around 14" is self-reported
  (VN AUD-20261013), and the vendor's 30% is a sales claim (D05 p.5).

Where the claim rupee goes: every NE/expiry claim of the last four quarters, ₹5.46 cr, in exactly one bucket (nb07).

| Bucket | Share | ₹ |
|---|---|---|
| Scheme stock | 88.4% | 4.83 cr |
| Ordinary expiry: what a forecast can touch | 7.9% | 42.89 lakh |
| Should not have been paid | 3.4% | 18.60 lakh |
| Short shelf life at dispatch | 0.4% | 2.04 lakh |

What recovers the money: weekly action on schemes, allocation and claims, using data Pfizer already has. Exact
rules decide what to flag, and a named person decides what to do.

## 3. The problems and users we chose

| Pilot part | User · when | Decides | Problems | Recoverable a year |
|---|---|---|---|---|
| **A · Claims checker.** Claim email → eligible / needs a person / reject, with the reasons and rows | Neha Bansal's claims team · daily | credit note | #6 | **₹19.28 lakh** cost |
| **B · Allocation alert.** Short vs long C&Fs, packs to move, stranded batches | Vaishali Kapoor, Kavita Rao · weekly | stock transfer, return to CDC | #1, #3, #5 | **₹4.85–9.69 cr** revenue + ₹22.56 lakh one-off |
| **C · Scheme check.** Orders below the 1.5× minimum, projection against the 3% cap | Arjun Sethi, Sales Ops · before quarter-end | scheme terms | #2, #4 | **₹2.26–4.79 cr** cost |

**Method (nb08).** A: credits paid that exact rules forbid. B: each month, the smaller of other C&Fs' stock above
the 2-month norm and the next month's unfilled regular orders; the low end assumes half arrives in time. C: low
end = free goods on lines below the minimum; high end adds the expiry claims those lines cause (13.19% per scheme
pack, nb02). **Total: ₹2.45–4.98 cr cost and ₹4.85–9.69 cr revenue a year.**

Not chosen: breakage claims (1.1% of claim value), short-dated dispatch (0.4%), and a forecasting model. Out of
scope: writing to SAP, and any decision without a person.

## 4. Open questions for the client

| # | Question | Source | Ask | What we do with the answer |
|---|---|---|---|---|
| 1 | How is the QBR fill rate calculated? Raw data gives 91.7% for FY26Q1, not 99.5%. | D06 p.1 | Kavita Rao, MIS | Quote the right baseline |
| 2 | Was 30 days' notice given for Hooghly's WMS change? Who signed FEFO "Yes"? When is "Phase 2" live? | D03 p.2, p.4 | Kavita Rao, Subhajit Banerjee | Size how long stranding continues |
| 3 | Can we get the allocation tab and monthly stock transfer quantities per C&F? | D04 p.3 | Vaishali Kapoor | Replace inferred allocation in part B |
| 4 | Where are the Area Manager approvals for no-invoice claims kept? | D02 p.3 | Neha Bansal | Whether part A can clear these claims |
| 5 | If scheme terms are held on orders below the 1.5× minimum, what happens to the field incentive? | D02 p.5; VN AUD-20261003 | Arjun Sethi | Frame part C so Sales accepts it |

Every figure traces to a row in the Fact Book ([case_details/FACT_BOOK.md](../case_details/FACT_BOOK.md)) and the
notebook that computed it.
