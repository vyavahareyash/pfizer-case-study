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
| F-010 | *Open Slot* | *To be populated from case documents* | | | | Open |

---

## 2. Stakeholder Beliefs & Hypotheses (Investigation Tracker)
[↑ Return to Index](#quick-index)
> **Rule**: Track executive and field beliefs against empirical data tests. Sized in ₹ INR.

| ID | Stated Belief / Claim | Stated By | Source | Proposed Data Test | Status | Sized Impact (₹) |
|---|---|---|---|---|---|---|
| H-001 | Expiry returns rose multi-fold while fill rates fell due to poor demand forecasting | Rohan Mehta (CFO) | Guide 02, §02, p.2 | Analyze order cancellations vs stockist holding vs scheme spikes | Pending | TBD |
| H-002 | High returns are concentrated in specific therapy areas / short-dated dispatches | Field / Documents | Guide 01, §03, p.2 | Query `expiry_claims.csv` grouped by TA, CFA, and batch RSL | Pending | TBD |
| H-003 | *Open Slot* | *To be populated from interview notes / voice notes* | | | Pending | TBD |
| H-004 | *Open Slot* | *To be populated from interview notes / voice notes* | | | Pending | TBD |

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
| Q-005 | Open Question | *To be populated during document reading* | | | Open |

---

## 5. Regulatory Frameworks & Cited Laws (Statutory Register)
[↑ Return to Index](#quick-index)
> **Rule**: Statutory statutes, notifications, and compliance guidelines cited in Doc CE-BRF-2026-07 (§3.1, §5).

| ID | Area | Instrument / Citation | Legal Authority / Ministry | Key Provisions & Operational Impact | Source Location |
|---|---|---|---|---|---|
| L-001 | Pricing | DPCO 2013, Para 14 | NPPA / Dept of Pharmaceuticals | Empowers NPPA to fix and notify ceiling prices for scheduled formulations (Schedule I / NLEM) based on market-based average (brands >= 1% share); prohibits sale exceeding ceiling price + local taxes. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-002 | Pricing | DPCO 2013, Para 16 | NPPA / Dept of Pharmaceuticals | Mandates annual ceiling price revision for scheduled formulations linked to Wholesale Price Index (WPI) effective April 1; requires price reduction if WPI declines. | Doc CE-BRF-2026-07, §3, §3.1, p.2 |
| L-003 | Pricing | DPCO 2013, Para 20 | NPPA / Dept of Pharmaceuticals | Price surveillance of non-scheduled formulations; restricts manufacturers from increasing MRP by >10% over the preceding 12 months. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-004 | Pricing | NLEM 2022 | Ministry of Health & Family Welfare | 5th edition of National List of Essential Medicines (384 drugs across 27 therapeutic categories); adopted as Schedule I of DPCO 2013; governs `nlem_scheduled = 1` SKUs. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-005 | Pricing | NPPA Annual WPI Notification (March 2026) | NPPA | Annual statutory gazette notifying applicable WPI percentage change for April 1 ceiling price resets across scheduled portfolios. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-006 | Licensing & Records | Drugs & Cosmetics Act, 1940 & Drugs Rules, 1945: Form 20B / Form 21B | State Licensing Authorities (SLA) / CDSCO | Statutory wholesale drug licences. Form 20B covers general drugs (non-biologicals); Form 21B covers Schedules C & C(1) biologicals/special products. Invalidation/expiry halts ERP billing. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-007 | Licensing & Records | Drugs Rules, 1945: Rule 65 | State Licensing Authorities / CDSCO | Mandates conditions of wholesale licences, including competent person supervision, invoice/credit memo issuance, storage conditions, and inspection readiness. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-008 | Licensing & Records | Drugs Rules, 1945: Schedule H1 (Rule 65(3)(1)(h)) | CDSCO / State Drug Control | Special category for 3rd/4th gen antibiotics, anti-TB, psychotropics; requires maintaining a separate register logging patient, prescriber, and batch info retained for 3 years. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-009 | Distribution Practice | CDSCO Good Distribution Practices (GDP) Guidance | CDSCO, MoHFW | Supply chain standards (aligned with WHO TRS 1025) mandating QMS, temperature mapping (<25°C/<30°C; 2-8°C cold chain), vehicle qualification, returns/recalls SOP, and quarantine isolation. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-010 | Distribution Practice | Company Standard WS-02 | Pfizer Quality / Supply Chain | Internal SOP specifying warehousing, storage condition logging, physical quarantine for returns/breakages, and CFA operational compliance. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-011 | Promotion & Ethics | UCPMP 2024 | Dept of Pharmaceuticals, notified 12 Mar 2024 | Uniform Code for Pharmaceutical Marketing Practices; bars gifts, travel, and pecuniary benefits to HCPs; caps free medical samples at 2% annual domestic sales; prohibits "safe" claims without qualification; mandates association ECPMP committees. | Doc CE-BRF-2026-07, §3.1, p.2 |
| L-012 | Tax & Financial Compliance | Central Goods & Services Tax (CGST) Act, 2017 & Rules (IRP) | CBIC / GSTN | Mandates electronic reporting of commercial credit notes (CN) to the Invoice Registration Portal (IRP) to generate a unique 64-character IRN prior to financial ledger posting. | Doc CE-BRF-2026-07, §5, p.3 |
