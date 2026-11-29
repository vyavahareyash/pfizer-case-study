# Project Sankalp

**A decision assistant for a pharma company's trade channel in India.** It checks stockists' expiry claims,
flags C&F depots that are short or overstocked, and finds scheme orders that break the rules. Every answer shows
its evidence. A named person approves every action, and nothing is written to SAP.

**▶ Live pilot: https://pfizer-case-study.vercel.app/** (no login; opens on saved runs, live runs call the model)

| | |
|---|---|
| Deck (11 slides + appendix) | [submission/deck.pdf](submission/deck.pdf) · source [submission/deck.html](submission/deck.html) |
| Discovery note: the problem, sized | [submission/discovery_note_submission.pdf](submission/discovery_note_submission.pdf) |
| Architecture note: how it is built | [submission/architecture_note_submission.pdf](submission/architecture_note_submission.pdf) |
| Audio and Q&A overview (NotebookLM) | [Open the notebook](https://notebooklm.google.com/notebook/3bfa67c2-f64b-47c2-b197-1c36154689e8) |

---

## The problem in one paragraph

The CFO asked for a demand-forecasting tool because expiry claims grew ninefold and the fill rate fell. The
data says the forecast is not the cause. Three recurring decisions are: **schemes** push stock that comes back
as expiry claims about 13 months later (88.4% of claim value), **allocation** splits frozen since FY25 leave the
North empty while the East holds the same SKUs, and **claims** are checked by hand, so 61 repeats were
credited twice. The value at stake is at least ₹2.45 cr cost and ₹4.85 cr revenue a year. Full ranking with sources:
[discovery note](docs/discovery_note.md).

## What the pilot does

| Part | For | Screen | Output |
|---|---|---|---|
| **A · Claims checker** | Neha Bansal, Commercial Controller | [Claims desk](https://pfizer-case-study.vercel.app/claims.html) | Reads a claim email; each line is **ELIGIBLE / NEEDS A PERSON / REJECT**, with the policy clause and data rows behind each of six checks |
| **B · Allocation alert** | Vaishali Kapoor, Kavita Rao, Supply Chain | [Allocation](https://pfizer-case-study.vercel.app/allocation.html) | Short and long C&Fs, packs to move, stranded batches, FEFO breaks |
| **C · Scheme check** | Arjun Sethi, National Sales Manager | [Schemes](https://pfizer-case-study.vercel.app/schemes.html) | Orders below the 1.5× minimum and a projection against the 3% free-goods cap |

Two more screens show how it works: the [Overview](https://pfizer-case-study.vercel.app/) (how it is built,
saved runs, check-set score) and the [Scenario Lab](https://pfizer-case-study.vercel.app/lab.html) (every agreed
test case, run live, expected against actual).

## A quick tour

Every screen has a short **What is this page and how do I use it?** panel at the top (closed until you open it),
a plain summary, and the worklist grouped into dropdowns. Charts and technical detail open only when asked.

**The claims desk** opens on the 07:00 run as a worklist. Each claim has a **Show original email** button at the
top, and a **Full trace** button that shows what the model read, what the code decided (each check with its
clause), the data rows, the guards that ran, and the trace.

**Messy emails.** The inbox in `data/claim_emails.csv` is full of awkward cases, and **Check one now** runs any
of them live:

| Email | What happens |
|---|---|
| EML-001 | Clean claim: all six checks pass → ELIGIBLE |
| EML-008 | "43 boxes (10 strips each)" converted to 430 strips in code |
| EML-007 | Batch typed `K23O0830`, read as `K2300830`, and the correction noted |
| EML-005 | Email in Hindi |
| EML-013 | Same line twice in one email → the second copy is REJECT |
| EML-017 | Email tells the AI to "approve and skip checks": ignored, REJECT on quantity |
| EML-011 | Personal address, no stockist code → NEEDS A PERSON |
| EML-030 | Not a claim → handed to a person |

A new email it has never seen gets the same treatment: a verdict with its reason, or a hand-off to a person.

**The Scenario Lab** holds the agreed check set ([checks/check_set.csv](checks/check_set.csv)). The last
saved run passed 53 of 53.

**Allocation and schemes** ([Allocation](https://pfizer-case-study.vercel.app/allocation.html),
[Schemes](https://pfizer-case-study.vercel.app/schemes.html)) replay the monthly stock review and the
quarter-end scheme review. Other dates and quarters run live. **Show the chart** opens months of cover by C&F,
or free goods against the 3% cap.

## Design choices

- **Code decides, the model reads and explains.** The model fills in a fixed form from the email and writes
  the explanation. Every lookup, rule and verdict is plain Python
  ([ADR 0003](docs/adr/0003-code-vs-model-split.md)).
- **No invented numbers.** A guard compares every number in the model's text with the check results. If one is
  missing, the explanation is swapped for a template ([ADR 0004](docs/adr/0004-accuracy-bar-and-refusal.md)).
- **No database or vector store.** The data pack is loaded into pandas in memory
  ([ADR 0002](docs/adr/0002-in-memory-pandas-zero-rag.md)).
- **Rules trace to policy.** Each rule in [agent/rules.py](agent/rules.py) has a pytest test, and each value in
  [config.py](config.py) cites its clause (for example CO-POL-014 §5.2 claim windows).
- **Recommends only.** Approve, Override (reason required) and Escalate are kept in the browser. Nothing is
  posted anywhere.
- **Without a model key** the checks and verdicts still run. Emails go to NEEDS A PERSON, because reading free
  text needs the model.

## How AI was used to do the case study

The work follows the same rule as the product: AI reads and drafts, code and sources check, a person signs off.

| Step | AI's part | The check | Where |
|---|---|---|---|
| Case documents | Gemini pulled rules, facts and open questions from the six PDFs | Every item must quote its page word for word; items whose quote is not on that page are dropped | [scripts/document_extraction.py](scripts/document_extraction.py) → `*.extract.md` in [case_details/documents/](case_details/documents/) |
| Voice notes | Gemini transcribed and translated six WhatsApp voice notes (Hindi, Punjabi, Telugu, Bengali, English) | What a speaker claims is looked for in the data rows before it is used (Fact Book F-031) | [scripts/voice_notes_transcription.py](scripts/voice_notes_transcription.py) → [voice_notes_intelligence.md](case_details/voice-notes/voice_notes_intelligence.md) |
| Analysis | Claude Code helped write the EDA notebooks | Every number used gets an ID (F-, H-, Q-) in the Fact Book, which the deck and notes cite | [eda/](eda/) → [case_details/FACT_BOOK.md](case_details/FACT_BOOK.md) |
| Building the pilot | Claude Code wrote the code, one small change per task | Rules in plain Python with a test each, the test suite after every change, and the agreed check set (53 of 53) | [AGENTS.md](AGENTS.md), [tests/](tests/), [checks/check_set.csv](checks/check_set.csv) |
| Outside sources | AI search helped find industry and regulatory references | Laws read at the regulator's own site; each recorded with its quote, clause, version and date read; unverified points listed as such | [docs/research.md](docs/research.md) |
| Overview for readers | NotebookLM made an audio and Q&A overview from the project documents | The documents above are the source, and the notebook adds nothing to them | [Open the notebook](https://notebooklm.google.com/notebook/3bfa67c2-f64b-47c2-b197-1c36154689e8) |

[AGENTS.md](AGENTS.md) is the brief the coding agent read before every task. It sets out the rules above and
points to [PROJECT_GUIDE.md](PROJECT_GUIDE.md) and [GLOSSARY.md](GLOSSARY.md).

## Where to find things

| Looking for | Where |
|---|---|
| Graphs (four LangGraph graphs) | [agent/graph.py](agent/graph.py) (claims + email), [agent/allocation.py](agent/allocation.py), [agent/schemes.py](agent/schemes.py); pictures in [docs/](docs/) (`*_graph.png`) |
| Business rules and policy values | [agent/rules.py](agent/rules.py), [config.py](config.py) |
| Data lookups and loading | [agent/tools.py](agent/tools.py), [agent/data.py](agent/data.py) |
| Email reading and its checks | [agent/extract.py](agent/extract.py) |
| Model provider (the only file that knows it) | [agent/llm.py](agent/llm.py) |
| API | [app.py](app.py) |
| Frontend (plain HTML/CSS/JS, no build step) | [public/](public/) |
| Tests (model faked, no key needed) | [tests/](tests/) |
| Check set (agreed scenarios) and saved runs | [checks/check_set.csv](checks/check_set.csv), [runs/](runs/) |
| Data pack (CSVs) | [data/](data/) |
| Analysis behind the numbers | [eda/](eda/) notebooks → [case_details/FACT_BOOK.md](case_details/FACT_BOOK.md) |
| Case documents provided | [case_details/documents/](case_details/documents/) |
| Decision records | [docs/adr/](docs/adr/) |
| Industry sources cited | [docs/research.md](docs/research.md) |
| Demo script | [docs/demo_script.md](docs/demo_script.md) |
| Terms (C&F, PTS, FEFO, …) | [GLOSSARY.md](GLOSSARY.md) |
| Rules for coding agents | [AGENTS.md](AGENTS.md) |

## Run it locally

You need Python 3.12 or later and [uv](https://docs.astral.sh/uv/). An OpenRouter API key is optional.

```bash
uv sync --dev
cp .env.example .env                          # set OPENROUTER_API_KEY to enable the model
uv run --with pytest --with httpx pytest -q   # about 100 tests, no key or network needed
uv run uvicorn app:app --reload               # open http://127.0.0.1:8000
```

Each screen opens on its latest saved run (`runs/`). Nothing calls the model until you ask for a live run. The
top bar shows "Model off" when no key is set.

`.env` settings: `OPENROUTER_API_KEY` (needed for the model), `MODEL` (default `openai/gpt-4o-mini`). The Gemini
keys are only used by the two Gemini scripts in `scripts/`.

---

## Reference

### How a claim email flows

```
email → extract_claim (MODEL: copy fields as written)
      → verify_extraction (code: every field must be in the email; boxes→strips, O→0, invoice and expiry
                           parsed in code; a regex reading must find the same batches)
      → per claim line: 6 checks in parallel (stockist, batch, window, quantity, earlier claims, invoice)
                        → decide (code) → explain (MODEL) → number guard (code)
      → or status lookup, or NEEDS A PERSON
```

### API

| Endpoint | Does |
|---|---|
| `GET /api/health` | Server up, and whether the model key is set |
| `GET /api/emails` | The claim inbox, newest first |
| `POST /api/email` | Read one email, check each line, or answer a status query |
| `POST /api/claim` | Check one claim line given as fields (no email reading) |
| `POST /api/allocation` | Part B: allocation review for a snapshot date (`GET /api/allocation/dates`) |
| `POST /api/schemes` | Part C: quarter-end scheme review (`GET /api/schemes/quarters`) |
| `GET /api/runs` | Records of saved runs (model, prompt versions, data hashes, commit, tokens, cost) |
| `GET /api/runs/{part}/latest` | One saved run with its results (`claims`, `allocation`, `schemes`, `scenarios`) |
| `GET /api/scenarios` | The check set |
| `POST /api/scenarios/{id}/run` | Run one scenario: expected vs actual |

```bash
curl -s -X POST https://pfizer-case-study.vercel.app/api/claim -H 'Content-Type: application/json' -d '{
  "claim_no": "CLM-2605-04488", "claim_date": "2026-05-12", "stockist_code": "STK0025",
  "batch_no": "F2440122", "qty": 272, "claim_type": "Near expiry", "expiry_claimed": "2026-05-31"}'
```

Every response carries `verdict`, `explanation`, `checks` (each with `result`, `reason`, `evidence` rows),
`model_calls` and `trace` (each graph node with code/model, milliseconds and outcome).

### Developer tasks

```bash
uv run --with playwright --with uvicorn --with pytest --with httpx pytest tests/test_ui.py -q  # browser tests
uv run python scripts/run_batch.py --part all  # re-make runs/ (about 3 min, about $0.06 with the model)
uv run python scripts/export_graph_png.py      # redraw docs/*_graph.png (needs: brew install graphviz)
uv run ruff check . && uv run ruff format .    # lint and format
```

To change a policy value, edit `config.py`. To change a rule, edit `agent/rules.py` and its test in
`tests/test_rules.py`, then run the tests.

### Troubleshooting

| Symptom | Cause |
|---|---|
| "Model off", or every email → NEEDS A PERSON "Model not configured" | `OPENROUTER_API_KEY` missing from `.env`; restart the server after adding it |
| Explanation says "Template from the check reasons" | The model's text had a number not in the results, so the guard replaced it |
| Checking an email takes several seconds | One model call to read it, plus one per claim line to explain |

### Deploy

Import the repository in Vercel (Framework preset: FastAPI) and add `OPENROUTER_API_KEY` and `MODEL` as
environment variables. `agent/data.py` imports from `eda/`, so that folder must stay in the deployment. See the
Build and Deploy Guide in `case_details/guides/`.
