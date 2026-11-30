# Project Sankalp · Persona prep

The panel names a role just before we start and stays in it for about 20 minutes (template slides 4–5).
**Same evidence, same numbers. Only the order, the depth and the words change.**

Slide numbers refer to the deck order (submission/deck.html):
1 Cover · 2 Context · 3 How we worked · 4 What people told us · 5 Industry research · 6 Key problems · 7 Solution ·
8 Demo and accuracy · 9 Cost, guardrails, scale · 10 Impact and next steps · 11 Closing ·
A1 View on the CFO's ask · A2–A4 Findings 1–4 · A5 Three users · A6 Sources · A7 Likely questions ·
A8 Questions only the client can answer · A9 All four graphs · A10 Symptoms and data trust ·
A11 Slide 7 for operations (allocation).

Every number below is already in the deck or the Fact Book. Re-check any that the code produces
(test counts, check-set score, costs) on the day, after `pytest -q` and a fresh scenario run.

## At a glance

| Persona | In the case | Lead with | Demo focus | Keep brief | Handle with care |
|---|---|---|---|---|---|
| CFO | Rohan Mehta | 2 → 6 → 10 | Claims REJECT, 1 min | Graph internals (7, 9) | His forecasting ask is refuted as the cause (H-001) |
| CTO | none in the case: generic | 7 → 9 → 8 | Full trace + injection email | Commercial detail (5, 6) | Why no tool loop when the brief lists one |
| Operations manager | Kavita Rao (Head SC), Vaishali Kapoor | 7 (allocation) → 8 → 10 | Allocation move + stranded batches | Research (5) | Kavita said Hooghly's WMS "went smoothly" (H-006 refuted) |
| Head of sales | Arjun Sethi (NSM) | 2 → 6 (North revenue first) → 10 | Scheme review | Technical depth (7, 9) | He blamed supply chain for expiry (H-004 refuted); holding scheme terms touches his field incentive |
| End user | Neha Bansal (Controller) | 8 (demo first) → 7 → 9 | Claims desk, 3 records | Financial sizing (6, 10) | She must trust it, and still own every credit note |

---

## CFO · Rohan Mehta

**Cares about:** rupees recovered, payback, financial risk.
**Opening line:** "You were right that we are short and long at the same time, and the fill rate is worse than the
QBR shows: 91.7% for FY26Q1 rebuilt from raw lines, not 99.5%, and 80.3% by FY27Q2. But 88.4% of the claim bill
is scheme stock coming back. A forecasting tool could touch at most 7.9% of it."
**Order:** 1 → 2 → 4 → 6 → 10 → 7 (one minute) → 8 (one REJECT) → 9 (cost line only) → 11. Keep A1 ready.

| Likely question | Answer from evidence | Source |
|---|---|---|
| "So I don't get my forecasting tool?" | Not first. There is no forecast data in the pack to measure it against; the MAPE of about 14 is self-reported and the vendor's 30% is a sales claim. Fix placement and schemes first, then measure a forecast against a clean baseline. | D05 p.5; F-045 |
| "How much do we get back, and when?" | ₹2.45–4.98 cr a year in cost and ₹4.85–9.69 cr a year in revenue, stated separately because they are different kinds of money. Model cost is about ₹100 a year for claims. | nb08; architecture note §5 |
| "Why should I believe your fill rate over the QBR's?" | It is rebuilt from the raw order lines, and the QBR quarters that match are marked. The open question is how the QBR calculates it: Kavita Rao, MIS. | nb01; F-019, F-023 |
| "What's the biggest risk?" | Scheme terms held below the 1.5× minimum affect the field incentive. That needs a decision from you and Arjun Sethi, not from the tool. | Deck A8 |

**Tone:** confirm his symptoms before correcting his cause. Never say "you were wrong"; say "the rows point elsewhere".

## CTO · generic

**Cares about:** architecture, cost per run, guardrails, scale.
**Opening line:** "Four LangGraph graphs. Code makes every decision; the model has two jobs, reading an email into a
fixed form and explaining a result. A guard checks every number it writes against the results. Measured cost is
about ₹0.02 per claim line."
**Order:** 1 → 7 → A9 (all four graphs) → 9 → 8 (open the full trace, then EML-017) → A7 (likely questions) → 10 → 11.

| Likely question | Answer from evidence | Source |
|---|---|---|
| "Why not let the model decide?" | The rules are exact (windows, quantities, caps), so code is cheaper, testable and always the same. | AGENTS.md; agent/rules.py |
| "The brief lists tool loops. Why none?" | No lookup depends on the previous answer, so a loop would add cost and nothing else. Parallel fan-out covers it. | Brief §04; architecture note §1 |
| "What if the model is wrong?" | Every copied field must appear in the email; a regex reader must agree on batches; any number in the text must be in the results. Scenarios F-01 to F-06 show each failure. | checks/check_set.csv |
| "Prompt injection?" | The email is data; the model only fills a form and cannot approve. EML-017 asks it to approve and skip checks: still REJECT, 705 strips claimed against 441 supplied. | Scenario A-16 |
| "What happens at 10×?" | Sharing breaks first: decisions live in one browser, so a team has no shared worklist or audit trail; the fix is the approvals log. Then time: the inbox runs one email at a time, 128 s for 30, about 21 min for 300; run 8 at a time as allocation and schemes already do. Cost stays about ₹110 a month. | Slide 9; agent/runs.py; public/ui.js |
| "Why no database?" | About 94k rows fit in pandas; the pilot reads static extracts. A shared approvals log is the next step. | AGENTS.md |

**Tone:** precise, show the code path. Admit the limits before being asked.

## Operations manager · Kavita Rao, Vaishali Kapoor

**Cares about:** workflow, exceptions, who does what each day.
**Opening line:** "National cover is 1.9 months, so there is enough stock, but it is in the wrong place. Lucknow
has 0.24 months and 23 of 36 SKUs at zero; Hooghly holds over two months of 18 of the 23 SKUs the North lacks.
Each week the tool proposes the moves; you approve them."
**Order:** 1 → 2 (short) → **A11** in place of 7 (allocation as the user) → 8 (allocation move, stranded batch) → 6 → 10 → 11.
Keep A3 and A4 ready. To jump to A11 in presenter mode, press End (A11 is the last slide) or open the deck at `#22`.

| Likely question | Answer from evidence | Source |
|---|---|---|
| "We can't transfer C&F to C&F." | Correct, so the proposal is a return to CDC and re-allocation, 10–14 days, approved by Kavita. Batches that would hit the 60-day block in transit are never proposed. | D04 p.2; demo script |
| "Where does '0.5 months short' come from?" | It is our pilot threshold, labelled as such in config.py. The 2-month norm and 1.2-month shipment cap are from the C&F agreement. | D03 p.3 |
| "Our scorecard says FEFO is fine at Hooghly." | The scorecard counts FEFO as picks matching the WMS proposal, so it reports "Yes" even when the WMS itself skips older batches: 63–81% of Hooghly's packs, 0% at the other five C&Fs. | D03 p.4; F-032 |
| "What do I do on Monday?" | Open the weekly review, approve or reject each proposed move, and act on the 14 stranded batches first. The first one enters the 60-day block on 1 Mar 2027. | F-033 |

**Tone:** practical. Frame the WMS finding as the scorecard's blind spot, not a person's mistake; the godown's own voice note raised it.

## Head of sales · Arjun Sethi

**Cares about:** customers, partners, revenue at risk.
**Opening line:** "₹12.68 crore a year of revenue is at risk in the North because stockists' orders grew and the
stock didn't follow. A Gorakhpur stockist put it simply: 'We don't want schemes, we want stock.'"
**Order:** 1 → 2 → 6 (North revenue first, schemes second) → 7 (scheme review as one line) → 8 (scheme screen) → 10 → 11.
Keep A2 and A3 ready.

| Likely question | Answer from evidence | Source |
|---|---|---|
| "Expiry is a supply chain problem; Bengal gets short-dated stock." | No line ever shipped under 60 days; East stock below 60% shelf life is 2.33% of packs. Claims follow scheme stock: scheme stockists claimed more on 65 of 67 batches. | F-034, F-028; H-004 |
| "Holding scheme terms will cut my numbers." | The 1.5× minimum and 3% cap are company policy. FY27Q2 would be 7.08% if every order were filled. The tool flags; you and the CFO decide. What happens to the field incentive is an open question for you. | D02 p.2; F-027 |
| "Stockists will be unhappy if claims are rejected." | Every rejection cites the clause and the rows, and Neha's team decides. Clear reasons cut the resend-and-chase loop a C&F described. | VN CALL_REC_8662 |
| "You found the cause is the incentive. Why only police the symptom?" | Incentive design is yours and the CFO's to decide, so we offer options, not a finding. (1) Graded payout, e.g. part pay from 90%, to remove the cliff ("At 96%, it's zero"). (2) Count primary net of expiry claims, so stock that comes back stops counting. (3) Monthly or rolling targets, to flatten the last ten days (now a third of quarter billing). (4) Tie a stockist's scheme eligibility to its claim-back rate, which part C already loads. Not sized: we have no secondary sales, so we can't test any of these against sell-out. | VN AUD-20261003; discovery note root causes; agent/schemes.py `load_claim_back` |

**Tone:** lead with revenue, not cost. Present scheme findings as protecting margin and stockist trust, never as blaming sales.

## End user · Neha Bansal

**Cares about:** the screen, speed, whether she can trust it.
**Opening line:** "Your team checks about 4,000 claim lines a year by hand. Each morning the run reads the inbox and
puts the rejections at the top, each with the rule that failed and the rows behind it. You decide every one."
**Order:** 1 → 8 (straight into the demo: REJECT, injection, NEEDS A PERSON) → 7 → 9 (guardrails only) → 10 (request only) → 11.

| Likely question | Answer from evidence | Source |
|---|---|---|
| "What if it's wrong?" | Anything it cannot verify goes to NEEDS A PERSON, never a guess. You approve every credit note. 53 of 53 hand-agreed scenarios pass. | runs/scenarios/2026-11-24.json |
| "What can't it check?" | Batches made before Oct 2023 and invoices before Apr 2024 are not in the data pack. It says so and sends them to you. | Deck A7 |
| "Where does my decision go?" | Today, only into this browser. Writing to SAP is out of scope; a shared approvals log is the next step. | Deck A7 |
| "No-invoice claims need Area Manager approval. Can it see those?" | Not yet. Where those approvals are kept is one of our questions for you. | Deck A8 |

**Tone:** plain words, no graph vocabulary. Show the screen more than the slides.

---

## Rehearsal checklist

- [ ] Rehearse out loud, timed to 12 minutes, as CFO, CTO and operations manager (template minimum: three)
- [ ] One dry run each for head of sales and end user, opening line and order only
- [ ] For each persona, someone asks the four live checks: reproduce a number, run an unseen record, "why this design", an injection attempt
- [ ] Can switch slide order live: know the slide numbers above by heart, or keep this table on a second screen
