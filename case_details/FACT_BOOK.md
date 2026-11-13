# Project Sankalp Fact Book & Discovery Register

A structured working register for the Pfizer domestic supply chain pilot. Tracks verified numbers, stakeholder beliefs, testable policy rules, and project constraints discovered across guides, case documents, voice notes, and datasets.

---

### Quick Index
- [1. Verified Facts & Metrics (Ground Truth)](#1-verified-facts--metrics-ground-truth)
- [2. Stakeholder Beliefs & Hypotheses (Investigation Tracker)](#2-stakeholder-beliefs--hypotheses-investigation-tracker)
- [3. Policy Limits & Deterministic Rules (Code Specification)](#3-policy-limits--deterministic-rules-code-specification)
- [4. Assumptions, Constraints & Open Questions (Governance Log)](#4-assumptions-constraints--open-questions-governance-log)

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
