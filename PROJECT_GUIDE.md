# Project Guide: Pfizer Channel Engagement Pilot

A high-density reference consolidating `01_readers_guide.pdf`, `02_project_brief.pdf`, and `03_build_and_deploy_guide.pdf`. Use this as the baseline context for all development and agent workflows.

---

## 1. Domain & Channel Context

- **Company & Scope**: Domestic supply chain for general medicines portfolio (36 SKUs, ~₹200 Cr annual primary sales). Fictional case created by FDE Academy.
- **Physical Distribution Flow**:

```mermaid
flowchart LR
    A["Plants & Sites<br/>(3 plants, 18 partners)"] -->|"batch release"| B["Bhiwandi CDC"]
    B -->|"monthly allocation"| C["C&F Agents<br/>(6 in scope)"]
    C -->|"Pfizer invoice"| D["Stockists<br/>(156 in scope)"]
    D -->|"stockist invoice"| E["Chemists & Patients<br/>(500,000 POS)"]
```

- **Visibility Boundary**:
  - **Primary Sales**: Plant → CDC → CFA → Stockist (Fully visible to company in CSV data).
  - **Secondary Sales**: Stockist → Chemist → Patient (Invisible to company; must be inferred).
- **Reverse Flow (Returns)**:
  - Expiry and breakage claims flow backward: Stockist → CFA → Credit Note issued by company.
- **The Core Problem**: Expiry returns multiplied over 2 years; fill rates dropped; stockists are simultaneously short and long.

---

## 2. CFO Request vs. FDE Reality

- **What CFO Asks**: "Build an AI demand forecasting tool before next quarter-end cycle."
- **FDE Reality**: ~60% of work is problem discovery. Do **not** blindly build demand forecasting or a generic chatbot.
- **True Goal**: Recover and protect maximum money (INR) with transparent, evidenced calculations.
- **Evaluation Priority**:
  - Sized problems in rupees backed by specific data rows/clauses.
  - An evidenced view on whether the CFO's forecasting ask solves the real root causes.
  - Breadth of coverage across validated channel problems.

---

## 3. The 3-Rule Accuracy Bar

Every pilot and agent decision must satisfy these 3 inviolable rules (tested live on real records):

1. **Every number has a source**: No batch, date, quantity, price, or amount appears on screen without the exact file + row ID or policy clause reference.
2. **Nothing is invented**: If data cannot answer, output `"not found"` or `"needs a person"`. A guess is a failure even if accidentally correct.
3. **Show your check set**: Maintain a hand-verified check set of 10–20 real records (`checks/check_set.csv`). Report pass rate and escalations on every change.

---

## 4. Architecture: Code vs. Model Split

The core system must be a **LangGraph** graph (`agent/graph.py`). If a formula or deterministic rule can do it, the model must **not**.

| Domain / Task | Owner | Implementation |
|---|---|---|
| Exact facts (batch, date, quantity, price, sums) | **Code** | Plain Python in `agent/rules.py` / `agent/data.py` |
| Policy limits (claim windows, credit caps, thresholds) | **Code** | Plain Python functions with unit tests; values in `config.py` |
| Routing & state transitions (approve, reject, escalate) | **Code** | LangGraph conditional edges |
| Missing record refusal | **Code** | Deterministic check returning `"not found"` / `"needs a person"` |
| Unstructured stockist email parsing | **Model** | Structured output with strict JSON schema |
| Problem / claim classification | **Model** | Fixed-label enum classification |
| Tool lookup selection | **Model** | Tool-call loop with a hard trip cap |
| Explanation to user | **Model** | Plain-language explanation strictly citing code outputs |

### Explicitly Out of Scope
- Custom ML training
- Vector stores, embeddings, and RAG pipelines (documents are short; place policy sections directly in prompt/config)
- Fine-tuning, external multi-agent frameworks, MCP servers
- Direct writes to ERPs, external databases, or live client systems

---

## 5. Repository File Structure

Current workspace layout and target module responsibilities:

```
pfizer-case-study/
├── app.py                     # FastAPI routes only (e.g. POST /api/ask, GET /api/health) — no business logic
├── config.py                  # Policy limits, thresholds, and page references
├── agent/
│   ├── llm.py                 # OpenRouter / model provider initialization
│   ├── data.py                # In-memory CSV loader (Pandas) + typed lookup functions
│   ├── rules.py               # Deterministic business rules (each has a pytest test)
│   ├── tools.py               # @tool wrappers around data.py lookups
│   ├── graph.py               # LangGraph StateGraph, nodes, and conditional edges
│   └── prompts.py             # All LLM system & user prompts in one place
├── data/                      # Active CSV datasets
│   ├── primary_sales.csv      # ~94k rows (Pfizer -> Stockist transactions)
│   ├── expiry_claims.csv      # ~4.5k rows (Stockist return claims)
│   ├── cnf_stock_snapshot.csv # ~5k rows (CFA warehouse stock)
│   ├── sku_master.csv         # Product codes, names, shelf life, pack sizes
│   ├── batch_master.csv       # Manufacturing dates, expiry dates, MRP, PTS
│   ├── stockist_master.csv    # Stockist IDs, territories, CFA mappings
│   └── claim_emails.csv       # 30 raw messy stockist email records
├── case_details/              # Case documentation and multi-modal evidence
│   ├── guides/                # 01 Reader's Guide, 02 Project Brief, 03 Build & Deploy Guide
│   ├── documents/             # Policies, CFA contract, interview notes, QBR finance pack
│   └── voice-notes/           # 6 audio files + voice_notes_intelligence.{md,csv,json} (transcripts & field evidence)
├── submission/                # Submitted discovery and architecture notes (v2.0, HTML + PDF)
├── notebooks/                 # voice_notes_transcription.ipynb
├── scripts/                   # voice_notes_transcription.py
├── public/                    # Frontend assets (served static, no build step)
│   ├── index.html             # Single-screen UI: 1 input, decision first, evidence table
│   ├── app.js                 # Plain JavaScript fetch calls to /api/ask
│   └── style.css              # Simple, mobile-friendly styling
├── tests/                     # Automated tests
│   ├── test_rules.py          # Unit tests for policy numbers and edge cases
│   ├── test_tools.py          # Unit tests for data lookups
│   └── test_api.py            # API health and endpoint contract tests
├── checks/                    # Hand-verified benchmark
│   ├── check_set.csv          # 10-20 real gold-standard evaluation records
│   └── run_checks.py          # Evaluation runner script
├── AGENTS.md                  # Operational contract for coding agents
├── pyproject.toml / uv.lock   # Dependency management
└── .env                       # Local secrets (OPENROUTER_API_KEY, MODEL)
```

---

## 6. Frontend Requirements

- **Zero Build Step**: Plain HTML, CSS, and Vanilla JS in `public/`.
- **Target User**: A single named operational role making a weekly decision (e.g., CFA Claims Approver).
- **Four Core Elements on Screen**:
  1. **One clear input**: Identifier input (claim ID, email text, or stockist ID).
  2. **The decision first**: Prominent recommendation (`APPROVE`, `REJECT`, `NEEDS PERSON`) with policy clause and deciding owner.
  3. **Evidence table**: Exact source file, row ID, and values used.
  4. **Four explicit states**: `Loading`, `Not Found`, `Needs a Person`, `Error`.
- **Responsive**: Must function cleanly on mobile devices without login barriers.

---

## 7. Developer & Agent Operational Loop

Follow the **One Vertical Slice** loop strictly:

```mermaid
flowchart LR
    A["AGENTS.md (Slice definition)"] --> B["Code Change (Rules / Graph / UI)"]
    B --> C["Verify Diff (Reject unexplainable code)"]
    C --> D["Run Tests (pytest -q + check_set)"]
    D --> E["Commit (1 slice = 1 commit)"]
    E --> A
```

### Warning Signs & Red Flags
- ❌ Policy numbers hardcoded in prompts → Move them to `config.py` and enforce in `agent/rules.py`.
- ❌ Duplicated data-loading logic → Load CSVs once in `agent/data.py`.
- ❌ Database, vector store, or second web framework added → Revert immediately.
- ❌ Passing full CSVs or large raw tables to LLM prompt → Filter in Python, send minimal fields.
- ❌ Repository growing by >300 lines in a single step without corresponding tests.

---

## 8. Deployment & Operational Guidance (Vercel)

- **Target**: Vercel Hobby plan (FastAPI backend + static `public/`).
- **Region**: Set to Mumbai (`bom1`) under Project Settings → Functions → Function Regions to minimize latency to Indian services.
- **Execution Limits**: Max 300s timeout per invocation; max 500 MB deployment bundle.
- **Performance Rules**:
  - Load and index CSVs once at startup in memory using Pandas.
  - Add hard trip caps on tool loops (max 3–5 iterations) to avoid 504 gateway timeouts.
  - Path resolution: always use `Path(__file__).resolve().parent` to avoid relative path errors in serverless environments.
- **Git & Deploy Ownership**: Hobby plan only deploys commits made by the repository owner. Team pull requests must be merged by the owner or deployed via `vercel --prod`.

---

## 9. Evaluation Rubric & Panel Defense (100 Points)

| Category | Weight | What the Panel Looks For |
|---|:---:|---|
| **Problem Discovery** | 20% | Quantified in rupees; supported by data, documents, and voice notes (not just interviews). Evidenced view on CFO's ask. |
| **Industry Research & Reasoning** | 20% | Channel mechanics understood (CFA, PTS, DPCO, SLOB, Schedule H1, credit notes). Sources cited. |
| **Design Choices** | 15% | Named user role, appropriate graph topology, clear code/model split, handled edge cases, token cost awareness. |
| **Money Recovered & Coverage** | 15% | Total rupees protected/recovered per year with clear calculation methodology across covered problem areas. |
| **Working Pilot** | 15% | Deployed live URL, accessible on any mobile device without login, handles awkward test cases gracefully. |
| **Accuracy** | 15% | Satisfies the 3-rule accuracy bar; automated test suite passes; check set results transparently defended. |
