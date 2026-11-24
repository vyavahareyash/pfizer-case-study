# Instructions for the coding agent

Read this file before every task. Keep it short and keep it true.
See [PROJECT_GUIDE.md](file:///Users/yash/Documents/FDE/CodeRepo/pfizer-case-study/PROJECT_GUIDE.md) for full channel context, accuracy bar, and design constraints.
See [GLOSSARY.md](file:///Users/yash/Documents/FDE/CodeRepo/pfizer-case-study/GLOSSARY.md) for pharma trade, pricing, logistics, and regulatory definitions.

## What we are building
<One paragraph: the user, the job they do every week, and what this tool changes for them.>

## Architecture
<Your graph: nodes, edges, which nodes call a model and which are plain code. Paste the
diagram from your architecture note.>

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

## How to run
uv sync --dev
uv run --with pytest --with httpx pytest -q
uv run uvicorn app:app --reload
(Full developer guide: README.md.)

## Current task
<Paste the slice you are working on, with what "done" means.>
