# EDA Questions & Objectives

The questions the data must answer before we design anything. Each one comes from a rule, a belief,
a signal phrase or a number in our notes, and each answer becomes a Fact Book row (F-/H-) with a rupee
size, the rows that prove it, and an owner.

**Inputs read:** `case_details/FACT_BOOK.md`, `case_details/CONSULTING_PLAYBOOK.md`, the six
`case_details/documents/*.extract.md`, `case_details/voice-notes/voice_notes_intelligence.md`, `docs/adr/`.

**Source shorthand:** D01–D06 = case documents with page (e.g. D04 p.2). VN = voice note, named by file.
QBR = D06 (Q1 FY27 pack).

**Priority:** P1 = sizes a likely top problem or decides the pilot's scope. P2 = sharpens or ranks.
P3 = triangulation or nice to have.

---

## Objectives

1. **Trust the data** before computing anything (Section 0).
2. **Reproduce the CFO's scorecard** (QBR) from raw rows, so every later number reconciles to it.
3. **Explain the expiry rise**: how much comes from scheme loading, FEFO/dispatch failures, allocation
   imbalance, claim leakage, and true demand change. This is the root-cause chain, sized in INR.
4. **Explain the fill-rate fall**: where and why the North is short while the East is long.
5. **Size claim leakage**: invalid or duplicate credits the pilot could block.
6. **Form a view on the CFO's ask**: how much of the money a better forecast would recover.
7. **Rank problems by INR/year** with evidence and owner. This output decides whether ADR 0001
   (claims validation over forecasting) stands, changes, or widens.

---

## 0. Data trust checks (do first)

Known quirks from the data dictionary (D01 p.3) and a first look at the files:

| ID | Check | Why |
|---|---|---|
| T-01 | Row counts, date ranges, duplicates per file; compare with the Reader's Guide (94k / 4.5k / 5k rows, 30 emails) | Baseline; repeated rows are warned about |
| T-02 | Parse mixed date formats (`01-04-2024` and `2024-04-01` both appear in `primary_sales.csv`) | Wrong parsing silently shifts windows and quarters |
| T-03 | Split-batch order lines: `ordered_qty` only on the first row (D01 p.3) | Fill rate is wrong if summed naively |
| T-04 | `scheme_code`: `NA` vs blank vs real codes; map to `SC/yy/mm` and `QS-FYyyQn-A/B` | Scheme analysis depends on it |
| T-05 | `cnf_stock_snapshot`: blank batch + zero qty = stock-out (D01 p.3) | Stock-out counts |
| T-06 | `expiry_claims.credit_value_inr` stored as text with commas (`"3,936.80"`) | Money totals |
| T-07 | Join coverage: every claim/sales `batch_no` in `batch_master`, `sku_code` in `sku_master`, `stockist_code` in `stockist_master`, stockist's `cnf_code` matches the row's | Unjoinable rows are findings, not noise |
| T-08 | `batch_master` covers batches made from Oct 2023 (D01 p.3): which sales/claims reference older batches? | Claims on unknown batches |
| T-09 | `stockist_master.appointed_on` blank for stockists active before Apr 2024 (D01 p.3) | New-stockist analysis (UP, Nov 2025) |
| T-10 | Code/format variants: stockist codes, invoice refs (`INV/<cfa>/<yymm>/<n>`), claim numbers (`CLM-yymm-nnnnn`), claim_type labels | Inconsistent codes are warned about |
| T-11 | Cipla transition, Dec 2025: four brands moved out (D01 p.1). Are their SKUs in the data, and do claims continue on them? | Scope and comparability over time |

---

## 1. Baseline: reproduce the CFO's scorecard

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| B-01 | P1 | Rebuild the QBR rows by quarter: primary sales at PTS, NE/expiry claims logged (₹ and % of primary), fill rate, FOC % of primary, claim-to-CN TAT. Do we match the QBR figures (Q1 FY27: 51.36 cr, 1.41 cr / 2.75%, 90.9%, 3.69%, 46 days)? | QBR p.1 | `primary_sales`, `expiry_claims` |
| B-02 | P1 | Is "under 1% two years ago, about 3% this half" (CFO) true at row level? | D01 p.5, D04 p.1 | Claims / primary by half-year |
| B-03 | P1 | Where do expiry claims concentrate: claim type, therapy area, SKU, CFA, stockist, batch? QBR says Vitamins 33%, Anti-infectives 28%, Respiratory 26% | QBR p.2 | `expiry_claims` × masters, Pareto |
| B-04 | P2 | CFA inventory at quarter end (QBR: 17.49 → 14.05 cr): reproducible from the snapshot? | QBR p.1 | `cnf_stock_snapshot` × PTS |

---

## 2. Scheme loading → expiry (Kavita Rao vs Arjun Sethi)

The likely root-cause chain: incentive tied to 100% of quarterly primary → push billing in the last
10 days → stock beyond what the stockist sells → near-expiry/expiry claims months later.

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| S-01 | P1 | Share of each quarter's primary in month 3 and in the last 9–10 days, by quarter and SKU. QBR FY26: 46% in month 3, 30% in the last 9 days | QBR p.1, D04 p.1, VN AUD-20261003 | `primary_sales` by invoice day |
| S-02 | P1 | FOC value at PTS as % of quarter primary, every quarter. Above the 3% cap since Dec 2024? Sept 2026 expected ~4.1% | D02 p.2, D05 p.3, QBR p.1–2 | `free_qty` × PTS |
| S-03 | P1 | **Scheme cohort return rate:** of packs (paid + free) sold under a scheme code, what share of that stockist-SKU-batch later comes back as an NE/expiry claim, vs non-scheme sales? | Kavita D04 p.1, CFO question QBR p.4 | Join sales → claims on stockist + batch |
| S-04 | P1 | Answer the CFO's open question: **how much of June 2026's scheme sales will come back as returns?** Estimate from past cohort return rates | QBR p.4 ("Nobody had an estimate"), D05 p.4 | S-03 rates applied to Jun-26 scheme sales |
| S-05 | P2 | Did the switch to 10 + 2 and more SKUs from the Dec 2024 quarter change month-3 share and later claims? | D04 p.2 | Before/after Q3 FY25 |
| S-06 | P2 | MOQ rule: did scheme orders meet 1.5× the stockist's 3-month average? Were schemes given to stockists already holding more than 2.5 months (proxy: purchase cover vs trailing average)? | D02 p.3, p.5 | Rolling purchase averages per stockist-SKU |
| S-07 | P2 | Field anecdotes as test cases: Ganesh Pharma (STK0007) Monte LC loaded 1,000 + 150 strips vs normal 500–600; New Enterprise Guntur ~8 lakh in the last week; Om Distributors B-complex batch H2510160 | VN AUD-20261001, VN AUD-20261003, D05 p.6 | Look up the rows |
| S-08 | P3 | Is primary ahead of demand on Tier A brands (QBR) and is the Vitamins share of claims a scheme effect? | QBR p.2 | Scheme share × claim share per TA |

---

## 3. Dispatch quality: RSL and FEFO (the Hooghly signal)

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| D-01 | P1 | RSL at invoice (days and % of shelf life) per line, by CFA and month. How much was billed below 60% RSL, and below 60 days to expiry? | D02 p.4, D03 p.3 | `primary_sales` × `batch_master` expiry × `sku_master` shelf life |
| D-02 | P1 | **Hooghly (CF-E01) before vs after the Feb 2026 WMS change:** did RSL at dispatch drop and did older batches stop moving? | VN AUD-20261014 (picks by bin, no batch rules until "Phase 2" in Jan), D04 p.2 ("went smoothly"), D03 p.4 scorecard says FEFO "Yes" | D-01 for CF-E01; snapshot ageing |
| D-03 | P1 | FEFO violations: an invoice shipped batch X while an earlier-expiring batch of the same SKU was on hand at that CFA | D03 p.2 | `primary_sales` vs `cnf_stock_snapshot` around the same date |
| D-04 | P1 | Stock at risk at CFAs: snapshot batches that will hit the 60-day block before they can be sold at current outward rate (₹ at PTS). Cardio and Pain at Hooghly specifically | VN AUD-20261014, D02 p.4 | `cnf_stock_snapshot`: qty vs `avg_monthly_outward_packs` vs expiry |
| D-05 | P2 | Mixed old and new batches on one invoice (Annapurna, INV/E01/2606/076199, PFL1404 batch E2540483 with ~10 months left) | D05 p.1 | Invoices with multiple batches per SKU |
| D-06 | P2 | Settle the contradiction: Arjun Sethi says Bengal stockists receive short-dated stock (D04 p.2); Subhajit Banerjee says maybe one complaint a month (D04 p.3) | D04 | D-01 for East stockists |
| D-07 | P3 | Did Hooghly give the 30 days' notice of the WMS change required by the C&F agreement? (client question, not data) | D03 p.2 | Q&A thread |

---

## 4. Allocation, fill rate and "short and long at the same time"

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| A-01 | P1 | Fill rate (invoiced ÷ ordered, handling split lines) by CFA, SKU and month. Lucknow lowest? | QBR p.1–2, T-03 | `primary_sales` |
| A-02 | P1 | Lost sales from cancelled balances (no back orders, D03 p.3): unfilled qty × PTS by CFA and SKU, especially Amox-Clav, Azithro, B-complex in monsoon | D05 p.1, VN CALL_REC_9935, VN AUD-20261001 | `ordered_qty − invoiced_qty` |
| A-03 | P1 | **Same SKU short in one territory while expiring in another**: overlap of stock-out SKUs (North) with claimed or at-risk SKUs (East and others), by month, in ₹ | CFO D01 p.5, D04 p.1 | A-01 × B-03 × D-04 |
| A-04 | P1 | Allocation shares still on the FY25 split: CFA share of shipments/stock vs share of orders (demand), FY25 vs FY26 vs FY27 | D04 p.1, VN AUD-20261013, QBR p.4 (A3 "when capacity allows") | Orders and invoices by CFA; snapshot |
| A-05 | P2 | Months of cover per CFA and SKU from the snapshot: is Kolkata long and Lucknow short? Lucknow zero stock on 20 of 36 SKUs at July month-end? | D05 p.2, p.4 | `qty_on_hand / avg_monthly_outward` |
| A-06 | P2 | Demand shifts the allocation missed: six new UP stockists from Nov 2025 ordering weekly; Bengal demand down after two Kolkata hospital accounts left (~Oct 2025) | D04 p.2–3, D05 p.4 | Orders by stockist; `appointed_on` |
| A-07 | P3 | Size of the IDT/return-to-CDC gap: stock that could have moved East → North (only two returns to CDC last year, 10–14 days each) | D04 p.2, D03 p.3 | A-03 quantities |

---

## 5. Claim integrity and leakage (Neha Bansal)

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| C-01 | P1 | Duplicates: same stockist + batch (+ qty) claimed more than once; how many credited twice, ₹. Test case: CLM-2605-04488 (STK0025, PFL1401, batch F2440122, 272 packs) | D04 p.2, D05 p.2, QBR p.4, VN CALL_REC_8662 (C&F advises resending) | `expiry_claims` groupby |
| C-02 | P1 | Claimed qty above packs invoiced to that stockist for that batch, including free packs | D02 p.3 | Claims vs `primary_sales` |
| C-03 | P1 | Claims on a batch never invoiced to that stockist, or not in `batch_master` | D02 p.3, D01 p.2 | Join failures |
| C-04 | P1 | Window violations: NE claimed more than 90 days before expiry; expired claimed more than 90 days after; BED / short supply more than 7 days after invoice | D02 p.3 | Dates vs `batch_master.expiry_date` |
| C-05 | P1 | Claims with no invoice reference (19% in FY27 H1) and those accepted on Area Manager approval or "stockist ledger": volume, ₹, which AMs, credited rate | D05 p.4–5, D04 p.2, VN CALL_REC_8662 | `original_invoice_ref`, `remarks`, `verified_by` |
| C-06 | P2 | `expiry_date_as_claimed` vs `batch_master` expiry mismatches | D01 p.3 | Join |
| C-07 | P2 | Valuation: credit value vs qty × PTS in force on claim date; credit ≠ claim value | D02 p.4 | `claim_value_inr`, `credit_value_inr` |
| C-08 | P2 | Claims raised at a CFA other than the one that billed the stock | D02 p.3 | Claim `cnf_code` vs invoice CFA |
| C-09 | P2 | Settlement: claim-to-CN days distribution, pending backlog (360 pending, oldest May), by CFA; stockists holding payments | D05 p.5, QBR p.1, VN CALL_REC_8662 | `claim_date` → `credit_note_date` |
| C-10 | P2 | Sub-stockist / third-party claims: credit to anyone other than the invoiced stockist | D02 p.4, D05 p.6 | Claims stockist vs invoice stockist |
| C-11 | P3 | CFA processing fee exposure: claim lines × ₹45 per line | D03 p.2 | Count lines |

---

## 6. Claim emails (input for the pilot's model step)

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| E-01 | P2 | How many of the 30 emails map cleanly to a claim row (batch, qty, invoice present)? Which fields are missing or ambiguous? | Reader's Guide | `claim_emails` vs `expiry_claims` |
| E-02 | P2 | Is `stockist_code_by_mailbox_rule` reliable (sender name vs master)? | T-10 | `claim_emails` × `stockist_master` |
| E-03 | P2 | Resends and duplicates in the mailbox ("resending our claim") | D05 p.3, VN CALL_REC_8662 | Subject/body patterns |
| E-04 | P3 | Pick candidate records for the 10–20 record check set, one per edge-case category (empty, error, boundary, concurrent, permission) | CONSULTING_PLAYBOOK §10 | From C-01..C-05 and E-01 |

---

## 7. The CFO's ask: forecasting

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| F-01 | P1 | **Attribution:** of the expiry claims ₹ (and CFA-level write-off risk), how much traces to scheme loading (S-03), FEFO/RSL failures (D-01..D-04), allocation imbalance (A-03), invalid claims (C-01..C-05), and what is left for "forecast error"? | CFO D01 p.5; ADR 0001 | Combine sections 2–5 |
| F-02 | P2 | Seasonality vs supply: were anti-infective stock-outs in monsoon (Jul–Sep) a forecast miss or an allocation/STO lag (buffer top-ups for Lucknow, third time this quarter)? | D01 p.1, VN AUD-20261013, D05 p.4 | Orders vs invoices by month, SKU |
| F-03 | P3 | Can forecast accuracy be measured at all from the extracts (the national forecast is not in `data/`; MAPE ~14% at SKU-month is self-reported)? | VN AUD-20261013, D04 p.3 | Confirm data gap → client question |

---

## 8. Triangulation only (noise stakeholders)

| ID | P | Question | Source | Data / method |
|---|---|---|---|---|
| N-01 | P3 | BED / breakage claims by state and CFA: are Odisha and Assam high, and how big is that vs expiry? | D04 p.2–3, D05 p.4–5 | `claim_type` × stockist state |
| N-02 | P3 | Transit time evidence (Kolkata → Guwahati 7 days, → Bhubaneswar 4–5 days) is not in the data; keep as context only | D05 p.4–5 | n/a |

---

## Expected outputs

1. A cleaned, joined dataset and a short data-quality log (Section 0).
2. A reconciliation table against the QBR (B-01).
3. One finding per answered question in the Fact Book: H-row status (confirmed / refuted / partial),
   ₹ size with method, evidence rows, owner.
4. **Ranked problem table** for the discovery note:

| Rank | Problem | ₹ / year (method) | Evidence (file, rows / page) | Owner | Addressable by pilot? |
|---|---|---|---|---|---|

5. A verdict on ADR 0001 and on the CFO's ask (F-01).
6. Client questions raised by the data, for the Q&A thread (SPIN-shaped, see playbook §3).
