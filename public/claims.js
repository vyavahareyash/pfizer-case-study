// Neha Bansal's claims desk: the 07:00 run as a worklist grouped by the action the team must take,
// one decision card per item, "Why?" on every recommendation, and a live check for urgent emails.
const { h, api, num, date } = UI;
UI.nav("claims");

const OWNER = "Neha Bansal's claims team";
const GROUPS = [
  { id: "reject", title: "Confirm rejections", hint: "Policy says no credit note", tone: "bad" },
  { id: "person", title: "Needs a person", hint: "Something only a person can settle", tone: "warn" },
  { id: "eligible", title: "Ready to approve", hint: "All checks pass; approve the credit note", tone: "ok" },
  { id: "status", title: "Status queries", hint: "Answered from the claims register", tone: "info" },
  { id: "other", title: "Not a claim, or unreadable", hint: "Hand to a person to reply", tone: "warn" },
];
const ACTIONS = {
  reject: [{ id: "confirm", label: "Confirm rejection", primary: true }, { id: "override", label: "Override: approve", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  person: [{ id: "approve", label: "Approve after checking", needsReason: true, primary: true }, { id: "reject", label: "Reject", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  eligible: [{ id: "approve", label: "Approve credit note", primary: true }, { id: "override", label: "Override: reject", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  status: [{ id: "replied", label: "Reply sent", primary: true }, { id: "escalate", label: "Escalate", needsReason: true }],
  other: [{ id: "handled", label: "Handled", needsReason: true, primary: true }, { id: "escalate", label: "Escalate", needsReason: true }],
};

let run = null;
let items = [];
let selected = null;

api("/api/runs/claims/latest").then((r) => { run = r; build(); }).catch((err) => UI.$("detail").append(UI.errorBox(err)));

function build() {
  const res = run.result, s = res.summary;
  UI.$("runbar").replaceChildren(
    UI.fact("Scheduled run", `Daily 07:00 · emails ${date(s.received_from)} to ${date(s.received_to)}`),
    ...UI.runFacts(run.record));
  const v = s.lines_by_verdict;
  UI.$("tiles").replaceChildren(
    tile(s.emails, "emails read"), tile(s.claim_lines, "claim lines checked"),
    tile(v.REJECT, "to reject", "bad"), tile(v["NEEDS A PERSON"], "need a person", "warn"),
    tile(v.ELIGIBLE, "eligible", "ok"), tile(s.status_queries, "status queries"));
  items = [];
  for (const em of res.emails) {
    if (em.outcome === "CLAIM LINES") {
      em.lines.forEach((ln, i) => items.push({
        key: `claims:${em.email_id}:${i}`, group: { REJECT: "reject", "NEEDS A PERSON": "person", ELIGIBLE: "eligible" }[ln.verdict],
        email: em, line: ln, index: i,
      }));
    } else items.push({ key: `claims:${em.email_id}:email`, group: em.outcome === "STATUS" ? "status" : "other", email: em });
  }
  drawList();
  select(items.find((i) => i.group === "reject") || items[0]);
}

const tile = (n, lbl, cls = "") => h("div", { class: `tile ${cls}` }, h("div", { class: "num" }, num(n)), h("div", { class: "lbl" }, lbl));

function drawList() {
  UI.$("list").replaceChildren(...GROUPS.map((g) => {
    const mine = items.filter((i) => i.group === g.id);
    if (!mine.length) return null;
    const done = mine.filter((i) => UI.decision(i.key)).length;
    return h("div", {},
      h("div", { class: "group-head" }, h("div", {}, h("h3", {}, `${g.title} · ${mine.length}`), h("div", { class: "hint" }, g.hint)),
        h("span", { class: `pill tone-${g.tone}` }, `${done}/${mine.length} done`)),
      h("ul", { class: "items" }, mine.map((it) => h("li", {}, h("button", {
        class: `item${selected === it ? " active" : ""}`, onclick: () => select(it),
      },
        h("div", { class: "top" }, h("span", { class: "name" }, it.email.from_name),
          UI.decision(it.key) ? h("span", { class: "done" }, "✓ decided") : h("span", { class: "small muted" }, date(it.email.received_date))),
        h("div", { class: "sub" }, it.line
          ? `${it.email.email_id} · ${it.line.claim.batch_no} · ${num(it.line.claim.qty)} strips · ${it.line.claim.claim_type}`
          : `${it.email.email_id} · ${it.email.subject}`))))));
  }));
}

function select(it) {
  selected = it;
  drawList();
  UI.$("detail").replaceChildren(...detail(it, OWNER));
}

// ---------- detail (also used for live checks) ----------
function emailCard(em) {
  return h("section", { class: "card" },
    h("div", { class: "title-row" }, h("div", {}, h("div", { class: "eyebrow" }, `${em.email_id || "Live email"} · received ${date(em.received_date)}`),
      h("h2", { style: "font-size:16px" }, em.subject || "(no subject)"),
      h("div", { class: "small muted" }, `${em.from_name || ""} · ${em.stockist_code || "no stockist code from the mailbox"}`))),
    h("details", { open: true }, h("summary", { class: "small muted" }, "Email as received"), h("pre", { class: "block", style: "margin-top:8px" }, em.body)));
}

function clauses(checks) {
  const found = new Set();
  for (const c of checks) if (c.result !== "PASS") for (const m of c.reason.matchAll(/§\d+\.\d+/g)) found.add(m[0]);
  return found.size ? `CO-POL-014 ${[...found].join(", ")}` : "CO-POL-014 §5";
}

function detail(it, owner, live = false) {
  const em = it.email;
  const out = [emailCard(em)];
  if (it.line) out.push(lineCard(it, owner, live));
  else if (em.outcome === "STATUS") out.push(statusCard(it, owner, live));
  else out.push(personCard(it, owner, live));
  return out;
}

function lineCard(it, owner, live) {
  const ln = it.line, c = ln.claim, t = UI.tone(ln.verdict);
  const group = { REJECT: "reject", "NEEDS A PERSON": "person", ELIGIBLE: "eligible" }[ln.verdict];
  return h("article", { class: `verdict ${t}` },
    h("div", { class: "verdict-head" },
      h("div", {}, h("div", { class: "eyebrow" }, `Claim line ${it.index + 1} of ${it.email.lines.length}${live ? " · live check" : ""}`),
        h("div", { class: "verdict-label" }, ln.verdict),
        h("div", { class: "verdict-line" }, [c.batch_no, `${num(c.qty)} strips`, c.claim_type, c.invoice_ref || "no invoice ref"].join(" · "))),
      h("div", { class: "verdict-side" }, h("b", {}, clauses(ln.checks)), h("span", {}, `Decides: ${owner}`),
        h("button", { class: "btn small", onclick: () => whyLine(it) }, "Why? See the trace"))),
    h("div", { class: "verdict-body" },
      h("p", { class: "explanation" }, ln.explanation),
      h("span", { class: "by" }, UI.kindBadge(ln.explained_by === "model" ? "model" : "code"),
        ln.explained_by === "model" ? "Written by the model; every number checked against the results" : "Template from the check reasons"),
      ln.reading_notes?.length ? h("ul", { class: "notes" }, ln.reading_notes.map((n) => h("li", {}, n))) : null,
      UI.checks(ln.checks)),
    live ? null : UI.decisionBar(it.key, owner, ACTIONS[group], drawList));
}

function statusCard(it, owner, live) {
  const st = it.email.status || [];
  return h("article", { class: "verdict info" },
    h("div", { class: "verdict-head" }, h("div", {}, h("div", { class: "eyebrow" }, "Status query"), h("div", { class: "verdict-label" }, "ANSWER FROM THE REGISTER")),
      h("div", { class: "verdict-side" }, h("button", { class: "btn small", onclick: () => whyEmail(it) }, "Why? See the trace"))),
    h("div", { class: "verdict-body" }, st.map((s) => "claims" in s
      ? h("div", {}, h("b", {}, `Claims by ${s.stockist_code} on batch ${s.batch_no}: ${s.claims.length}`),
        UI.evidence(s.claims.map((c) => ({ source: "expiry_claims.csv", id: c.claim_no, values: c }))))
      : s.found
        ? h("div", {}, h("b", {}, `${s.claim_no}: ${s.status}`), UI.evidence([{ source: "expiry_claims.csv", id: s.claim_no, values: s }]))
        : h("div", { class: "callout warn" }, h("h3", {}, `Not found: ${s.claim_no}`), "This number is not in the claims register. Ask the stockist to confirm it."))),
    live ? null : UI.decisionBar(it.key, owner, ACTIONS.status, drawList));
}

function personCard(it, owner, live) {
  const em = it.email;
  return h("article", { class: "verdict warn" },
    h("div", { class: "verdict-head" }, h("div", {}, h("div", { class: "eyebrow" }, "Email"), h("div", { class: "verdict-label" }, "NEEDS A PERSON")),
      h("div", { class: "verdict-side" }, h("span", {}, `Decides: ${owner}`), h("button", { class: "btn small", onclick: () => whyEmail(it) }, "Why? See the trace"))),
    h("div", { class: "verdict-body" }, h("p", {}, "The email could not be turned into claim lines safely, so nothing was decided."),
      h("ul", { class: "notes" }, (em.problems || []).map((p) => h("li", {}, p)))),
    live ? null : UI.decisionBar(it.key, owner, ACTIONS.other, drawList));
}

// ---------- Why? ----------
const reading = (em) => em.read ? JSON.stringify(em.read, null, 2) : "No reading: the model was not called or failed.";

function whyLine(it) {
  const em = it.email, ln = it.line;
  UI.why({
    title: `${em.email_id || "Live email"} · line ${it.index + 1} · ${ln.claim.batch_no}`,
    subtitle: `${em.from_name || ""} · received ${date(em.received_date)}`,
    verdict: ln.verdict,
    model: [{ name: "Read the email into the claim form", prompt: "extract_claim", input: em.body, output: reading(em) }],
    explanation: ln.explanation, explainedBy: ln.explained_by, explainPrompt: "explain_claim",
    checks: ln.checks,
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
    explanation: em.outcome === "STATUS" ? "Answered by code from the claims register; no explanation needed." : (em.problems || []).join(" "),
    explainedBy: "template",
    checks: [],
    evidence: (em.status || []).flatMap((s) => "claims" in s
      ? s.claims.map((c) => ({ source: "expiry_claims.csv", id: c.claim_no, values: c }))
      : [{ source: "expiry_claims.csv", id: s.claim_no, values: s }]),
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
    out.replaceChildren(UI.loading("Reading the email and checking each line… (one model call to read, one per line to explain)"));
    try {
      const email = { received_date: when.value, stockist_code: code.value.trim(), subject: subject.value, body: body.value };
      const r = await api("/api/email", email);
      const em = { ...email, ...r, email_id: pick.value || "Live email", from_name: inbox.find((x) => x.email_id === pick.value)?.from_name || "Pasted email" };
      const parts = em.outcome === "CLAIM LINES"
        ? em.lines.map((ln, i) => lineCard({ email: em, line: ln, index: i }, OWNER, true))
        : [em.outcome === "STATUS" ? statusCard({ email: em }, OWNER, true) : personCard({ email: em }, OWNER, true)];
      out.replaceChildren(h("div", { class: "callout model" }, h("h3", {}, "Live check"),
        `${r.record.model_calls} model calls · ${r.record.seconds} s · $${r.record.tokens_and_cost.usd}. In daily use this email would appear in tomorrow's 07:00 run.`), ...parts);
    } catch (err) { out.replaceChildren(UI.errorBox(err)); } finally { go.disabled = false; }
  });
  box.replaceChildren(
    h("div", { class: "title-row" }, h("div", {}, h("div", { class: "eyebrow" }, "Urgent email"), h("h2", { style: "font-size:16px" }, "Check one now")),
      h("span", { class: "small muted" }, "Runs the same graph as the scheduled job, live")),
    h("div", { class: "stack", style: "gap:10px" }, pick, h("div", { class: "row" }, when, code), subject, body, h("div", { class: "row" }, go)), out);
});
