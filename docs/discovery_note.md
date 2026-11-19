# Project Sankalp · Discovery Note

**v0.2 · 19 Nov 2026** · Sources: EDA notebooks `eda/nb00–nb08`, Fact Book rows (F/H/Q), case documents (D01–D06).
**Trust check:** rebuilt from raw rows, 7 of 8 QBR lines match on all five quarters; fill rate does not and is
lower in the raw data (F-019, Q-009).

## 1. Ranked problems

₹ at PTS per year (FY26Q3–FY27Q2) unless one-off. Kinds of money differ and are not added.

| # | Problem | ₹ | Kind | Evidence | Owner |
|---|---|---|---|---|---|
| 1 | **North runs out while its orders grow.** Lucknow's order share 15.3% → 20.7%; 0.24 months cover, 23 of 36 SKUs out (30 Sep 2026) | 12.68 cr | revenue at risk | nb04; F-035–37 | Vaishali Kapoor, Kavita Rao |
| 2 | **Scheme stock comes back as expiry claims.** 88.4% of claim value; claimed at 7.47% of packs vs 1.16% without, ~13 months later | 4.83 cr | credit notes | nb02, nb07; F-028, F-045 | Arjun Sethi, Rohan Mehta |
| 3 | **Stock in the wrong place.** Hooghly holds >2 months of 18 of the 23 SKUs the North lacks; national cover 1.9 months | 1.47 cr (one-off) | inventory | nb07; F-038 | Kavita Rao |
| 4 | **Free goods above the 3% cap**, every quarter from FY25Q3 to FY27Q1; FY27Q2 dipped under only because half the scheme orders went unfilled | 68.26 lakh | trade spend | nb02; F-027 | Rohan Mehta |
| 5 | **Hooghly's new WMS breaks FEFO.** 63–81% of packs ship past an older batch (0% elsewhere); 14 batches unmoved Jul–Sep | 22.56 lakh (one-off) | inventory | nb03; F-032–33 | Subhajit Banerjee |
| 6 | **Claims credited against policy.** 61 repeats credited twice; 64 after the 90-day cut-off, rising each quarter | 20.42 lakh | credit notes | nb05; F-039–41 | Neha Bansal |

Also material: 75.8% of claims settle after the 30-day policy; ₹95.95 lakh pending, stockists holding payments
(F-043).

**Root causes.** *Incentive and scheme design* (#2, #4): payout only at 100% of quarterly primary
(VN AUD-20261003); from FY25Q3 schemes went from 10 to 15 SKUs, last-ten-day billing from about a fifth to a
third of the quarter (F-026); half the scheme orders are below the 1.5× minimum (F-030). *A frozen allocation
split* (#1, #3): C&F shares set in FY25, never reviewed (D04 p.1) while demand moved to UP's new stockists; no
direct inter-C&F transfer (D04 p.2). *An unchecked system change* (#5): WMS picks by bin; scorecard says FEFO
"Yes" (D03 p.4; VN AUD-20261014). *No check against history* (#6): two people, ~4,000 claim lines a year (D04 p.2).

## 2. Our view on the CFO's ask

> "An AI forecasting tool in place before the Q4 scheme cycle starts in January." (D01 p.5)

The symptoms are real: claims rose from 0.33% to 3.05% of primary (FY25 H1 → FY27 H1) and fill rate fell from
91.7% to 80.3% (F-021, F-023). A forecasting tool would not remove their causes:

- **Expiry is scheme-driven.** Only 7.9% of the claim bill (₹42.89 lakh) is ordinary expiry a forecast could
  touch (F-045). A forecast does not stop end-of-quarter loading.
- **The shortage is where stock sits, not how much.** National cover is 1.9 months; the North is empty while
  Hooghly is full of the same SKUs (F-038).
- **Its benefit cannot be measured.** No forecast data in the pack; the 14% MAPE is self-reported (Q-012).

The money comes back from weekly action on allocation, schemes and claims, with a person deciding.

## 3. What the pilot addresses

One LangGraph workflow, three parts sharing the same data and rules (architecture note).

| Part | User · when | Decides | Problems | Recoverable ₹/yr (nb08) |
|---|---|---|---|---|
| **A · Claims checker**: claim email → eligible / needs a person / reject, with reasons and rows | Neha Bansal's team · daily | credit note | #6 | **19.28 lakh** (cost) |
| **B · Allocation alert**: short vs long C&Fs, packs to move, stranded batches | Vaishali Kapoor, Kavita Rao · weekly | STO / return to CDC | #1, #3, #5 | **4.85–9.69 cr** (revenue) + 22.56 lakh one-off |
| **C · Scheme check**: orders below 1.5× minimum, cap projection | Arjun Sethi, Sales Ops · quarter-end | scheme terms | #2, #4 | **2.26–4.79 cr** (cost) |

Methods (F-046–48): **A** credits paid that exact rules forbid. **B** monthly, the smaller of other C&Fs' stock
above the 2-month norm and next month's unfilled regular orders; low = half arrives in time. **C** low = free
goods on lines below the minimum; high = the loading avoided too. **Total: cost ₹2.45–4.98 cr, revenue
₹4.85–9.69 cr a year.** Out of scope: writing to SAP, a forecasting model, any decision without a person.

## 4. Open questions for the client

| # | Question | Ask | Source | Use of the answer |
|---|---|---|---|---|
| 1 | How is the QBR fill rate calculated? Raw data gives 91.7% for Q1 FY26, not 99.5% | Kavita Rao / MIS | D06 p.1; Q-009 | Quote the right baseline |
| 2 | Was the 30-day notice given for Hooghly's WMS change, who signed FEFO "Yes", and when is "Phase 2" live? | Kavita Rao, Subhajit Banerjee | D03 p.2, p.4; Q-010 | Size how long stranding continues |
| 3 | Can we get the allocation tab and monthly STO quantities per C&F? | Vaishali Kapoor | D04 p.3; Q-012 | Replace inferred allocation in part B |
| 4 | Where are Area Manager approvals for no-invoice claims kept? | Neha Bansal | D02 §5.4; Q-011 | Whether part A can ever clear them |
| 5 | If scheme terms were held back on orders below the 1.5× minimum, what happens to the field incentive? | Arjun Sethi | D02 §4.2; VN AUD-20261003 | Frame part C so Sales accepts it |
