// Neha Bansal's claims desk: the 07:00 run as a focus queue. Sidebar: progress and the worklist grouped by action.
// Centre: one decision. Right: how the system got there (model steps purple, code steps blue).
const { h, api, num, date } = UI;
UI.nav("claims");
document.querySelector(".page-head").after(UI.guide("claims", {
  what: "Stockists email claims for expired, near-expiry, broken or short-supplied stock. Every morning at 07:00 this desk reads the "
    + "new claim emails and checks each claim line against the expiry-claims policy (CO-POL-014), so the team starts from a "
    + "recommendation with its reasons instead of a blank inbox.",
  steps: [
    "The model reads each email and copies the claim into a fixed form: batch, quantity, invoice. It decides nothing.",
    "Code checks every line against the sales and claims records: stockist, batch and expiry, claim window, quantity supplied, earlier claims, invoice.",
    "Code gives each line a verdict: Reject, Needs a person, or Ready to approve, with the policy clause behind it.",
  ],
  you: [
    "Open a group on the left, starting with Confirm rejections, and pick a claim.",
    "Press Show original email to see what the stockist wrote, then read the reasons.",
    "Confirm, override or escalate. Nothing is sent to SAP. To try any email yourself, press Check one now.",
  ],
}));

const OWNER = "Neha Bansal's claims team";
const GROUPS = [
  { id: "reject", title: "Confirm rejections", tone: "bad" },
  { id: "person", title: "Needs a person", tone: "warn" },
  { id: "eligible", title: "Ready to approve", tone: "ok" },
  { id: "status", title: "Status queries", tone: "info" },
  { id: "other", title: "Not a claim", tone: "warn" },
];
const GROUP_OF = { REJECT: "reject", "NEEDS A PERSON": "person", ELIGIBLE: "eligible" };
const ACTIONS = {
  reject: [{ id: "confirm", label: "Confirm rejection", primary: true }, { id: "override", label: "Override", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  person: [{ id: "approve", label: "Approve after checking", needsReason: true, primary: true }, { id: "reject", label: "Reject", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  eligible: [{ id: "approve", label: "Approve credit note", primary: true }, { id: "override", label: "Override", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  status: [{ id: "replied", label: "Reply sent", primary: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  other: [{ id: "handled", label: "Handled", needsReason: true, primary: true }, { id: "escalate", label: "Escalate", needsReason: true }],
};
const DECIDED_BY_RULE = {
  REJECT: "A failed rule means no credit note",
  "NEEDS A PERSON": "No rule failed, but something only a person can settle",
  ELIGIBLE: "Every rule passed",
};

let run = null;
let items = [];
let selected = null;

api("/api/runs/claims/latest").then((r) => { run = r; build(); }).catch((err) => UI.$("detail").append(UI.errorBox(err)));

function build() {
  const s = run.result.summary;
  UI.$("runline").replaceChildren(UI.runLine(run.record, `Daily 07:00 run · emails ${date(s.received_from)} to ${date(s.received_to)}`));
  items = [];
  for (const em of run.result.emails) {
    if (em.outcome === "CLAIM LINES") em.lines.forEach((ln, i) => items.push({ key: `claims:${em.email_id}:${i}`, group: GROUP_OF[ln.verdict], email: em, line: ln, index: i }));
    else items.push({ key: `claims:${em.email_id}:email`, group: em.outcome === "STATUS" ? "status" : "other", email: em });
  }
  drawList();
  select(items.find((i) => i.group === "reject") || items[0]);
}

function drawList() {
  UI.$("list").replaceChildren(...UI.worklist("Today's worklist", GROUPS.map((g) => ({
    title: g.title, tone: g.tone,
    items: items.filter((i) => i.group === g.id).map((it) => ({
      name: it.email.from_name, sub: it.line ? `${it.line.claim.batch_no} · ${num(it.line.claim.qty)} strips` : it.email.subject,
      active: selected === it, done: !!UI.decision(it.key), onclick: () => select(it),
    })),
  }))));
}

function select(it) {
  selected = it;
  drawList();
  UI.$("detail").replaceChildren(focusFor(it));
  UI.$("tl").replaceChildren(timelineFor(it));
}

// ---------- centre: one decision ----------
function clauses(checks) {
  const found = new Set();
  for (const c of checks) if (c.result !== "PASS") for (const m of c.reason.matchAll(/§\d+\.\d+/g)) found.add(m[0]);
  return [...found].join(" · ");
}

function focusFor(it, live = false) {
  const em = it.email;
  const eyebrow = `${em.email_id || "Live email"} · received ${date(em.received_date)}${live ? " · live check" : ""}`;
  if (it.line) {
    const ln = it.line, c = ln.claim;
    return UI.focus({
      eyebrow, verdict: ln.verdict, clause: clauses(ln.checks), source: em.body,
      title: `${em.from_name} · ${c.batch_no} · ${num(c.qty)} strips`,
      sub: `${c.claim_type} · ${c.invoice_ref || "no invoice reference"}${em.lines.length > 1 ? ` · line ${it.index + 1} of ${em.lines.length}` : ""}`,
      explanation: ln.explanation, checks: ln.checks,
      actions: live ? null : UI.decisionBar(it.key, OWNER, ACTIONS[GROUP_OF[ln.verdict]], () => { drawList(); UI.$("tl").replaceChildren(timelineFor(it)); }),
      links: [["Full trace", () => whyLine(it)]],
    });
  }
  if (em.outcome === "STATUS") {
    return UI.focus({
      eyebrow, verdict: "STATUS", title: `${em.from_name} asks about a claim`, sub: em.subject, source: em.body,
      extra: statusAnswer(em),
      actions: live ? null : UI.decisionBar(it.key, OWNER, ACTIONS.status, drawList),
      links: [["Full trace", () => whyEmail(it)]],
    });
  }
  return UI.focus({
    eyebrow, verdict: "NEEDS A PERSON", title: em.subject || "(no subject)", sub: `${em.from_name} · ${em.stockist_code || "no stockist code"}`, source: em.body,
    explanation: "This email could not be turned into claim lines safely, so nothing was decided.",
    extra: h("ul", { class: "notes" }, (em.problems || []).map((p) => h("li", {}, p))),
    actions: live ? null : UI.decisionBar(it.key, OWNER, ACTIONS.other, drawList),
    links: [["Full trace", () => whyEmail(it)]],
  });
}

function statusAnswer(em) {
  return h("div", { class: "stack", style: "gap:10px" }, (em.status || []).map((s) => "claims" in s
    ? h("div", { class: "callout" }, h("h3", {}, `${s.claims.length} claim${s.claims.length === 1 ? "" : "s"} by ${s.stockist_code} on batch ${s.batch_no}`),
      UI.evidence(s.claims.map((c) => ({ source: "expiry_claims.csv", id: c.claim_no, values: c }))))
    : s.found
      ? h("div", { class: "callout ok" }, h("h3", {}, `${s.claim_no} is ${s.status}`), h("div", { class: "small" },
        [s.credit_note_no && `Credit note ${s.credit_note_no}`, s.credit_note_date && `on ${date(s.credit_note_date)}`, `claimed ${date(s.claim_date)}`].filter(Boolean).join(" · ")))
      : h("div", { class: "callout warn" }, h("h3", {}, `Not found: ${s.claim_no}`), "This number is not in the claims register. Ask the stockist to confirm it.")));
}

// ---------- right: how we got here ----------
function readStep(em) {
  if (!em.read) return { kind: "model", title: "Model could not read the email", detail: (em.problems || []).join(" ") };
  const n = em.read.lines?.length || 0;
  const what = em.read.kind === "claim" ? `${n} claim line${n === 1 ? "" : "s"}` : em.read.kind === "status_query" ? "a status query" : "not a claim";
  return { kind: "model", title: "Model read the email", detail: `Found ${what}; copied text only, no conversions` };
}

const youStep = (it) => UI.youStep(it.key, "You");

function timelineFor(it) {
  const em = it.email;
  if (it.line) {
    const ln = it.line;
    return UI.timeline([
      readStep(em),
      { kind: "code", title: "Code verified the reading", detail: ln.reading_notes?.length ? ln.reading_notes.join("; ") : "Every field found in the email; patterns agree on the batch" },
      { kind: "code", title: `Code ran ${ln.checks.length} checks`, detail: UI.checkCounts(ln.checks) },
      { kind: "code", title: `Code decided: ${ln.verdict.toLowerCase()}`, detail: DECIDED_BY_RULE[ln.verdict] },
      UI.explainStep(ln.explained_by),
      youStep(it),
    ]);
  }
  if (em.outcome === "STATUS") {
    return UI.timeline([readStep(em), { kind: "code", title: "Code looked it up", detail: "Claims register (expiry_claims.csv); never guessed" }, youStep(it)]);
  }
  return UI.timeline([readStep(em), { kind: "code", title: "Code stopped here", detail: (em.problems || []).join(" ") }, youStep(it)]);
}

// ---------- full trace (drawer) ----------
const reading = (em) => (em.read ? JSON.stringify(em.read, null, 2) : "No reading: the model was not called or failed.");

function whyLine(it) {
  const em = it.email, ln = it.line;
  UI.why({
    title: `${em.email_id || "Live email"} · ${ln.claim.batch_no}`, subtitle: `${em.from_name || ""} · received ${date(em.received_date)}`,
    verdict: ln.verdict,
    model: [{ name: "Read the email into the claim form", prompt: "extract_claim", input: em.body, output: reading(em) }],
    explanation: ln.explanation, explainedBy: ln.explained_by, explainPrompt: "explain_claim", checks: ln.checks,
    guards: [
      ["ok", "Every field the model copied (batch, quantity, expiry, invoice) was found in the email text."],
      ["ok", "The pattern reader found the same batch numbers as the model."],
      ...(ln.reading_notes || []).map((n) => ["ok", `Converted in code, not by the model: ${n}.`]),
      ["ok", `Claim type set by code from the dates: ${ln.claim.claim_type}.`],
      UI.numberGuard(ln.explained_by),
      ["ok", "Email text is treated as data: the model only fills the form, code makes every decision."],
    ],
    trace: [...(em.trace || []), ...(ln.trace || [])], record: em.record || run?.record,
  });
}

function whyEmail(it) {
  const em = it.email;
  UI.why({
    title: `${em.email_id || "Live email"} · ${em.outcome}`, subtitle: em.subject,
    verdict: em.outcome === "STATUS" ? "STATUS" : "NEEDS A PERSON",
    model: [{ name: "Read the email into the form", prompt: "extract_claim", input: em.body, output: reading(em) }],
    explanation: em.outcome === "STATUS" ? "Answered by code from the claims register." : (em.problems || []).join(" "), explainedBy: "template",
    checks: [],
    evidence: (em.status || []).flatMap((s) => "claims" in s ? s.claims.map((c) => ({ source: "expiry_claims.csv", id: c.claim_no, values: c })) : [{ source: "expiry_claims.csv", id: s.claim_no, values: s }]),
    guards: em.problems?.length ? em.problems.map((p) => ["warn", `Stopped here: ${p}`]) : [["ok", "Claim numbers copied by the model were found in the email."]],
    trace: em.trace, record: em.record || run?.record,
  });
}

// ---------- check one now (live) ----------
UI.$("now-toggle").addEventListener("click", async () => {
  const box = UI.$("now");
  box.hidden = !box.hidden;
  if (box.hidden || box.dataset.ready) return;
  box.dataset.ready = "1";
  const inbox = await api("/api/emails").catch(() => []);
  const pick = h("select", { class: "input", "aria-label": "Email from the inbox" },
    h("option", { value: "" }, "Paste an email below, or pick one from the inbox…"),
    inbox.map((e) => h("option", { value: e.email_id }, `${e.email_id} · ${e.from_name} · ${e.subject}`)));
  const when = h("input", { type: "date", value: "2026-10-16", "aria-label": "Received on" });
  const code = h("input", { placeholder: "Stockist code (blank if unknown)", "aria-label": "Stockist code" });
  const subject = h("input", { placeholder: "Subject", "aria-label": "Subject" });
  const body = h("textarea", { rows: 5, placeholder: "Email text", "aria-label": "Email text" });
  pick.addEventListener("change", () => {
    const e = inbox.find((x) => x.email_id === pick.value);
    if (e) { when.value = e.received_date; code.value = e.stockist_code; subject.value = e.subject; body.value = e.body; }
  });
  const out = h("div", { class: "stack" });
  const go = h("button", { class: "btn primary" }, "Check now");
  go.addEventListener("click", async () => {
    if (!body.value.trim()) return body.focus();
    go.disabled = true;
    out.replaceChildren(UI.loading("Reading the email and checking each line…"));
    try {
      const email = { received_date: when.value, stockist_code: code.value.trim(), subject: subject.value, body: body.value };
      const r = await api("/api/email", email);
      const em = { ...email, ...r, email_id: pick.value || "Live email", from_name: inbox.find((x) => x.email_id === pick.value)?.from_name || "Pasted email" };
      const its = em.outcome === "CLAIM LINES" ? em.lines.map((ln, i) => ({ email: em, line: ln, index: i, key: `live:${i}` })) : [{ email: em, key: "live" }];
      out.replaceChildren(h("p", { class: "small muted" }, `Live: ${r.record.model_calls} model calls · ${r.record.seconds} s · $${r.record.tokens_and_cost.usd}. In daily use this email would be in tomorrow's 07:00 run.`),
        ...its.map((it) => h("div", { class: "ws", style: "min-height:0" }, h("div", { class: "ws-detail", style: "grid-column:1 / span 2" }, focusFor(it, true)), h("div", { class: "ws-tl" }, timelineFor(it)))));
    } catch (err) { out.replaceChildren(UI.errorBox(err)); } finally { go.disabled = false; }
  });
  box.replaceChildren(
    h("div", { class: "title-row" }, h("h2", { style: "font-size:16px" }, "Check one email now"), h("span", { class: "small muted" }, "Same graph as the scheduled run, live")),
    h("div", { class: "stack", style: "gap:10px" }, pick, h("div", { class: "row" }, when, code), subject, body, h("div", { class: "row" }, go)), out);
});
