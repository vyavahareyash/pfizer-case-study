# Project Sankalp · v2 hand-in plan

Started 26 Nov 2026. Aligns the hand-ins with the FDE presentation template
(`case_details/guides/Project1_Presentation_Template (6).pptx`) and the brief
(`case_details/guides/02_project_brief.pdf` §03 deliverables, §06 rubric).

**Rule for this folder:** v1 files stay untouched. Before changing any document, copy it into `docs/v2/`
and edit the copy. Status: `[ ]` to do · `[~]` in progress · `[x]` done.

## What we are measured against

| Source | What it says |
|---|---|
| Brief §03 | Five hand-ins: discovery note (2 pages), architecture note (2 pages), repo, live pilot that works on a never-used device, deck of 12 slides at most with demo on the live URL |
| Brief §05 | Industry research is part of the work. Read laws and circulars **at the regulator's own site**, note the version date, cite in the deck appendix |
| Brief §06 | Discovery 20 · Research and reasoning 20 · Design choices 15 · Money and coverage 15 · Working pilot 15 · Accuracy 15 |
| Template | Cover + 8 content slides + closing; about 12 min including the demo, then about 8 min of questions; the panel plays a persona picked on the day |
| Template, live checks | Reproduce a number from a slide · run an awkward or unseen record · probe a design choice · try a prompt injection |

## Open question before we start

- [ ] Brief says submissions closed **Sun 22 Nov**. Confirm whether v2 is for presentation day, a resubmission, or
      an extension, so we know which files the panel actually receives.

---

## 1. Deck · `docs/v2/deck.html` (copied 26 Nov)

Step 1 done 26 Nov: slides are in template order, 11 main plus 7 appendix (limit 12 main). Placeholders are marked
"[To do]" on the slide. Kickers carry the template section number. No slide overflows its 16:9 frame.

| # | Slide | Template section | Now holds (from v1) | Still to do |
|---|---|---|---|---|
| 1 | Cover | Cover | reworked 26 Nov: "Project Sankalp" + what it does and for whom | [ ] Yash to set the exact presentation date (now "November 2026") |
| 2 | Context and objectives | 01 | reworked 26 Nov: business in scope · CFO quotes · symptoms in one line · 3 problems · ₹12.68 cr and ₹4.83 cr | [x] Charts moved to A10 |
| 3 | How we worked through the information | 02 | reworked 26 Nov: template table, 5 sources incl. research · limits line | [x] Trust check moved to A10 |
| 4 | What people told us | 02 (extra) | v1 slide 4 | [ ] Decide: keep (discovery gets 4 slides in 4 min) or fold the verdicts into slide 3 and drop to 10 |
| 5 | Industry and domain research | 02 | **drafted 26 Nov** from RESEARCH.md R1–R10 | [~] Yash to review. "What others do" now in the channel card (CCI study, R7) |
| 6 | Key problems and their business impact | 02 | v1 appendix A1 + the 7.9% line from v1 slide 8 | [x] Impact chart added 26 Nov: bars coloured by kind of money (revenue, cost, one-off), evidence and owner table beside it |
| 7 | Who uses it, and how it works | 03 | reworked 26 Nov: Neha Bansal user strip · claims graph as 9 steps (model / code / person) · why each · B and C in one line | [x] Operations backup is A11 |
| 8 | Demo and accuracy | 04 | three records + 53/53 by part + what happens to the rest (26 Nov) | [x] Client questions moved to A8 |
| 9 | Cost, guardrails and scale | 05 | reworked 26 Nov: cost · 10 threat scenarios · at 10× | [x] Template's three columns; the 53/53 card now lives only on slide 8 |
| 10 | Impact and next steps | 06 | **drafted 26 Nov** from discovery note §3–4 | [~] Yash to confirm the choice of request (allocation tab), main risk (field incentive) and next step (approvals log) |
| 11 | Closing | Closing | **drafted 26 Nov** | [~] Yash to confirm the key message; must repeat slide 10's request |
| A1 | Our view on the CFO's ask | backup | v1 slide 8 | [x] |
| A2–A4 | Findings 1, 2, 3 and 4 | backup | v1 slides 5–7 | [x] |
| A5 | Three users, three decisions | backup | v1 slide 9 | [x] Feeds slide 10 |
| A6 | Sources | backup | v1 A2 | [x] Research sources with versions and date read (26 Nov) |
| A7 | Likely questions | backup | v1 A3 | [x] |
| A8 | Questions only you can answer | backup | v1 slide 12 right column + discovery note §4 | [x] |
| A9 | All four graphs | backup | v1 slide 10, unchanged | [x] For the CTO persona |
| A10 | The symptoms, and can we trust the data | backup | v1 slide 2 charts + v1 slide 3 trust card | [x] For the CFO's "is the fill rate really that bad?" |
| A11 | Slide 7 for operations: allocation | backup | new 26 Nov, from agent/allocation.py and config.py | [x] Swap in for slide 7 with the operations persona |

- [~] Persona prep: [PERSONAS.md](PERSONAS.md) has order, opening line, likely questions and care points for all
      five template personas. Still to do: the 10× answers for the CTO, and the rehearsal checklist at its end
- [x] `docs/v2/deck.pdf` exported 26 Nov (22 pages: 11 main + A1–A11). Re-export after any later edit:
      `uv run --with playwright python scripts/export_pdf.py docs/v2/deck.html`

Slide 9 facts, checked 26 Nov against code and saved runs:
- Inbox: `scripts/run_batch.py` runs it as a scheduled job, not inside a web request, one email at a time
  (`agent/runs.py` claims_inbox). 127.6 s for 30 → about 21 min for 300. Allocation and schemes already batch model
  calls 8 at a time.
- Decisions live in one browser (`public/ui.js`, localStorage): this breaks first with more than one reviewer.
- Tokens: 25,227 in / 3,289 out over 30 emails → about 840 / 110 per email; ₹0.51 ÷ 25 lines = ₹0.02 per line.
- Month: claims ₹6.8 (4,000 lines a year, D04 p.2) + allocation 4.3 × ₹0.61 + schemes ₹3.76 ÷ 3 ≈ ₹10.7. ₹ uses
  USD_INR = 88, an assumption in config.py; prices are list prices, re-check before the panel.
- Threat scenarios: A-14, A-15, A-16, A-21, F-01–F-06 = 10. Tests: 101 passed, 1 skipped (pytest -q, 26 Nov).
- Not measured: memory or load time at 940k rows. The "data" line on the slide is a projection.

## 2. Demo script · `docs/v2/demo_script.md` (copied 26 Nov)

- [x] Cut to 2 min 45 s (26 Nov): EML-020 REJECT with trace · EML-017 injection · EML-006 no batch → NEEDS A PERSON
- [x] Allocation, Schemes and Scenario Lab moved to backup table B1–B6
- [ ] Rehearse with a timer; the 2:45 is planned, not measured
- [ ] Check EML-020 is still the item open first on the live desk (the v1 script said Matrix Medicos opens first)
- [ ] Add a fallback recording of the 3 records, in case the network fails
- [ ] Prepare one unseen, messy claim email to run live (the panel may bring its own)

## 3. Discovery note · `docs/v2/discovery_note_submission.html` (copied 26 Nov, v2.0)

Brief requirements are covered (ranked problems, view on the CFO's ask, users, open questions).
- [x] Research added to the root causes: the incentive bullet cites DPCO, CBIC Circ. 92/11/2019 and CDSCO take-back;
      the WMS bullet cites CDSCO GDP cl. 9.12
- [x] Still 2 pages (PDF exported 26 Nov; page 1 has about 14 px to spare, so any further addition needs a cut)
- [ ] The markdown source `docs/discovery_note.md` is not copied; the submission HTML is the hand-in

## 4. Architecture note · `docs/v2/architecture_note_submission.html` (copied 26 Nov, v2.0)

Brief requirements are covered (graph, code/model table, tools, failure handling, cost per run).
- [x] "At 10× volume" paragraph added under §5 Cost per run, matching deck slide 9
- [x] Still 2 pages (PDF exported 26 Nov)

## 5. Industry research · feeds slide 4, appendix sources, discovery note

Log with quotes, clauses and links: [RESEARCH.md](RESEARCH.md). All read 26 Nov 2026.
- [x] Trade channel: CDSCO WI/01/DCC-P-25 §7, DPCO para 2, CCI margins and NOC orders (CCI via law-firm summary)
- [x] Commercial practices: CBIC Circular 92/11/2019-GST paras B, C(ii); UCPMP 2024 §8.1
- [x] Regulation: CDSCO take-back duty (WI/01/DCC-P-25), FEFO (CDSCO/GDP.PP cl. 9.12), DPCO paras 4, 20
- [x] Verified 26 Nov: CGST s.34 + Finance Act 2022 s.102 + e-invoicing notifications (R9), Drugs Rules r.65(17) (R8),
      NLEM 2022 as DPCO Schedule I, 19 of 36 SKUs (R10)
- [x] What others in the industry do: CCI Market Study, 18 Nov 2021 (R7): expiry credit notes are standard trade practice
- [ ] Still open (low value): whether e-invoicing covers credit notes (CGST Rules r.48(4)); Finance Act 2022 effective date
      (Notification 18/2022); AIOCD LBE rule; CCI primary orders
- [~] Yash to review RESEARCH.md and slide 5 before the deck is final
- [x] Slide 3: "Industry and domain research" row added (26 Nov)

## 6. Live pilot and repo

- [ ] One claim email end to end on a device never used before (AGENTS.md open item)
- [ ] Run an unseen, awkward email on the live URL; note what it returns
- [ ] README title says "Claims Desk" only: check it still describes all three parts
- [ ] Update AGENTS.md "Current task" to point at this plan, once v2 is agreed

## Log

| Date | Change |
|---|---|
| 26 Nov 2026 | Template gap check done. `docs/v2/` created with copies of deck, `note.css`, `charts.js`, demo script. Plan written. |
| 26 Nov 2026 | `PERSONAS.md` written: five personas mapped to case stakeholders, sourced answers only. |
| 26 Nov 2026 | Step 1: v2 deck reordered to template order (11 main, 7 appendix), 3 placeholders; PERSONAS.md slide numbers updated. |
| 26 Nov 2026 | Slides 10 and 11 drafted from existing sourced figures. Slide 5 (research) stays a placeholder until §5 is done. |
| 26 Nov 2026 | Research: 6 sources read at source (RESEARCH.md). Slide 5 drafted, A6 sources updated. |
| 26 Nov 2026 | Demo script cut to 2:45 with three records from the saved run; slide 8's demo table now lists them. |
| 26 Nov 2026 | Slide 8: client questions replaced by the check set (53/53 by part) and what happens to the rest; questions moved to new A8. |
| 26 Nov 2026 | Slide 9 reworked to the template: measured cost, 10 threat scenarios, what breaks first at 10×. |
| 26 Nov 2026 | Slide 7 reworked: one user, one graph node by node; v1 four-graph slide moved to A9. |
| 26 Nov 2026 | Cover, slides 2 and 3 reworked to the template; symptom charts and data trust check moved to A10. |
| 26 Nov 2026 | A11 added: slide 7 for the operations persona, with the allocation graph and Kavita Rao, Vaishali Kapoor as users. |
| 26 Nov 2026 | v2 PDF exported: 22 pages, 1280 × 720; slides 5, 7, 9, 10 checked in print layout. |
| 26 Nov 2026 | Slide 6 impact chart; v2 discovery note (research in root causes) and architecture note (10× paragraph), both still 2 pages; PDFs re-exported. |
| 26 Nov 2026 | Research completed: R7–R10 added (CCI market study, Drugs Rules r.65(17), GST credit-note law, NLEM). Slide 5, slide 3 and A6 updated; deck PDF re-exported. |
