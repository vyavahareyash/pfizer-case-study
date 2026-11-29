# Instructions for the coding agent

Read this file before every task. Keep it short and keep it true.
See [PROJECT_GUIDE.md](file:///Users/yash/Documents/FDE/CodeRepo/pfizer-case-study/PROJECT_GUIDE.md) for full channel context, accuracy bar, and design constraints.
See [GLOSSARY.md](file:///Users/yash/Documents/FDE/CodeRepo/pfizer-case-study/GLOSSARY.md) for pharma trade, pricing, logistics, and regulatory definitions.

## What we are building
Project Sankalp: a pilot for the Commercial Finance and Supply Chain teams, in three parts that share
one data layer and one set of rules. **A · Claims checker**: Neha Bansal's team checks about 4,000 expiry-claim
lines a year by hand each day. The tool reads a claim email and returns ELIGIBLE / NEEDS A PERSON / REJECT, with
the rows and policy clause behind each check. **B · Allocation alert**: each week Vaishali Kapoor and Kavita Rao
get the short and long C&Fs, the packs to move, the stranded batches and FEFO breaks. **C · Scheme check**: at
quarter-end Arjun Sethi and Sales Ops get the orders below the 1.5× minimum and a projection against the 3% cap.
The tool only recommends. A named person approves every credit note, stock move or scheme order, and nothing is
written to SAP.

## Architecture
Four compiled LangGraph graphs. The API endpoint picks the graph (`app.py`), so there is no router node.
Only the nodes marked MODEL call the LLM. Everything else is plain code.

```
email_graph (agent/graph.py)              POST /api/email
  START → extract_claim [MODEL, structured output] → verify_extraction
        → route_email: problems → END
                       status query → lookup_claim → END
                       claim lines → check_lines (runs `graph` per line) → END

graph · one claim line (agent/graph.py)   POST /api/claim
  START → check_stockist | check_batch | check_window | check_quantity
          | check_earlier_claims | check_invoice   (parallel, one state key each)
        → decide → explain [MODEL] → guard_explanation → END

allocation_graph (agent/allocation.py)    POST /api/allocation
  START → load_stock → plan_moves ─┐
  START → find_stranded ───────────┼→ decide → explain [MODEL] → guard → END
  START → measure_fefo ────────────┘

scheme_graph (agent/schemes.py)           POST /api/schemes
  START → load_orders | load_primary | load_claim_back → check_lines
        → group → explain [MODEL] → guard → END
```
The guard nodes are code. If any number in the model's text is missing from the results, they swap in a
template explanation. Rule logic is in `agent/rules.py`, data lookups in `agent/tools.py`, and loading in `agent/data.py`.

## Rules
- Facts come from tools that read `data/`. The model never writes a batch number, date,
  quantity or amount that did not come from a tool result.
- Business rules (claim windows, quantity limits, thresholds) live in plain Python in
  `agent/rules.py`, each with a pytest test. Values live in `config.py`.
- Follow the 3-Rule Accuracy Bar: every number has a source, nothing is invented, run against `checks/check_set.csv`.
- Whiteboard division of labor: The agent updates `case_details/WHITEBOARD_SPEC.md` and inspects `case_details/whiteboard.png`. The human owns spatial layout in `whiteboard.excalidraw`. Do not hand-edit raw Excalidraw JSON coordinates unless explicitly requested.
- One small change per task. Run `pytest -q` after each change. Do not touch files the task
  does not need.
- Do not add a database, a vector store, a new framework or a new folder without asking.
- The frontend stays in `public/` as plain HTML, CSS and JavaScript (no build step).
- Secrets live only in `.env` locally and in Vercel environment variables. Never commit them.

## Repository Data Locations
- Data CSVs: `data/` (`primary_sales.csv`, `expiry_claims.csv`, `cnf_stock_snapshot.csv`, masters, `claim_emails.csv`)
- Case Documents & Notes: `case_details/documents/` and `case_details/voice-notes/voice_notes_intelligence.md`
- Working Fact Book: `case_details/FACT_BOOK.md`
- Whiteboard Specification: `case_details/WHITEBOARD_SPEC.md` (Agent owns facts, numbers, card copy, and structure)
- Visual Whiteboard: `whiteboard.excalidraw` (Human owns visual layout; render via `scripts/export_whiteboard_png.py` -> `case_details/whiteboard.png`)
- Guides: `case_details/guides/`
- Panel demo script: `docs/demo_script.md`
- Industry research log: `docs/research.md`. Cite outside sources from here; add new ones with the quote, clause, version and date read.
- Persona prep (slide order and sourced answers per panel role): `docs/personas.md`

## How to run
uv sync --dev
uv run --with pytest --with httpx pytest -q
uv run uvicorn app:app --reload
(Full developer guide: README.md.)

## Current task
No code slice in progress. The deck (`docs/deck.html`, 11 slides + appendix A1–A11) follows the FDE presentation
template. Hand-in items still open:
- Yash decides: presentation day or resubmission (the brief closed submissions on 22 Nov); the cover date (now
  "November 2026"); keep slide 4 or fold it into slide 3; sign off slides 5, 10, 11 and `docs/research.md`.
- Live URL https://pfizer-case-study.vercel.app/ (deploys on push to main; UI redesign of 29 Nov is live). Done means
  one claim email works end to end on a device never used before and an unseen messy email returns a verdict with its
  reason. EML-020 already opens first on the claims desk.
- Demo (`docs/demo_script.md`). Done means a timed run of about 2:45 and a fallback recording of its three records.
- Rehearsal (`docs/personas.md`). Done means the 12-minute talk run aloud as CFO, CTO and operations manager.
- Smaller: sources under "Tried and not verified" in `docs/research.md` stay uncited until read at source.
- The `_submission` HTML/PDF notes (v2.0) are the source of truth; `docs/discovery_note.md` and
  `docs/architecture_note.md` are kept in step with them.
- After any deck edit, re-export: `uv run --with playwright python scripts/export_pdf.py docs/deck.html`.
