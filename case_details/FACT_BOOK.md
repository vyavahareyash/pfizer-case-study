# Project Sankalp Fact Book & Discovery Register

A structured working register for the Pfizer domestic supply chain pilot. Tracks verified numbers, stakeholder beliefs, testable policy rules, and project constraints discovered across guides, case documents, voice notes, and datasets.

---

### Quick Index
- [1. Verified Facts & Metrics (Ground Truth)](#1-verified-facts--metrics-ground-truth)
- [2. Stakeholder Beliefs & Hypotheses (Investigation Tracker)](#2-stakeholder-beliefs--hypotheses-investigation-tracker)
- [3. Policy Limits & Deterministic Rules (Code Specification)](#3-policy-limits--deterministic-rules-code-specification)
- [4. Assumptions, Constraints & Open Questions (Governance Log)](#4-assumptions-constraints--open-questions-governance-log)
- [5. Regulatory Frameworks & Cited Laws (Statutory Register)](#5-regulatory-frameworks--cited-laws-statutory-register)

---

## 1. Verified Facts & Metrics (Ground Truth)
[↑ Return to Index](#quick-index)
> **Rule**: Every fact must cite its exact source (Document number, page, or CSV file + row ID) per the 3-Rule Accuracy Bar.

| ID | Category | Metric / Observation | Value | Source Location | Owner / Role | Status |
|---|---|---|---|---|---|---|
| F-001 | Portfolio | General Medicines SKUs in scope | 36 SKUs | Guide 02, §02, p.2 | Anita Desai (Comm. Excellence) | Verified |
| F-002 | Network | Carrying & Forwarding Agents (CFA) in scope | 6 CFAs | Guide 02, §02, p.2 | Kavita Rao (Head SC) | Verified |
| F-003 | Network | Stockists buying in scope | 156 stockists | Guide 02, §02, p.2 | Arjun Sethi (NSM) | Verified |
| F-004 | Commercial | Annual gross primary sales | ~₹200 Cr | Guide 02, §02, p.2 | Rohan Mehta (CFO) | Verified |
| F-005 | Network | Central Distribution Centre (CDC) location | Bhiwandi, MH | Guide 01, §01, p.1 | Kavita Rao (Head SC) | Verified |
| F-006 | Network | Downstream points of sale (retail chemists) | ~500,000 POS | Guide 01, §01, p.1 | Anita Desai (Comm. Excellence) | Verified |
| F-007 | Manufacturing | Manufacturing plants & partner sites | 3 plants, 18 contract sites | Guide 01, §01, p.1 | Supply Chain | Verified |
| F-008 | Data Visibility| Primary sales visibility | Visible to Pfizer | Guide 01, §01, p.1 | IT / Commercial Finance | Verified |
| F-009 | Data Visibility| Secondary sales visibility | Nil (Not visible; infer only) | Guide 01, §03, p.2 | Commercial Finance | Verified |
| F-010 | Data Coverage | Period covered by `primary_sales.csv` after cleaning | 1 Apr 2024 – 30 Sep 2026; 10 FY quarters (FY25Q1–FY27Q2); 93,063 lines | `eda/00_data_quality.ipynb`, "After cleaning" | Commercial Finance | Verified |
| F-011 | Data Coverage | Period covered by `expiry_claims.csv` after cleaning | 18 Apr 2024 – 30 Sep 2026; 4,503 claims (23 export repeats removed) | `eda/00_data_quality.ipynb`, "After cleaning", T-01 | Neha Bansal (Controller) | Verified |
| F-012 | Claims Backlog | Claims Pending with no credit note | 360 claims; matches "360 claims are pending across all C&Fs" (D05 p.5) | `eda/00_data_quality.ipynb`, "Smaller notes" | Neha Bansal (Controller) | Verified |
| F-013 | Claims Integrity | Claims already Rejected as "Duplicate of earlier claim" | 31 claims | `eda/00_data_quality.ipynb`, "Smaller notes" | Neha Bansal (Controller) | Verified |
| F-014 | Network | Stockists with an appointment date | 6 (STK0151–STK0156), all Lucknow CF-N02, Uttar Pradesh, appointed 1 Nov 2025 – 9 Feb 2026; confirms "six new stockists in UP" (D04 p.2) | `eda/00_data_quality.ipynb`, T-09 | Arjun Sethi (NSM) | Verified |
| F-015 | Pricing | PTS per SKU in sales vs `sku_master` | Identical on every sales line; `net_value_inr` = invoiced qty × PTS on every line, so **free packs carry zero value** in the sales file | `eda/00_data_quality.ipynb`, T-07, "Smaller notes" | Neha Bansal (Controller) | Verified |
| F-016 | Fill Rate | Sales lines not supplied at all (blank batch, zero invoiced) | 2,654 raw lines; balances are cancelled, not back-ordered (D03 p.3) | `eda/00_data_quality.ipynb`, "Blank batch on a sales line" | Kavita Rao (Head SC) | Verified |
| F-017 | Claims Integrity | Claim invoice refs dated Apr 2024 or later that match a real invoice in `primary_sales` | 2,856 of 2,856 | `eda/00_data_quality.ipynb`, T-08 | Neha Bansal (Controller) | Verified |
| F-018 | Portfolio | Effect of the Dec 2025 Cipla transfer on the 36 SKUs | None: no SKU's sales collapse after FY26Q3 (lowest FY27Q1/FY26Q2 ratio 0.71, PFL1301) | `eda/00_data_quality.ipynb`, T-11 | Anita Desai (Comm. Excellence) | Verified |
| F-019 | Reconciliation | QBR lines rebuilt from raw rows, FY26Q1–FY27Q1 | Primary sales, growth, FOC %, NE/expiry claims, claims %, claim-to-CN TAT, CFA inventory: **5 of 5 quarters each**. Fill rate: 0 of 5 | `eda/01_baseline_scorecard.ipynb`, "Reconciliation summary" | Rohan Mehta (CFO) | Verified |
| F-020 | Method | How Finance values claims and TAT | Blank claim values = qty × PTS (only this reproduces the QBR claim totals); TAT is grouped by the quarter the credit note was issued | `eda/01_baseline_scorecard.ipynb`, B-01 claims and TAT | Neha Bansal (Controller) | Verified |
| F-021 | Claims | NE/expiry claims as % of primary, by half-year | FY25 H1 0.33% → FY26 H1 1.41% → FY27 H1 3.05%; confirms the CFO's "under 1% … about 3%" (D01 p.5) | `eda/01_baseline_scorecard.ipynb`, B-02 | Rohan Mehta (CFO) | Verified |
| F-022 | Latest Quarter | FY27Q2 (Jul–Sep 2026), after the QBR | Primary 50.28 cr; claims 1.68 cr = 3.34% of primary; FOC 2.82% (first quarter under the 3% cap since FY25Q2); fill rate 80.3% | `eda/01_baseline_scorecard.ipynb`, "Beyond the QBR" | Rohan Mehta (CFO) | Verified |
| F-023 | Fill Rate | Packs invoiced ÷ ordered, raw data | 91.7% (FY26Q1) → 80.3% (FY27Q2). Counting only lines that received some stock it stays 92.1–93.2% over FY26Q1–FY27Q1: **the fall is whole order lines getting nothing** | `eda/01_baseline_scorecard.ipynb`, fill rate | Kavita Rao (Head SC) | Verified |
| F-024 | Fill Rate | Scheme vs non-scheme order lines | Under scheme: 81.2% (FY26Q1) → 50.2% (FY27Q2); no scheme: 91.7–95.7% throughout. Scheme lines are ~27% of ordered packs since FY25Q3 (10–11% before) | `eda/01_baseline_scorecard.ipynb`, fill rate split | Arjun Sethi (NSM) / Kavita Rao | Verified |
| F-025 | Claims Concentration | Last four quarters (FY26Q3–FY27Q2), all claim types | Near expiry 56.0% + Expired 42.9% of value; breakage + short supply 1.1%. Vitamins 34.1%, Anti-infectives 31.0%, Respiratory 21.5%. Top 10 SKUs = 82.3% (Amox-Clav PFL1002 14.3%, Montelukast+Levocetirizine PFL1301 12.9%). 39 of 154 stockists = half the value | `eda/01_baseline_scorecard.ipynb`, B-03 | Neha Bansal (Controller) | Verified |
| F-026 | Schemes | Scheme scope and timing | From FY25Q3: 10 → 15 SKUs on scheme; share of quarter sold under scheme 11.8–12.5% → 27.5%; last 10 days 21–22% → 34.5%. All 12,610 scheme lines fall inside the circular's 22nd-to-month-end window | `eda/02_schemes_and_expiry.ipynb`, S-01/S-05 | Arjun Sethi (NSM) | Verified |
| F-027 | Schemes | Free goods vs 3% cap | ₹6.63 cr free goods in the last four quarters, ₹68.26 lakh above the cap. FY27Q2 fell to 2.82% only because scheme orders were 50.2% filled; filled in full it would have been 7.08% | `eda/02_schemes_and_expiry.ipynb`, S-02 | Rohan Mehta (CFO) | Verified |
| F-028 | Schemes → Expiry | Claim rate by scheme exposure (stockist-batch pairs, batches expired by 30 Jun 2026) | With scheme supply 7.47% of packs claimed vs 1.16% without; rises with scheme share (4.91% → 9.31%); scheme stockists claimed more in 65 of 67 batches sold both ways. Median 13.0 months from scheme sale to claim | `eda/02_schemes_and_expiry.ipynb`, S-03 | Arjun Sethi (NSM) | Verified |
| F-029 | Schemes → Expiry | Share of NE/expiry claim value on scheme stock, last four quarters | 91.4% (₹4.99 cr of claims sit on pairs with scheme supply); after removing claims that should not have been paid, scheme bucket = ₹4.83 cr (88.4%) | `eda/02_schemes_and_expiry.ipynb`, S-03; `eda/07_synthesis_ranking.ipynb`, F-01 | Rohan Mehta (CFO) | Verified |
| F-030 | Schemes | Minimum order rule (1.5× 3-month average) | Met by 47.0% of 11,320 scheme order lines; median multiple 1.45 | `eda/02_schemes_and_expiry.ipynb`, S-06 | Arjun Sethi (NSM) / RSMs | Verified |
| F-031 | Field Evidence | Voice-note and email cases found in the rows | STK0007 PFL1301: 1,000 packs in Sep 2026 incl. 739 + 148 free on QS-FY27Q2-A (other months Feb–Aug 2026: 226–932); STK0063 B-complex H2510160: 3,222 + 644 free on 28 Dec 2025 (QS-FY26Q3-A); STK0140 Guntur ₹11.28 lakh invoiced 22–30 Sep 2026 | `eda/02_schemes_and_expiry.ipynb`, S-07 | Arjun Sethi (NSM) | Verified |
| F-032 | Dispatch / FEFO | FEFO breaches (older batch on hand at start and end of month while newer one dispatched) | Hooghly CF-E01: 63.2–81.4% of dispatched packs every month Apr–Sep 2026; all other C&Fs 0.0%. Batches held per SKU at Hooghly 1.48 (Dec 2025) → 4.45 (Sep 2026); others 1.0–1.6 | `eda/03_dispatch_rsl_fefo.ipynb`, D-02, D-03 | Kavita Rao (Head SC) / Subhajit Banerjee | Verified |
| F-033 | Dispatch / FEFO | Stock unmoved at Hooghly Jul–Sep 2026 | 14 batches, ₹22.56 lakh (Gastro ₹7.38 lakh, Cardio ₹6.52 lakh, Pain ₹5.37 lakh); ₹5.26 lakh enters the 60-day block by 31 Mar 2027 (first: E2520531, 1 Mar 2027) | `eda/03_dispatch_rsl_fefo.ipynb`, D-04 | Subhajit Banerjee (RDM East) | Verified |
| F-034 | Dispatch / RSL | Shelf life at dispatch | No line dispatched under 60 days to expiry. Below 60% RSL: ₹16.21 cr all time, ₹4.23 cr in the last four quarters (Hooghly highest recently, 2.33% of packs). Pairs first supplied below 60% RSL claimed 14.41% vs 2.62–7.80% above | `eda/03_dispatch_rsl_fefo.ipynb`, D-01, D-06 | C&F agents / Kavita Rao | Verified |
| F-035 | Allocation | Order share vs stock, by C&F | Lucknow CF-N02 share of packs ordered 15.3% (FY25) → 20.7% (FY27), cover 0.24 months at 30 Sep 2026; Hooghly 17.9% → 13.0%, cover 3.80 months | `eda/04_allocation_fill_rate.ipynb`, A-04, A-05 | Vaishali Kapoor (Demand Planning) | Verified |
| F-036 | Allocation | Lucknow stock-outs | 20 of 36 SKUs at 31 Jul 2026 (matches D05 p.4); 23 at 30 Sep 2026 | `eda/04_allocation_fill_rate.ipynb`, A-05 | Kavita Rao (Head SC) | Verified |
| F-037 | Fill Rate | Regular (non-scheme) orders not supplied, last four quarters | ₹12.68 cr at PTS (revenue at risk); Lucknow ₹4.03 cr, Gurugram ₹3.12 cr. FY27Q2 regular fill: Hooghly 99.1%, Lucknow 85.8%, Gurugram 88.8%. Monsoon 2026 anti-infective fill: Lucknow 48.6%, Gurugram 52.6% | `eda/04_allocation_fill_rate.ipynb`, A-01, A-02, F-02 | Vaishali Kapoor / Kavita Rao | Verified |
| F-038 | Allocation | Short in the North, long at Hooghly (30 Sep 2026) | 18 of 23 North-short SKUs (<0.5 month) held at >2 months by Hooghly; ₹1.47 cr of Hooghly stock above its 2-month norm sits on them (₹2.41 cr above norm in total). National cover 1.9 months | `eda/07_synthesis_ranking.ipynb`, A-03 | Kavita Rao / Vaishali Kapoor | Verified |
| F-039 | Claims Integrity | Repeat claims (same stockist, batch, qty) | 61 credited a second time, ₹11.20 lakh all time (₹9.42 lakh in last four quarters); 25 caught; 35 of the 61 had no invoice ref; median 38 days after the first. CLM-2605-04488 repeats CLM-2603-01616, both credited | `eda/05_claim_integrity.ipynb`, C-01 | Neha Bansal (Controller) | Verified |
| F-040 | Claims Integrity | Credited after the 90-day hard cut-off | 64 credited, ₹10.72 lakh all time. All claims past the cut-off (credited or not): 0 before FY26Q2, then 5 → 12 → 21 → 19 → 24 per quarter | `eda/05_claim_integrity.ipynb`, C-04 | Neha Bansal (Controller) | Verified |
| F-041 | Claims Integrity | Money credited that should not have been, last four quarters | ₹18.60 lakh (repeat or past cut-off, each claim once) + ₹1.82 lakh packs claimed above supply (36 pairs, all time) | `eda/05_claim_integrity.ipynb`, summary, C-02 | Neha Bansal (Controller) | Verified |
| F-042 | Claims Integrity | Checks that found nothing | Every claim with a traceable invoice matches its stockist, C&F and batch; no third-party or cross-C&F claims; credit is never above claim value (327 credits lower, −₹4.58 lakh) | `eda/05_claim_integrity.ipynb`, C-03/08/10, C-07 | Neha Bansal (Controller) | Verified |
| F-043 | Claims Process | Settlement and no-invoice claims | 75.8% of credited claims settled after 30 days (median 42); 360 pending worth ₹95.95 lakh. NE/expiry claims with no invoice ref ~18–21% every half-year; 259 credited before v4.2 (₹22.80 lakh) when no ledger route existed | `eda/05_claim_integrity.ipynb`, C-05, C-09 | Neha Bansal (Controller) | Verified |
| F-044 | Claim Emails | What the inbox contains | 26 claim lines in 21 of 30 emails, 4 status queries (1 for a claim number not in the register), 5 other. Rules at email date: 8 eligible, 11 need a person, 7 reject. 16 check-set candidates proposed | `eda/06_claim_emails.ipynb`, E-01 to E-04 | Pilot team | Verified |
| F-045 | Claims Composition | NE/expiry claims, last four quarters (₹5.46 cr), one bucket each | Should not have been paid ₹18.60 lakh (3.4%); scheme stock ₹4.83 cr (88.4%); short shelf life at dispatch ₹2.04 lakh (0.4%); everything else ₹42.89 lakh (7.9%) | `eda/07_synthesis_ranking.ipynb`, F-01 | Rohan Mehta (CFO) | Verified |
| F-046 | Recoverable · A | Claims checker, per year | ₹19.28 lakh: 98 credited repeat or past-cut-off claims (₹18.60 lakh) + ₹68,212 packs above supply, FY26Q3–FY27Q2 | `eda/08_recoverable_value.ipynb`, A | Neha Bansal (Controller) | Estimate |
| F-047 | Recoverable · B | Allocation alert, per year | ₹4.85–9.69 cr revenue (half vs all of other C&Fs' surplus above the 2-month norm meeting next month's unfilled regular orders, Apr–Sep 2026 ×2) + ₹22.56 lakh stranded stock protected (one-off) | `eda/08_recoverable_value.ipynb`, B | Vaishali Kapoor / Kavita Rao | Estimate |
| F-048 | Recoverable · C | Scheme check, per year | ₹2.26–4.79 cr: 54.8% of 3,953 scheme lines below the 1.5× minimum; low = their free goods, high = + expiry claims avoided at 13.19% per scheme pack. Cap overspend not added (overlaps) | `eda/08_recoverable_value.ipynb`, C | Arjun Sethi (NSM) | Estimate |

---

## 2. Stakeholder Beliefs & Hypotheses (Investigation Tracker)
[↑ Return to Index](#quick-index)
> **Rule**: Track executive and field beliefs against empirical data tests. Sized in ₹ INR.

| ID | Stated Belief / Claim | Stated By | Source | Proposed Data Test | Status | Sized Impact (₹) |
|---|---|---|---|---|---|---|
| H-001 | Expiry returns rose multi-fold while fill rates fell due to poor demand forecasting | Rohan Mehta (CFO) | Guide 02, §02, p.2 | Analyze order cancellations vs stockist holding vs scheme spikes | **Refuted as to cause**: symptoms real (F-021, F-023), but 88.4% of claims are scheme stock (F-045) and the shortage is distribution with 1.9 months national cover (F-038); only 7.9% of claims are ordinary expiry a forecast could touch | ₹42.89 lakh/yr addressable by forecast (F-045) |
| H-002 | High returns are concentrated in specific therapy areas / short-dated dispatches | Field / Documents | Guide 01, §03, p.2 | Query `expiry_claims.csv` grouped by TA, CFA, and batch RSL | **Partial**: concentrated in the schemed TAs (Vitamins, Anti-infectives, Respiratory, F-025); short-dated dispatch raises claim rate (F-034) but is 0.4% of recent claim value (F-045) | ₹2.04 lakh/yr |
| H-003 | Quarter-end scheme primary "is not demand"; S&OP should not follow it (Kavita Rao) | Kavita Rao (Head SC) | D04 p.1 | Scheme exposure vs later claims per stockist-batch | **Confirmed** (F-026, F-028, F-029) | ₹4.83 cr/yr claims (F-045) |
| H-004 | "Schemes are not the problem … Expiry is a supply chain problem. Bengal stockists receive short-dated stock" (Arjun Sethi) | Arjun Sethi (NSM) | D04 p.2 | RSL to East stockists; claims by scheme exposure | **Refuted**: claims track schemes (F-028); East short-dated dispatch is 2.33% of packs (F-034); Hooghly's problem is stock it keeps, not stock it sends (F-032) | — |
| H-005 | Allocation shares still on the FY25 split; review never done (Kavita Rao, Vaishali Kapoor) | Kavita Rao / Vaishali Kapoor | D04 p.1; VN AUD-20261013 | Order share vs supply and cover by C&F | **Confirmed** (F-035, F-036, F-038) | ₹12.68 cr/yr revenue at risk (F-037) |
| H-006 | Hooghly's new WMS "went smoothly"; scorecard FEFO compliance "Yes" | Kavita Rao; Doc 03 p.4 | D04 p.2; D03 p.4 | FEFO breach measure from monthly snapshots | **Refuted**: 63–81% of Hooghly packs breach FEFO since snapshots begin (F-032), as the godown voice note says (VN AUD-20261014) | ₹22.56 lakh stock at risk (F-033) |
| H-007 | The same batch is claimed twice by the same stockist "more than once" (Neha Bansal) | Neha Bansal (Controller) | D04 p.2; D05 p.2 | Repeat claims on stockist + batch + qty | **Confirmed** (F-039, F-040, F-041) | ₹18.60 lakh/yr (F-041) |
| H-008 | Breakage claims are a transporter problem in Odisha and Assam (Neha Bansal, Subhajit Banerjee) | Neha Bansal / Subhajit Banerjee | D04 p.2–3 | Breakage value by state | **Refuted / immaterial**: breakage + short supply 1.1% of claim value (F-025); Odisha and Assam not the top states | — |

---

## 3. Policy Limits & Deterministic Rules (Code Specification)
[↑ Return to Index](#quick-index)
> **Rule**: Blueprint for `config.py` thresholds and `agent/rules.py` deterministic checks.

| ID | Policy / SOP Ref | Rule Name / Description | Parameter / Threshold | Target Code File | Test Case |
|---|---|---|---|---|---|
| R-001 | Trade Policy | Returns Eligibility Window | Near expiry: ≤ 90d before; Expired: ≤ 90d post | `agent/rules.py` | `test_rules.py` |
| R-002 | Trade Policy | Hard Cutoff for Expired Claims | Claims > 90d past expiry strictly rejected | `agent/rules.py` | `test_rules.py` |
| R-003 | Trade Policy | Minimum Residual Shelf Life (RSL) | Dispatch RSL ≥ 60%; CFA block at < 60d to exp | `agent/rules.py` | `test_rules.py` |
| R-004 | Trade Policy | Quarter-End Scheme (QS) Free Goods Cap | Maximum 3% of quarterly primary sales | `config.py` / `rules.py` | `test_rules.py` |
| R-005 | Trade Policy | Quantity Claim Limit | Claim qty cannot exceed total invoiced qty of batch | `agent/rules.py` | `test_rules.py` |
| R-006 | *Open Slot* | *To be populated from trade terms & CFA agreement* | | | |

---

## 4. Assumptions, Constraints & Open Questions (Governance Log)
[↑ Return to Index](#quick-index)
> **Rule**: Boundaries, client system limits, and clarification items for the SteerCo.

| ID | Type | Description | Rationale / Impact | Target Role | Status |
|---|---|---|---|---|---|
| Q-001 | System Constraint | Read-only access to static extracts; no direct ERP write-back | Pilot boundary; recommendations generated for human sign-off | SteerCo | Active |
| Q-002 | Architecture Req | Core workflow must be a LangGraph graph | Evaluation requirement | Tech Lead | Active |
| Q-003 | Evaluation Bar | 3-Rule Accuracy Bar (Every number sourced, nothing invented, 10–20 check set) | Operational mandate; guessing counts as failure | All Agents / Dev | Active |
| Q-004 | Out of Scope | No custom ML model training, vector databases, or multi-agent bloat | Small, deterministic, defensible Python code | All Agents / Dev | Active |
| Q-005 | Data Limit | 971 of 4,503 claims are on batches not in `batch_master` (made before Oct 2023); 768 of these quote invoices dated before Apr 2024, outside `primary_sales` (`eda/00_data_quality.ipynb`, T-07, T-08) | The pilot cannot verify these from the data pack and must return "not found" / "needs a person". Client question: how does Commercial Finance verify old-batch claims today, and can older invoice history be extracted? | Neha Bansal (Controller) | Open |
| Q-006 | Data Limit | 879 of 4,503 claims have no invoice reference; 203 of them are also on batches outside `batch_master` (`eda/00_data_quality.ipynb`, T-08) | No-invoice claims can only be checked by stockist + batch; the 203 cannot be checked at all. Compare with "19% of expiry claims this half have no invoice reference" (D05 p.5) in notebook 05 | Neha Bansal (Controller) | Open |
| Q-007 | Data Quality | The exports contain exact repeated rows (745 sales, 23 claims raw) and three date formats (`eda/00_data_quality.ipynb`, T-01, T-02) | Repeated claim rows share one credit-note number, so they look like export artefacts, not double postings. Client question for IT/MIS: are repeats present in the source registers? | IT / MIS | Open |
| Q-008 | Data Limit | `claim_emails.csv`: 2 of 30 emails have no stockist code from the mailbox rule (`eda/00_data_quality.ipynb`, "Smaller notes") | The pilot's email step needs a fallback (match sender to `stockist_master`) or must route these to a person | Pilot design | Open |
| Q-009 | Open Question | The QBR fill rate (99.5% FY26Q1 → 90.9% FY27Q1) cannot be rebuilt from `primary_sales.csv` under five definitions; raw packs invoiced ÷ ordered is 91.7% → 85.3% (`eda/01_baseline_scorecard.ipynb`, fill rate) | Client question for MIS / Kavita Rao: how is the QBR fill rate calculated, and from which system? Until answered, quote our raw-data figure with its method, not the QBR's | Kavita Rao (Head SC) | Open |
| Q-010 | Open Question | Hooghly changed WMS in Feb 2026 and breaks FEFO on most dispatches (F-032) | Client question: was the 30 days' written notice of a WMS / picking-rule change given (D03 p.2)? Who signed off the Q1 scorecard's FEFO "Yes"? When is "Phase 2" batch picking live? | Kavita Rao / Subhajit Banerjee | Open |
| Q-011 | Data Limit | Area Manager written approval for no-invoice claims (D02 §5.4) is not recorded in the claims register (`eda/05_claim_integrity.ipynb`, C-05) | Cannot audit §5.4 compliance from the extract. Client question: where are AM approvals kept, and can the pilot read them? | Neha Bansal / Area Managers | Open |
| Q-012 | Data Limit | No forecast or allocation-plan data in `data/`; no CDC → C&F shipment (STO) file (`eda/07_synthesis_ranking.ipynb`, F-03) | Forecast accuracy and the allocation split can only be inferred. Client question: can we get the allocation tab and monthly STO quantities? | Vaishali Kapoor | Open |
| Q-013 | Open Question | 327 credited claims were credited below their claim value (total −₹4.58 lakh) (`eda/05_claim_integrity.ipynb`, C-07) | Client question: is this part-quantity accepted after physical verification? Not a loss, but the pilot must know the rule | Neha Bansal | Open |

---

## 5. Regulatory Frameworks & Cited Laws (Statutory Register)
[↑ Return to Index](#quick-index)
> **Rule**: Statutory statutes, notifications, and compliance guidelines cited in Doc CE-BRF-2026-07 (§3.1, §5).
> The last column records what was read at the issuer's own site on 26 Nov 2026 (brief §05). Quotes, links and
> versions live in `docs/research.md` (R1–R10); cite the instrument from there, and treat "Not read" rows as the
> client document's claim only.

| ID | Area | Instrument / Citation | Legal Authority / Ministry | Key Provisions & Operational Impact | Source Location | Verified at source |
|---|---|---|---|---|---|---|
| L-001 | Pricing | DPCO 2013, Para 14 | NPPA / Dept of Pharmaceuticals | Empowers NPPA to fix and notify ceiling prices for scheduled formulations (Schedule I / NLEM) based on market-based average (brands >= 1% share); prohibits sale exceeding ceiling price + local taxes. | Doc CE-BRF-2026-07, §3.1, p.2 | **Verified** (R1): para 14(1); the ≥1% share and +16% retailer margin formula is para 4(1) |
| L-002 | Pricing | DPCO 2013, Para 16 | NPPA / Dept of Pharmaceuticals | Mandates annual ceiling price revision for scheduled formulations linked to Wholesale Price Index (WPI) effective April 1; requires price reduction if WPI declines. | Doc CE-BRF-2026-07, §3, §3.1, p.2 | **Verified** (R1): para 16(1) revision by 1 April; 16(4) "corresponding reduction" on WPI decline |
| L-003 | Pricing | DPCO 2013, Para 20 | NPPA / Dept of Pharmaceuticals | Price surveillance of non-scheduled formulations; restricts manufacturers from increasing MRP by >10% over the preceding 12 months. | Doc CE-BRF-2026-07, §3.1, p.2 | **Verified** (R1): para 20(1) |
| L-004 | Pricing | NLEM 2022 | Ministry of Health & Family Welfare | 5th edition of National List of Essential Medicines (384 drugs across 27 therapeutic categories); adopted as Schedule I of DPCO 2013; governs `nlem_scheduled = Y` SKUs (19 of 36 in `sku_master.csv`). | Doc CE-BRF-2026-07, §3.1, p.2 | **Partly** (R10): Schedule I = NLEM 2022 via S.O. 5249(E), 11 Nov 2022; the 384 / 27 counts not read at source |
| L-005 | Pricing | NPPA Annual WPI Notification (March 2026) | NPPA | Annual statutory gazette notifying applicable WPI percentage change for April 1 ceiling price resets across scheduled portfolios. | Doc CE-BRF-2026-07, §3.1, p.2 | Not read |
| L-006 | Licensing & Records | Drugs & Cosmetics Act, 1940 & Drugs Rules, 1945: Form 20B / Form 21B | State Licensing Authorities (SLA) / CDSCO | Statutory wholesale drug licences. Form 20B covers general drugs (non-biologicals); Form 21B covers Schedules C & C(1) biologicals/special products. Invalidation/expiry halts ERP billing. | Doc CE-BRF-2026-07, §3.1, p.2 | Not read |
| L-007 | Licensing & Records | Drugs Rules, 1945: Rule 65 | State Licensing Authorities / CDSCO | Mandates conditions of wholesale licences, including competent person supervision, invoice/credit memo issuance, storage conditions, and inspection readiness. | Doc CE-BRF-2026-07, §3.1, p.2 | **Verified** (R8): Rule 65 "Condition of licences", cash or credit memo records; 65(17) expired stock only pending "withdrawal, reimbursement or disposal" |
| L-008 | Licensing & Records | Drugs Rules, 1945: Schedule H1 (Rule 65(3)(1)(h)) | CDSCO / State Drug Control | Special category for 3rd/4th gen antibiotics, anti-TB, psychotropics; requires maintaining a separate register logging patient, prescriber, and batch info retained for 3 years. | Doc CE-BRF-2026-07, §3.1, p.2 | Not read |
| L-009 | Distribution Practice | CDSCO Good Distribution Practices (GDP) Guidance | CDSCO, MoHFW | Supply chain standards (aligned with WHO TRS 1025) mandating QMS, temperature mapping (<25°C/<30°C; 2-8°C cold chain), vehicle qualification, returns/recalls SOP, and quarantine isolation. | Doc CE-BRF-2026-07, §3.1, p.2 | **Partly** (R5): FEFO cl. 9.12 and segregation of returned stock read; guidance, not statute; temperature and vehicle clauses not checked |
| L-010 | Distribution Practice | Company Standard WS-02 | Pfizer Quality / Supply Chain | Internal SOP specifying warehousing, storage condition logging, physical quarantine for returns/breakages, and CFA operational compliance. | Doc CE-BRF-2026-07, §3.1, p.2 | Internal document; no public source |
| L-011 | Promotion & Ethics | UCPMP 2024 | Dept of Pharmaceuticals, notified 12 Mar 2024 | Uniform Code for Pharmaceutical Marketing Practices; bars gifts, travel, and pecuniary benefits to HCPs; caps free medical samples at 2% annual domestic sales; prohibits "safe" claims without qualification; mandates association ECPMP committees. | Doc CE-BRF-2026-07, §3.1, p.2 | **Verified** (R3): samples "should not exceed two percent of the domestic sales"; ethics committees; DoP letter F.No. 31026/23/2022-Policy is dated "March, 2024" (the day, 12 Mar, is not on it) |
| L-012 | Tax & Financial Compliance | Central Goods & Services Tax (CGST) Act, 2017 & Rules (IRP) | CBIC / GSTN | Mandates electronic reporting of commercial credit notes (CN) to the Invoice Registration Portal (IRP) to generate a unique 64-character IRN prior to financial ledger posting. | Doc CE-BRF-2026-07, §5, p.3 | **Partly** (R9): s.34 credit notes for returned goods, reported by 30 Nov (Finance Act 2022 s.102); e-invoicing covers "invoice and other prescribed documents" above ₹5 cr (Notifications 13/2020, 10/2023). Credit notes being in scope and the IRN format: not verified |
