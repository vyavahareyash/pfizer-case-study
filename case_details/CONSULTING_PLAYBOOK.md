# Consulting Playbook: Patterns & Maps for Project Sankalp

Condensed from the FDE Academy study notes in `~/Documents/FDE/LMS Material/`, mapped onto this case.
This is a lens for reading the case, not a finding. Pfizer-specific maps below are **provisional** and
cite the interview pages (Doc 04 = CE-SNK-NOTE-01). Test every belief in `data/` before it becomes a fact.

| Source note | Where |
|---|---|
| Client Psychology (personas, one-level-above, four translations) | W1 |
| SPIN Discovery (trust ladder, funnel, mirror, People/Process/System) | W2 |
| RAPID Framework (discovery readout) | W3 |
| How Organizations Actually Buy AI (buying journey, readiness, rules vs model) | W5 |
| ShipRight discovery exercise + Discovery-to-RAPID template | W6 / W8 |
| PRD template (edge-case categories, AI and human behaviour) | W8 |
| LangGraph Returns Desk (graph shape for a returns desk) | W5 |

---

## 1. The discovery pipeline

```
SPIN interviews ──► Problem Definition Sheet ──► RAPID readout ──► PRD / architecture
(diverge: client      (internal: fears,           (converge: you       (only after
 talks, you listen)    blockers, evidence)          talk, client         sign-off)
                                                     confirms)
```

- Discovery is 10–20% of project time and decides more than half the outcome. Never past 20%.
- You are handed a **symptom**, not a problem. The mechanism is usually three questions behind it.
- **Sweep People, Process, System** before forming a hypothesis. Engineers default to "System".
- **Start one level above the request.** Restate the ask as a metric the business already tracks,
  then derive thresholds down from it.

**On this case:** the request is "an AI demand forecasting tool". One level above is the CFO's own
metric: "Expiry returns as a percentage of sales, back towards 1%" (Doc 04 p.1), plus fill rate.

---

## 2. Stakeholder map: four personas (+ noise)

| Persona | Holds | You need from them | Give them |
|---|---|---|---|
| **Sponsor** | Budget, scope, ROI | Scope, phase-2 funding, air cover with peers | Arithmetic: money saved, risk named |
| **Champion** | The daily pain; their KPI is bleeding | The real problem, access, push | Direction: what's next, what to unblock |
| **Blocker** | A veto (often compliance, data, or a rival framing) | Sign-off before the last gate | Co-authorship of guardrails, audit trail |
| **End user** | Adoption, the workflow as really done | Edge cases, real decision logic | Education, an honest account of what changes |
| *Noise* | Loud, urgent, sometimes useful numbers | Data for triangulation only | Don't adopt their root-cause framing |

Rules:
- Persona is not job title, and it **depends on how you frame the problem**. Your framing partly chooses your allies.
- The map is not cached: a champion whose mistake your system exposes becomes a blocker overnight.
- Peer-level obstruction is fought by the sponsor, not by you.
- Two fears appear in every AI engagement: **loss of control** and **loss of the job**. Log them as deployment risks, never as judgements of the person.

### Provisional map for Sankalp (verify; the panel = CFO, Head SC, NSM)

| Person | Likely persona | Stated agenda | Possible underlying fear | Evidence (Doc 04) |
|---|---|---|---|---|
| Rohan Mehta, CFO | Sponsor | Forecasting tool; expiry back to ~1% | Auditors raising the returns provision again | "One number going down..." p.1; vendor claims "30% better forecast accuracy" p.1 |
| Kavita Rao, Head SC | Champion (if framed as stock/expiry visibility) | See expiry risk early; S&OP shouldn't chase scheme spikes | Blamed for a planning failure that Sales drives | "I need to know where the stock is going to expire before it does." p.2 |
| Arjun Sethi, NSM | Blocker (on a scheme framing) | Keep schemes; blames supply chain | Losing schemes and the quarter-end lever | "Schemes are not the problem." p.2 |
| Neha Bansal, Controller CF | End user / champion (if framed as claims) | Settle 4,000 claim lines/yr with two people | Overload; duplicates she can't measure | "Four thousand lines a year, two people" p.2 |
| Vaishali Kapoor, Demand Planning | End user (forecast) | National forecast; allocation sheet splits it | Control over the forecast | "I do not measure accuracy by C&F." p.3 |
| Subhajit Banerjee, RDM East | Noise / triangulation | Transport is the East's problem | Blame for East damage claims | "In his view the bigger problem in the East is transport." p.3 |

Framing check: on a **claims-leakage** framing Neha is the champion and Arjun matters less; on a
**scheme-loading** framing Arjun is the blocker sitting on your panel.

---

## 3. SPIN: question order follows trust

| Rung | Asks about | Trust needed | Pfizer example (for the client Q&A thread) |
|---|---|---|---|
| **S**ituation | Structure, volume, workflow | None | How many claim lines per month reach Commercial Finance, and how is each checked today? |
| **P**roblem | Friction, limits | Some | When a claim's batch is not in your billing history, what happens to it? |
| **I**mplication | Cost in money, risk, time | Real | When a duplicate claim is credited, how is it found, and how much was recovered last year? |
| **N**eed-payoff | Value of fixing it, in their words | Earned | If every claim line were checked against primary sales before posting, what would that free up at month-end close? |

Techniques:
- **Funnel**: open → specific → closed, each answer supplying the vocabulary for the next question.
- **Mirror**: repeat their last few words as a question ("More than once?") to surface numbers no report holds.
- **The client states the value, never you.** A number you computed is an estimate; the same number in their words is a commitment.
- Close every conversation with: **"Who else should I be talking to about this?"**
- Good questions name their source document and what you will do with the answer (Reader's Guide §06).

---

## 4. Signal phrases: where the buried constraint hides

ShipRight's real problem sat behind plain phrases said at normal pace: "following morning", "I've been
told", "130 to 140 times a day". The pattern: **a first answer that sounds complete but isn't.**

Candidates in this case (each is a question for the data, not a finding):

| Phrase | Who, where | Why it is a signal | Test in |
|---|---|---|---|
| "They told us it was live in February and it went smoothly." | Kavita Rao on Hooghly's new WMS, Doc 04 p.2 | Second-hand assurance, like ShipRight's "I've been told"; followed by "Their KPIs are the best in the network." | `cnf_stock_snapshot.csv`, dispatch RSL for CF-E01 before/after Feb |
| "We set them in the FY25 planning review. The FY26 review should have happened in April 2025, but the team was pulled into the Cipla brand transition" (allocation shares) | Kavita Rao, Doc 04 p.1 | A static rule in a changing network | Allocation vs actual primary by CFA |
| Same batch claimed twice "more than once", "could not say how often" | Neha Bansal, Doc 04 p.2 | An unmeasured leak | Duplicate (stockist, batch) in `expiry_claims.csv` |
| "a few" short-dated complaints, "maybe one a month" | Subhajit Banerjee, Doc 04 p.3 | Directly contradicts Arjun Sethi (p.2) | RSL at dispatch to East stockists |
| "The approvals come in as an email that says 'approved'." | Neha Bansal, Doc 04 p.2 | Approval with no evidence attached | `claim_emails.csv` |
| "I do not measure accuracy by C&F." | Vaishali Kapoor, Doc 04 p.3 | The forecast the CFO wants to replace is never measured where stock actually expires | Forecast error by CFA, if the data allows |

---

## 5. Problem Definition Sheet (internal, never shown)

Fields from the ShipRight template. An empty field is a conversation you still owe.

| Field | What goes in |
|---|---|
| Client framing | The request as given ("AI demand forecasting tool before next quarter-end") |
| Discovery framing | Root problem with evidence, system names, constraint references |
| Symptoms and impact | What, to whom, how often, cost in INR |
| Root-cause chain | People → Process → System links, cause separated from noise |
| Success criteria | Measurable outcomes and thresholds; contract vs preference |
| Boundaries and constraints | Read-only extracts, LangGraph, no ERP write-back, deadline |
| Facts | Supported directly by documents or data rows |
| Assumptions and unknowns | Unverified items and the discovery still needed |
| Affected stakeholders | Who experiences, owns, funds, enables, blocks, uses |
| Decision to be made | What the SteerCo must decide after reading |
| Evidence gaps | Missing data that could change the definition |
| One-sentence problem | Final evidence-based statement |

---

## 6. RAPID readout (what the client signs)

| Field | Rule | Sankalp note |
|---|---|---|
| **R**equirements | Action + number, or it is a wish | "Every claim line checked against primary sales and batch master before CN" beats "faster claims" |
| **A**ssumptions | Unverified dependency; ID, owner, test; label VERIFIED / UNVERIFIED | Maps to Fact Book Q-rows |
| **P**riorities | MoSCoW. **Put the blocker's fear in Won't Have**, with the matching safeguard in Must Have | e.g. Won't: auto-posting CNs or ERP write-back. Must: a named person approves anything that moves money or stock |
| **I**mplications | The metric baseline, the attribution method, and who owns the freed hours | Baseline: expiry % of sales, Claim-to-CN TAT (QBR: 44–47 days vs policy 30) |
| **D**ependencies | One client-side owner and one due date each | Client Q&A thread answers, data extracts |

Scope rule: a risk becomes a "scope change" only after you have logged it as an assumption or dependency.
Timeline slips have three causes (scope creep, client dependency, your estimate); only the last is yours.

---

## 7. Readiness and the buying journey

**Buying journey:** Awareness → Evaluation → Pilot → Scale → BAU. Each stage dies differently
(no owner / no KPI / clean sample data only / gatekeepers meet it late / nobody funds the run).

**Four readiness scores, 1–5. The lowest sets the pace; never average.**
Below 3 = fix foundations, 3 to below 4 = pilot, 4–5 = scale. Write evidence next to every score.

| Dimension | Sankalp evidence to weigh |
|---|---|
| Tech capability | SAP extracts available; no live integration |
| Data maturity | Primary visible; **secondary sales invisible**, DMS pilot (2023) abandoned |
| Change appetite | CFO mandate; Sales defends schemes |
| Budget and sign-off | CFO office; SteerCo |

Use this when giving your **view on the CFO's ask**: a demand-forecasting tool runs on the dimension
with the weakest evidence (no secondary sales). Whether that makes it the wrong first step is for the data to show.

**Build / buy / partner:** the CFO's vendor demand-sensing tool ("30% better forecast accuracy") is the
"buy" option. Score it on feasibility, total cost and velocity like any other.

---

## 8. Rules vs model (matches the project brief's split)

| Use | When |
|---|---|
| Deterministic rules | Clear right and wrong: windows, caps, joins, sums, routing |
| LLM | Ambiguity: messy stockist email → fields, classification, plain-language explanation |
| Hybrid | Model wrapped in rule guardrails; keep validator and executor permissions separate |

Agent roles if needed: orchestrator, validator, communicator, executor. The executor does not communicate;
the communicator does not validate.

Graph shape (Returns Desk deck): a chain runs the same steps for every input; when the next step depends
on the message, use a conditional edge. Lookups go in a capped tool loop.

---

## 9. Talking to the panel

**One fact, four translations.** Each update = fact → so-what in that person's metric → now-what (the
specific ask). Example shape:

| Persona | So-what | Now-what |
|---|---|---|
| Sponsor (CFO) | INR protected per year, method shown | Approve phase-2 scope |
| Champion | Where the expiry risk sits, by CFA and SKU | Data or process access needed |
| Blocker (NSM) | What the tool does **not** decide about schemes | Co-own the scheme guardrail |
| End user | Lines they no longer check by hand; what still routes to them | How they resolve "needs a person" cases |

---

## 10. Edge-case categories (for the check set and "fail on purpose")

From the PRD template, one scenario per category:

| Category | Example shape on this case |
|---|---|
| Empty | Claim with a blank batch or a batch not in `batch_master` |
| Error | Malformed date or quantity in a claim email |
| Boundary | Claim exactly on day 90 after expiry; quantity equal to the invoiced quantity |
| Concurrent | Same stockist + batch claimed twice |
| Permission | Claim needing approval above a threshold, with only an email saying "approved" |

---

## 11. Traps to avoid

- **Solving the request instead of the problem** (ShipRight: AI routing vs stale data; steel plant: barge scheduling vs four walkie-talkies).
- **Adopting a noise stakeholder's framing.** Use their numbers for triangulation, not their root cause.
- **Averaging readiness scores.**
- **Supplying the value number yourself** instead of anchoring it to the client's words or the data.
- **A requirement without a number**, or a dependency without an owner and date.
- **Reporting activity instead of an ask.** Every update ends in a now-what.
