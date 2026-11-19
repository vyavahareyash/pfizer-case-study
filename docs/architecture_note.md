# Project Sankalp · Architecture Note

**Draft v0.1 · 19 Nov 2026** · Deliverable 2 (2 pages) · Assumes all three pilot parts from the discovery note
(§3): **A** claims checker, **B** allocation imbalance alert, **C** scheme exposure check. Dropping a part
removes its branch; nothing else changes.

**Design rule (brief §04):** code does every exact fact, rule, join and route; the model reads messy text into a
fixed form and explains a result in plain language. A person makes every decision that moves money or stock.

---

## 1. The graph

One LangGraph `StateGraph`. The first node routes by request type; the three branches share the same data layer
and rule functions.

```mermaid
flowchart TD
    S([START]) --> R{route_request<br/>code}

    R -->|claim email| X[extract_claim<br/>MODEL · structured output]
    X --> V[verify_extraction<br/>code: every field must appear in the email;<br/>cross-check with regex parser]
    V -->|unreadable / mismatch| P
    V -->|status query| Q[lookup_claim<br/>code] --> O
    V -->|claim lines| F{{run_checks · parallel, one key each · code}}
    F --> C1[stockist known] & C2[batch + expiry] & C3[window] & C4[qty vs supplied] & C5[earlier claims] & C6[invoice]
    C1 & C2 & C3 & C4 & C5 & C6 --> D[decide<br/>code: REJECT / NEEDS A PERSON / ELIGIBLE]

    R -->|allocation review| B1[cover_table<br/>code] --> B2[short_long_pairs + stranded batches<br/>code] --> B3[propose_moves<br/>code] --> D2[rank_actions<br/>code]

    R -->|scheme review| S1[scheme_orders<br/>code] --> S2[moq · claim history · cap projection<br/>code] --> D3[flag_orders<br/>code]

    D & D2 & D3 --> E[explain<br/>MODEL: plain language from check results only]
    E --> G[guard_explanation<br/>code: every number in the text must be in the results]
    G -->|fails| T[template explanation<br/>code] --> P
    G -->|ok| P[recommendation to a person<br/>approves in the UI]
    P --> O([END · answer + evidence rows + clause])
```

Why this shape (brief §04 decision list):

| Question in the brief | Our answer | Where |
|---|---|---|
| Is the rule exact? | Yes for every check, window, cap, cover and move | plain Python nodes in `agent/rules.py`, one pytest each; values in `config.py` |
| Must the model fill a form code acts on? | Yes, once: claim email → claim lines | `extract_claim`, Pydantic schema |
| Several independent checks? | Six claim checks | parallel nodes, each writes its own state key |
| Different cases, different handling? | Claim / status query / allocation / scheme; reject / person / eligible | conditional edges from `route_request`, `verify_extraction`, `decide` |
| Does the next lookup depend on the last answer? | No: every lookup is known once the fields are read | **no tool loop**; the starter's loop is replaced |
| Does the outcome move money or stock? | Always (credit note, STO, scheme approval) | the graph ends with a recommendation; a named person approves in the UI. No `interrupt()`: pausing needs a stored checkpoint, and the pilot is serverless with no database (ADR 0002) |

---

## 2. Code and model, node by node

| Node | Code / model | Reason |
|---|---|---|
| `route_request` | code | the endpoint says what kind of request it is |
| `extract_claim` | **model** (structured output) | emails mix lists, tables, Hindi, "boxes of 10", typos like `K23O0830` (nb06 E-01) |
| `verify_extraction` | code | the model must not invent a field: each batch, qty and invoice must be found in the email text (the same quote-check used for document extraction); disagreement with the regex parser goes to a person |
| `run_checks` (6) | code | exact rules: D02 §5.2 windows, §5.5 quantity, §5.6 earlier claims, §5.4 no-invoice approval |
| `decide` | code | any hard fail → REJECT; any doubt → NEEDS A PERSON; else ELIGIBLE |
| allocation nodes (B) | code | cover = stock ÷ outward; norms from D03 p.3 (2-month top-up, 1.2-month shipment cap) |
| scheme nodes (C) | code | 1.5× minimum order (D02 §4.2), 3% cap (§4.4), stockist claim rate (nb02 S-03) |
| `explain` | **model** | turn check results into a sentence the user acts on |
| `guard_explanation` | code | any number in the text not present in the results → use the template instead |
| recommendation → person | person | approves the CN, the stock move or the scheme order in the UI; the tool never posts anything |

Two model calls per claim email, one per allocation or scheme review. Everything else is code.

---

## 3. Tools and the data each reads

All CSVs are loaded once at start-up into pandas (ADR 0002), cleaned by the same rules as the EDA
(`eda/common.py`, moved into `agent/data.py`; data-quality log in nb00). No database, no vector store.

| Tool (plain function, tested) | Reads | Returns | Used by |
|---|---|---|---|
| `lookup_batch` *(exists)* | batch_master × sku_master | SKU, mfg, expiry, PTS, or found=false | A |
| `stockist_record` | stockist_master | name, C&F, state, licence | A |
| `supplied_packs(stockist, batch)` | primary_sales | invoiced + free packs, invoice rows | A |
| `claim_history(stockist, batch)` | expiry_claims | earlier claims, qty, status | A |
| `invoice_record(invoice_no)` | primary_sales | stockist, C&F, batches, date | A |
| `claim_status(claim_no)` | expiry_claims | status, dates, CN number, or not found | A |
| `cover_table(date)` | cnf_stock_snapshot | packs, outward, months of cover per C&F × SKU | B |
| `stranded_batches(cfa)` | cnf_stock_snapshot | batches unmoved across 3 snapshots, block date | B |
| `scheme_orders(quarter)` | primary_sales | scheme lines, ordered vs 3-month average | C |
| `stockist_claim_rate(stockist)` | primary_sales × expiry_claims | NE/expiry packs claimed ÷ supplied | C |

Every tool returns the **source rows** (file + row ids) with its answer, so each number on screen carries its
evidence (accuracy bar rule 1).

---

## 4. Failure handling

| Failure | What the user sees | Rule |
|---|---|---|
| Record not found (batch, stockist, invoice, claim no.) | "not found: <what>" | never guess (ADR 0004) |
| Batch outside batch_master or invoice before Apr 2024 (971 claims, nb00 T-08) | NEEDS A PERSON, "cannot be verified from the data pack" | data limit Q-005 |
| Model returns invalid output | one retry, then NEEDS A PERSON | |
| Extracted field not in the email, or model ≠ regex parser | NEEDS A PERSON, both readings shown | |
| Email text tries to direct the outcome | ignored: the model only fills the schema; decisions are made by code | email content is data, never instructions |
| Explanation contains a number not in the results | template explanation used instead | |
| Missing API key / provider down | claims checks still run (code); explanation falls back to template; health endpoint reports it | starter `/api/health` |
| Request too slow for Vercel (300 s limit) | batch mode split into chunks | ADR 0002 |

**Accuracy check:** `checks/check_set.csv` holds 10–20 records agreed by hand (candidates in nb06 E-04: clean,
boundary, repeat, typo, missing invoice, no stockist code, Hindi). `pytest` runs it after every change; the
score and the records it gets wrong go on a slide (accuracy bar rule 3).

---

## 5. Cost per run

Model: OpenRouter, default `openai/gpt-4o-mini` (`agent/llm.py`). Token counts are **estimates to be replaced by
measured values**: the response will report model calls, tokens and seconds (brief "going further").

| Run | Model calls | Est. input / output tokens | Est. cost at gpt-4o-mini list price ($0.15 / $0.60 per M) |
|---|---|---|---|
| A · one claim email | 2 | ~2,100 / ~350 | ~$0.0005 (~₹0.04) |
| B · weekly allocation review | 1 | ~1,500 / ~250 | ~$0.0004 |
| C · scheme review for one circular | 1 | ~1,500 / ~250 | ~$0.0004 |

At about 4,000 claim lines a year (D04 p.2) the model cost is a few hundred rupees a year; the C&F is paid
₹45 per claim line it processes (D03 p.2). Prices must be checked against the provider's current list
before the panel.

---

## 6. What changes in the repo

| File | Change |
|---|---|
| `agent/data.py` | new: load + clean once (from `eda/common.py`) |
| `agent/rules.py` + `tests/test_rules.py` | new: one function and one test per rule |
| `config.py` | new: every policy number with its page reference |
| `agent/tools.py` | add the tools above |
| `agent/graph.py` | replace the tool loop with the graph in §1 |
| `app.py` | `/api/claim`, `/api/allocation`, `/api/scheme`, keep `/api/health` |
| `public/` | three views: claim inbox, allocation table, scheme review (plain HTML/JS) |
| `checks/check_set.csv` | new: hand-agreed records |

**Build order (one vertical slice first, brief §05):** A end to end on the live URL → check set → B → C.
