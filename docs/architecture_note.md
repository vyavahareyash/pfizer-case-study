# Project Sankalp · Architecture Note

**Version 2.0 · 26 Nov 2026** · Deliverable 2 · Live at [pfizer-case-study.vercel.app](https://pfizer-case-study.vercel.app/).
The submitted 2-page version is [submission/architecture_note_submission.html](../submission/architecture_note_submission.html)
(PDF: [submission/architecture_note_submission.pdf](../submission/architecture_note_submission.pdf)) and is the source of truth; this working copy
keeps the fuller detail (graph diagram, repo map).

## Code decides, the model reads and explains, a person approves

Four LangGraph graphs over read-only extracts in pandas. The model is called in two places only: to read a claim
email into a fixed form, and to explain a result. Every rule, number and route is tested Python.

Covers all three pilot parts from the discovery note (§3):
**A** claims checker, **B** allocation imbalance alert, **C** scheme exposure check. Each part is its own graph, so
dropping a part removes its graph and endpoint; nothing else changes.

**Design rule (brief §04):** code does every exact fact, rule, join and route; the model reads messy text into a
fixed form and explains a result in plain language. A person makes every decision that moves money or stock.

---

## 1. The graphs

Four compiled LangGraph `StateGraph`s share one data layer (`agent/data.py`, `agent/tools.py`) and one rule
module (`agent/rules.py`). The API endpoint picks the graph, so there is no router node. Pictures drawn from the
compiled graphs (`scripts/export_graph_png.py`): `docs/{email,claims,allocation,scheme}_graph.png`.

```mermaid
flowchart TD
    subgraph A1[email_graph · POST /api/email]
        ES([START]) --> X[extract_claim<br/>MODEL · structured output]
        X --> V[verify_extraction<br/>code: every field found in the email;<br/>batches cross-checked with regex]
        V -->|problems| EE([END · to a person])
        V -->|status query| Q[lookup_claim<br/>code] --> EE2([END])
        V -->|claim lines| L[check_lines<br/>code: runs the claim graph once per line] --> EE3([END])
    end

    subgraph A2[claims graph · one claim line · POST /api/claim]
        CS([START]) --> C1[check_stockist] & C2[check_batch] & C3[check_window] & C4[check_quantity] & C5[check_earlier_claims] & C6[check_invoice]
        C1 & C2 & C3 & C4 & C5 & C6 --> D[decide<br/>code: REJECT / NEEDS A PERSON / ELIGIBLE]
        D --> E[explain<br/>MODEL] --> G[guard_explanation<br/>code] --> CE([END])
    end

    subgraph B[allocation_graph · POST /api/allocation]
        BS([START]) --> B1[load_stock] --> B2[plan_moves]
        BS --> B3[find_stranded] & B4[measure_fefo]
        B2 & B3 & B4 --> BD[decide<br/>code: rank items] --> BE[explain<br/>MODEL, one call per item] --> BG[guard<br/>code] --> BEND([END])
    end

    subgraph C[scheme_graph · POST /api/schemes]
        SS([START]) --> S1[load_orders] & S2[load_primary] & S3[load_claim_back]
        S1 & S2 & S3 --> SL[check_lines<br/>code: 1.5× minimum, running 3% cap] --> SG[group<br/>code: one item per stockist]
        SG --> SE[explain<br/>MODEL, one call per item] --> SGD[guard<br/>code] --> SEND([END])
    end
```

Every result ends as a recommendation that a named person approves in the UI. Nothing is posted to SAP.

Why this shape (brief §04 decision list):

| Question in the brief | Our answer | Where |
|---|---|---|
| Is the rule exact? | Yes for every check, window, cap, cover and move | plain Python in `agent/rules.py`, pytest for each; values in `config.py` |
| Must the model fill a form code acts on? | Yes, once: claim email → claim lines | `extract_claim`, Pydantic schema `EmailRead` |
| Several independent checks? | Six claim checks; three loaders in B and in C | parallel nodes from `START`, each writes its own state key; a join edge waits for all |
| Different cases, different handling? | Email: problem / status query / claim lines | the API picks the graph; one conditional edge (`route_email`) after `verify_extraction` |
| Does the next lookup depend on the last answer? | No: every lookup is known once the fields are read | **no tool loop**; the starter's loop is replaced |
| Does the outcome move money or stock? | Always (credit note, STO, scheme terms) | the graph returns a recommendation; a person approves in the UI. No `interrupt()`: pausing needs a stored checkpoint, and the pilot is serverless with no database (ADR 0002) |

---

## 2. Code and model, node by node

| Node | Code / model | Reason |
|---|---|---|
| `extract_claim` | **model** (structured output) | emails mix lists, tables, Hindi, "boxes of 10", typos like `K23O0830` (nb06 E-01) |
| `verify_extraction` | code | the model must not invent a field: each batch, qty and invoice must be in the email text; a batch list that differs from the regex reading goes to a person. Code converts boxes → strips, O → 0 and dates |
| `lookup_claim` | code | status by claim number, or by stockist + batch when there is no number |
| six claim checks | code | exact policy (D02 p.3): §5.2 windows and 90-day cut-off, §5.5 quantity ≤ supplied, §5.6 earlier claims, §5.4 no-invoice approval |
| `decide` (A) | code | any hard fail → REJECT; any doubt → NEEDS A PERSON; else ELIGIBLE |
| `load_stock`, `plan_moves`, `find_stranded`, `measure_fefo`, `decide` (B) | code | cover = stock ÷ outward; norms from D03 p.3 (2-month top-up, 1.2-month shipment cap, 60-day block); stranded = qty unchanged over 3 monthly snapshots (nb03); items: PROPOSE MOVE / NO SOURCE / RAISE WITH C&F |
| `load_orders`, `load_primary`, `load_claim_back`, `check_lines`, `group` (C) | code | 1.5× minimum order (D02 p.5), 3% cap (D02 p.2), stockist claim-back rate (nb02 S-03); verdicts: HOLD SCHEME TERMS / NEEDS A PERSON / NEEDS CFO APPROVAL / APPROVE TERMS |
| `explain` (A, B, C) | **model** | turn check results into two or three sentences the user acts on, from the results only, never from raw data |
| `guard_explanation` / `guard` | code | any number in the text not present in the results → the template explanation instead |
| recommendation → person | person | approves the credit note, the stock move or the scheme terms in the UI |

Model calls: a claim email takes one read plus one explanation per claim line; B and C take one explanation per
item. Everything else is code.

---

## 3. Tools and the data each reads

All CSVs are loaded once into pandas (ADR 0002) and cleaned by the same rules as the EDA (`agent/data.py`, using
`eda/common.py`; data-quality log in nb00). No database, no vector store: about 94k sales rows fit in memory, and
every lookup is an exact join.

| Tool (`agent/tools.py`, tested) | Reads | Returns | Used by |
|---|---|---|---|
| `batch_record(batch)` | batch_master × sku_master | SKU, mfg, expiry, PTS, or found=false | A |
| `stockist_record(code)` | stockist_master | name, C&F, state, licence, or found=false | A, C |
| `supplied_packs(stockist, batch)` | primary_sales | invoiced + free packs, invoice rows | A |
| `claim_history(stockist, batch)` | expiry_claims | earlier claims, qty, status | A |
| `invoice_record(invoice_no)` | primary_sales | stockist, C&F, batches, date | A |
| `claim_status(claim_no)` | expiry_claims | status, dates, CN number, or not found | A |
| `cnf_stock(date)` | cnf_stock_snapshot | qty and outward per C&F × SKU, batches on hand | B |
| `batch_qty_history(date, n)` | cnf_stock_snapshot | qty per C&F × batch on the last n snapshots | B |
| `fefo_breach(date)` | cnf_stock_snapshot | share of packs shipped while an older batch stayed | B |
| `scheme_orders(quarter)` | primary_sales | scheme order lines with the 3 months of purchases before | C |
| `quarter_primary(quarter)` | primary_sales | the quarter's primary sales value (the cap's base) | C |
| `claim_back_rates(before)` | primary_sales × expiry_claims | per stockist: scheme packs later claimed back ÷ supplied | C |

Every tool returns the **source rows** (file + row ids) with its answer, so each number on screen carries its
evidence (accuracy bar rule 1).

---

## 4. Failure handling

| Failure | What the user sees | Rule |
|---|---|---|
| Record not found (batch, stockist, invoice, claim no.) | the check says "not in the <master>"; verdict NEEDS A PERSON | never guess (ADR 0004) |
| Blank stockist code from the mailbox rule (2 of 30 emails) | stockist check is a doubt → NEEDS A PERSON | Q-008 |
| Batch made before Oct 2023 (outside batch_master) or invoice before Apr 2024 (971 claims, nb00 T-08) | NEEDS A PERSON, "cannot be verified from the data pack" | data limit Q-005 |
| Model returns invalid output or the provider fails while reading | one retry, then the email goes to a person with the reason; never a server error | |
| Extracted field not in the email, or model ≠ regex batches | goes to a person, both readings shown | |
| Email text tries to direct the outcome | ignored: the model only fills the schema; code decides | email content is data, never instructions |
| Explanation contains a number not in the results, or the explain call fails | template explanation used instead, marked "template" in the UI | |
| Missing API key | `/api/claim`, B and C still run (code) with template explanations; emails ask for lines by hand; `/api/health` reports `model_key_set` | |
| Run too slow for one request (a full batch takes 21–128 s) | scheduled runs are saved by `scripts/run_batch.py` in `runs/` and served from there; live requests handle one email, date or quarter | ADR 0002 |

**Accuracy check:** `checks/check_set.csv` holds 53 scenarios agreed by hand on 24 Nov 2026: 33 for A (clean,
boundary, error, empty, repeats and resends, permission, prompt injection, Hindi), 10 for B, 7 for C, and 6 simulated
model failures. `pytest` runs the
31 that need no model on every change (`tests/test_scenarios.py`); the Scenario Lab runs all 53 through the real
code. Saved run `runs/scenarios/2026-11-24.json`: **53 of 53 pass** (accuracy bar rule 3).

---

## 5. Cost per run

Model: OpenRouter, default `openai/gpt-4o-mini` (`agent/llm.py`). Every run records its model calls, tokens,
seconds and cost (`agent/runs.py`). Costs below are **measured** token counts priced at the list price in
`config.py` ($0.15 / $0.60 per M tokens); check the provider's current price before the panel.

| Saved run | Model calls | Input / output tokens | Cost | Seconds |
|---|---|---|---|---|
| A · all 30 claim emails (`runs/claims/2026-10-16.json`) | 55 (30 reads + 25 line explanations) | 25,227 / 3,289 | $0.00576 (₹0.51) | 127.6 |
| B · allocation review, 30 Sep 2026 (71 items) | 71 | 26,226 / 5,031 | $0.00695 (₹0.61) | 20.8 |
| C · scheme review, FY27Q2 (156 stockists) | 156 | 232,405 / 13,073 | $0.0427 (₹3.76) | 48.9 |
| Scenario Lab · 53 scenarios | 48 | 19,686 / 2,724 | $0.00459 (₹0.40) | 97.6 |

At about 4,000 claim lines a year (D04 p.2), part A at the measured ~₹0.02 per line costs under ₹100 a year; the
C&F is paid ₹45 per claim line it processes (D03 p.2). B weekly and C quarterly add about ₹50 a year together.
Hosting is Vercel's free Hobby plan.

**At 10× volume**, cost stays about ₹110 a month. Sharing breaks first: decisions are kept in one browser
(`public/ui.js`), so a team has no shared worklist or audit trail; the fix is a shared approvals log. Then time:
the inbox runs one email at a time (`agent/runs.py`), 128 s for 30, about 21 min for 300; run 8 at a time, as B
and C already batch their model calls. Data grows from about 94k to 940k rows in memory (not measured): load once
per run, or add a database.

---

## 6. Where it lives in the repo

| File | What it holds |
|---|---|
| `agent/data.py`, `agent/tools.py` | load + clean once; the tools in §3 |
| `agent/rules.py` + `tests/test_rules.py` | one function and one test per rule; values with page references in `config.py` |
| `agent/graph.py`, `agent/extract.py` | part A: email graph, claims graph, extraction schema and verification |
| `agent/allocation.py`, `agent/schemes.py` | parts B and C |
| `agent/runs.py`, `scripts/run_batch.py`, `runs/` | run record and saved scheduled runs |
| `agent/scenarios.py`, `agent/simulate.py`, `checks/check_set.csv` | Scenario Lab, simulated model failures, the hand-agreed check set |
| `app.py` | `/api/email`, `/api/claim`, `/api/allocation`, `/api/schemes`, `/api/runs`, `/api/scenarios`, `/api/health` |
| `public/` | five screens in plain HTML/JS: claims, allocation, schemes, Scenario Lab, home |
