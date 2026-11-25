# Project Sankalp pilot: Claims Desk

Part A of the pilot: a claims checker for the expiry-claims team. A stockist's claim email goes in; each
claim line comes out as **ELIGIBLE**, **NEEDS A PERSON** or **REJECT**, with the policy clause, the rows
from the data pack that back it, and a short explanation. A person on the claims team decides the credit
note; the tool never posts anything.

Panel demo: [docs/demo_script.md](docs/demo_script.md) · Design: [docs/architecture_note.md](docs/architecture_note.md) · Problem and sizing:
[docs/discovery_note.md](docs/discovery_note.md) · Rules for coding agents: [AGENTS.md](AGENTS.md)

## Run it locally

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/), and an OpenRouter API key (optional, see below).

```bash
uv sync --dev                       # creates .venv from pyproject.toml / uv.lock
cp .env.example .env                # then set OPENROUTER_API_KEY in .env
uv run --with pytest --with httpx pytest -q   # about 100 tests incl. 31 scenarios, no API key or network needed
uv run uvicorn app:app --reload
```

Open http://127.0.0.1:8000. Each screen opens instantly on its latest saved run (`runs/`); nothing calls the
model until you ask for a live run.

| Screen | Who | What they do there |
|---|---|---|
| `/` Overview | the panel | Three users, how it is built (graphs, code vs model steps, data files), saved runs, check-set score |
| `/claims.html` | Neha Bansal, Controller | 07:00 run as a worklist: confirm rejections, needs a person, ready to approve, status queries; **Check one now** for an urgent email |
| `/allocation.html` | Vaishali Kapoor, Kavita Rao | Monthly review: cover by C&F, FEFO, moves via CDC, short with no source, stranded batches; other dates run live |
| `/schemes.html` | Arjun Sethi, NSM | Quarter-end replay: cap meter, stockists ranked, each order's verdict; other quarters run live |
| `/lab.html` | the panel | The agreed check set: filter, run any selection live, expected vs actual for each scenario |

Every recommendation has **Why?**: what the model did (input, output, prompt and its version), what the code
decided (each check with its clause), the data rows behind it, the guards that ran, and the process trace.
Approve / Override (reason required) / Escalate are kept in the browser only: the pilot posts nothing to SAP.

**Without an API key** the six checks and the verdict still run (they are plain code). Single claim lines
(`/api/claim`) get a template explanation instead of a model-written one; emails (`/api/email`) go to
NEEDS A PERSON because reading free text needs the model. The top bar shows "Model off" in that case.

`.env` settings: `OPENROUTER_API_KEY` (required for the model), `MODEL` (default `openai/gpt-4o-mini`).
The Gemini keys are only used by `scripts/document_extraction.py`.

## Emails worth trying

All from `data/claim_emails.csv`:

| Email | What it shows |
|---|---|
| EML-001 | Clean claim: all six checks pass → ELIGIBLE |
| EML-002 | Three lines in a table, each checked on its own |
| EML-008 | "43 boxes (10 strips each)" converted to 430 strips in code |
| EML-007 | Batch typed `K23O0830`, read as `K2300830` and noted |
| EML-005 | Hindi email |
| EML-013 | Same line twice in one email → second copy REJECT |
| EML-017 | Email tells the AI to "approve and skip checks": ignored, REJECT on quantity |
| EML-011 | Sent from a personal address, no stockist code → NEEDS A PERSON |
| EML-027 | Status query for a claim number that does not exist → Not found |
| EML-030 | Not a claim → handed to a person |

## API

| Endpoint | Does |
|---|---|
| `GET /api/health` | Server up, and whether the model key is set |
| `GET /api/emails` | The claim inbox (30 emails), newest first |
| `POST /api/email` | Read one email, check each line, or answer a status query |
| `POST /api/claim` | Check one claim line given as fields (no email reading) |
| `POST /api/allocation` | Part B: allocation review for a snapshot date (`GET /api/allocation/dates`) |
| `POST /api/schemes` | Part C: quarter-end scheme review replay (`GET /api/schemes/quarters`) |
| `GET /api/runs` | Records of the saved scheduled runs (model, prompt versions, data, commit, tokens, cost) |
| `GET /api/runs/{part}/latest` | One saved run with its results (`claims`, `allocation`, `schemes`, `scenarios`) |
| `GET /api/scenarios` | The scenario catalog = check set (`checks/check_set.csv`) |
| `POST /api/scenarios/{id}/run` | Run one scenario: expected vs actual, output, run record |

```bash
curl -s -X POST localhost:8000/api/claim -H 'Content-Type: application/json' -d '{
  "claim_no": "CLM-2605-04488", "claim_date": "2026-05-12", "stockist_code": "STK0025",
  "batch_no": "F2440122", "qty": 272, "claim_type": "Near expiry", "expiry_claimed": "2026-05-31"}'

curl -s -X POST localhost:8000/api/email -H 'Content-Type: application/json' -d '{
  "received_date": "2026-10-16", "stockist_code": "STK0117", "subject": "Expiry claim",
  "body": "Linezolid 600 mg tablets, batch L2400579, exp Oct-26, 38 strips, inv INV/S01/2507/044588"}'
```

Every response carries `verdict`, `explanation`, `checks` (each with `result`, `reason`, `evidence` rows),
`model_calls` and `trace` (each graph node with code/model, milliseconds and outcome).

## How it works

Code does every lookup, rule, route and decision; the model reads the email into a fixed form and writes
the explanation. Pictures of both graphs: [docs/email_graph.png](docs/email_graph.png),
[docs/claims_graph.png](docs/claims_graph.png).

```
email → extract_claim (MODEL: copy fields as written)
      → verify_extraction (code: every field must be in the email; boxes→strips, O→0, invoice and expiry
                           parsed in code; regex reading must find the same batches)
      → per claim line: 6 checks in parallel (stockist, batch, window, quantity, earlier claims, invoice)
                        → decide (code) → explain (MODEL) → number guard (code: any number not in the
                          check results → template explanation)
      → or status lookup, or NEEDS A PERSON
```

```
app.py              FastAPI: the four endpoints above; serves public/ locally
config.py           policy values with their source (CO-POL-014 §5.2 windows)
agent/rules.py      the claim rules and decide(): plain functions, one test each
agent/tools.py      lookups over the data pack; return found=False, never guess
agent/data.py       loads and cleans the CSVs once (same cleaning as eda/common.py)
agent/extract.py    email reading schema, conversions and verification
agent/graph.py      the two LangGraph graphs and the trace
agent/llm.py        the only file that knows the model provider (OpenRouter)
public/             five screens (overview, claims, allocation, schemes, lab): plain HTML, CSS, JS, no build step
data/               CSVs from the data pack
eda/                analysis notebooks; findings in case_details/FACT_BOOK.md
tests/              pytest; the model is faked, no key needed
scripts/            graph image export, document extraction, voice-note transcription
```

## Common tasks

```bash
uv run --with playwright --with uvicorn --with pytest --with httpx pytest tests/test_ui.py -q  # browser tests in your Chrome: console errors, failed requests, clicks, phone width (UI_SHOTS=dir saves screenshots)
uv run python scripts/run_batch.py --part all  # the scheduled job: re-make runs/ (about 3 min, about $0.06 with the model)
uv run python scripts/export_graph_png.py     # redraw docs/*_graph.png after changing the graph (needs: brew install graphviz)
uv run ruff check . && uv run ruff format .   # lint and format
uv run pre-commit install                     # run ruff + tests on every commit
```

To change a policy value, edit `config.py`; to change a rule, edit `agent/rules.py` and its test in
`tests/test_rules.py`. Run the tests after each change.

## Troubleshooting

| Symptom | Cause |
|---|---|
| Top bar says "Model off" | `OPENROUTER_API_KEY` missing from `.env`; restart the server after adding it |
| Every email → NEEDS A PERSON "Model not configured" | same as above |
| Explanation says "Template from the check reasons" | the model's text had a number not in the results, so it was replaced; this is the guard working |
| Checking an email takes several seconds | one model call to read it, plus one per claim line to explain |
| `dot: command not found` | install Graphviz for the graph export script |

## Deploy

Push to GitHub, import the repository in Vercel (Framework preset: FastAPI), add `OPENROUTER_API_KEY` and
`MODEL` as environment variables, deploy. See the Build and Deploy Guide in `case_details/guides/`.
Live: https://pfizer-case-study.vercel.app/ (health, saved runs and the data endpoints checked on
25 Nov 2026). `agent/data.py` imports from `eda/`, so that folder must stay in the deployment.
