// Claims Desk: inbox → check one email → process trace + one verdict card per claim line.
// Plain DOM, no framework. Every value from the server is written with textContent (never innerHTML).

const $ = (id) => document.getElementById(id);

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

const NODE_LABEL = {
  extract_claim: "Read email",
  verify_extraction: "Verify reading",
  check_lines: "Check claim lines",
  lookup_claim: "Look up claim",
  check_stockist: "Stockist",
  check_batch: "Batch & expiry",
  check_window: "Claim window",
  check_quantity: "Quantity vs supplied",
  check_earlier_claims: "Earlier claims",
  check_invoice: "Invoice",
  decide: "Decide",
  explain: "Explain",
  guard_explanation: "Number guard",
};
const CHECK_LABEL = {
  stockist: "Stockist known",
  batch: "Batch & expiry",
  window: "Claim window",
  quantity: "Quantity vs supplied",
  earlier_claims: "Earlier claims",
  invoice: "Invoice",
};
const VERDICT_TONE = { ELIGIBLE: "ok", "NEEDS A PERSON": "warn", REJECT: "bad" };
const OWNER = "Decision: Neha Bansal's claims team (Commercial Finance)";

let inbox = [];
let selected = null; // the email object being shown
const results = new Map(); // email_id → result, so going back to an email shows its last check

// ---------- API ----------
async function api(path, body) {
  const res = await fetch(path, body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : {});
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join("; ") : data.detail || data.error;
    throw new Error(detail || `Server returned ${res.status}`);
  }
  return data;
}

// ---------- Inbox ----------
function summaryTag(r) {
  if (!r) return null;
  if (r.outcome === "CLAIM LINES") {
    const worst = ["REJECT", "NEEDS A PERSON", "ELIGIBLE"].find((v) => r.lines.some((l) => l.verdict === v));
    const tone = { REJECT: "pill-warn", "NEEDS A PERSON": "pill-warn", ELIGIBLE: "pill-ok" }[worst];
    return h("span", { class: `pill ${tone} inbox-tag` }, `${r.lines.length} line${r.lines.length > 1 ? "s" : ""} · ${worst.toLowerCase()}`);
  }
  if (r.outcome === "STATUS") return h("span", { class: "pill pill-ok inbox-tag" }, "status query");
  return h("span", { class: "pill pill-warn inbox-tag" }, "needs a person");
}

function renderInbox() {
  const q = $("filter").value.trim().toLowerCase();
  const items = inbox.filter((e) =>
    !q || [e.from_name, e.stockist_code, e.subject, e.body, e.email_id].join(" ").toLowerCase().includes(q));
  $("inbox-list").replaceChildren(
    ...(items.length ? items.map((e) => h("li", {},
      h("button", {
        class: `inbox-item${selected && selected.email_id === e.email_id ? " active" : ""}`,
        onclick: () => openEmail(e),
      },
        h("div", { class: "inbox-row" },
          h("span", { class: "inbox-from" }, e.from_name),
          h("span", { class: "inbox-date" }, fmtDate(e.received_date))),
        h("div", { class: "inbox-subject" }, `${e.email_id} · ${e.subject}`),
        summaryTag(results.get(e.email_id)),
      ))) : [h("li", { class: "muted pad" }, "No emails match.")]));
}

function fmtDate(iso) {
  if (!iso) return "";
  return new Date(iso + "T00:00:00").toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

// ---------- Email view ----------
function showMode(mode) {
  document.querySelectorAll(".tab").forEach((t) => {
    const on = t.dataset.mode === mode;
    t.classList.toggle("active", on);
    t.setAttribute("aria-selected", on);
  });
  $("paste").hidden = mode !== "paste";
  if (mode === "paste") {
    $("empty").hidden = true;
    $("email").hidden = true;
    clearResults();
  } else if (!selected) {
    $("empty").hidden = false;
  } else {
    openEmail(selected);
  }
}

function openEmail(e) {
  selected = e;
  $("empty").hidden = true;
  $("paste").hidden = true;
  $("email").hidden = false;
  $("email-subject").textContent = e.subject || "(no subject)";
  $("email-from").textContent = [e.from_name, e.stockist_code || "no stockist code", fmtDate(e.received_date), e.email_id]
    .filter(Boolean).join(" · ");
  $("email-body").textContent = e.body;
  renderInbox();
  const r = results.get(e.email_id);
  r ? renderResult(r) : clearResults();
}

function clearResults() {
  $("process").hidden = true;
  $("results").replaceChildren();
}

async function runCheck(e) {
  const btn = $("run");
  btn.disabled = true;
  btn.textContent = "Checking…";
  renderPending();
  try {
    const r = await api("/api/email", {
      received_date: e.received_date, stockist_code: e.stockist_code || "", subject: e.subject || "", body: e.body,
    });
    if (e.email_id) results.set(e.email_id, r);
    if (selected === e) renderResult(r);
    renderInbox();
  } catch (err) {
    renderError(err);
  } finally {
    btn.disabled = false;
    btn.textContent = "Check again";
  }
}

// ---------- Process ----------
function stepEl(t, pending = false) {
  return h("li", { class: `step${pending ? " pending" : ""}` },
    h("span", { class: "step-name" }, NODE_LABEL[t.node] || t.node),
    h("span", { class: "step-meta" },
      h("span", { class: `kind kind-${t.kind}` }, t.kind),
      pending ? "running" : `${t.ms} ms`),
    !pending && t.outcome ? h("span", { class: "step-outcome" }, t.outcome) : null);
}

function lineSteps(trace) {
  const checks = trace.filter((t) => t.node.startsWith("check_"));
  const rest = trace.filter((t) => !t.node.startsWith("check_"));
  return [
    h("li", { class: "step-group" },
      h("span", { class: "step-group-label" }, "Six checks in parallel"),
      h("ol", { class: "steps" }, checks.map((t) => stepEl(t)))),
    ...rest.flatMap((t) => [h("li", { class: "arrow", "aria-hidden": "true" }, "→"), stepEl(t)]),
  ];
}

function renderPending() {
  $("process").hidden = false;
  $("process-meta").textContent = "Running…";
  const p = (node, kind) => stepEl({ node, kind }, true);
  $("steps").replaceChildren(
    p("extract_claim", "model"), h("li", { class: "arrow" }, "→"),
    p("verify_extraction", "code"), h("li", { class: "arrow" }, "→"),
    p("check_lines", "code"), h("li", { class: "arrow" }, "→"),
    p("decide", "code"), h("li", { class: "arrow" }, "→"),
    p("explain", "model"), h("li", { class: "arrow" }, "→"),
    p("guard_explanation", "code"));
  $("results").replaceChildren(h("div", { class: "callout" }, h("p", { class: "muted" },
    "Reading the email and checking each line against the data pack…")));
}

function renderProcess(r) {
  $("process").hidden = false;
  const ms = r.trace.reduce((a, t) => a + t.ms, 0);
  $("process-meta").textContent = `${r.model_calls} model call${r.model_calls === 1 ? "" : "s"} · ${(ms / 1000).toFixed(1)} s`;
  const top = r.trace.flatMap((t, i) => [i ? h("li", { class: "arrow", "aria-hidden": "true" }, "→") : null, stepEl(t)]);
  const lines = r.lines.map((l, i) => h("li", { class: "step-group", style: "flex-basis:100%" },
    h("span", { class: "step-group-label" }, `Line ${i + 1} · ${l.claim.batch_no}`),
    h("ol", { class: "steps" }, lineSteps(l.trace))));
  $("steps").replaceChildren(...top, ...lines);
}

// ---------- Results ----------
function renderResult(r) {
  renderProcess(r);
  const out = [];
  if (r.problems.length) {
    out.push(h("div", { class: "callout warn" },
      h("h3", {}, "Needs a person"),
      h("p", {}, "The email could not be turned into claim lines safely. Nothing has been decided."),
      h("ul", {}, r.problems.map((p) => h("li", {}, p))),
      h("p", { class: "small muted" }, OWNER)));
  }
  if (r.outcome === "STATUS") out.push(...r.status.map(statusCard));
  if (r.lines.length) {
    out.push(h("div", { class: "section-label" }, `${r.lines.length} claim line${r.lines.length > 1 ? "s" : ""}`));
    out.push(...r.lines.map(lineCard));
  }
  $("results").replaceChildren(...out);
}

function clauses(line) {
  const found = new Set();
  for (const c of line.checks) if (c.result !== "PASS") for (const m of c.reason.matchAll(/§\d+\.\d+/g)) found.add(m[0]);
  return found.size ? `CO-POL-014 ${[...found].join(", ")}` : "CO-POL-014 §5";
}

function lineCard(l) {
  const c = l.claim;
  const tone = VERDICT_TONE[l.verdict] || "warn";
  return h("article", { class: `verdict ${tone}` },
    h("div", { class: "verdict-head" },
      h("div", {},
        h("div", { class: "verdict-label" }, l.verdict),
        h("div", { class: "verdict-line" },
          [c.batch_no, `${c.qty} strips`, c.claim_type, c.invoice_ref || "no invoice ref"].join(" · "))),
      h("div", { class: "verdict-side" },
        h("span", { class: "clause" }, clauses(l)),
        h("span", {}, OWNER))),
    h("div", { class: "verdict-body" },
      h("p", { class: "explanation" }, l.explanation),
      h("span", { class: "by" },
        h("span", { class: `kind kind-${l.explained_by === "model" ? "model" : "code"}` }, l.explained_by),
        l.explained_by === "model"
          ? "Written by the model; every number checked against the results"
          : "Template from the check reasons (model text not used)"),
      l.reading_notes.length ? h("ul", { class: "notes" }, l.reading_notes.map((n) => h("li", {}, n))) : null,
      h("div", { class: "checks" }, l.checks.map(checkRow))));
}

function checkRow(c) {
  const ev = c.evidence || [];
  return h("details", { class: "check" },
    h("summary", {},
      h("span", { class: `dot ${c.result}`, title: c.result }),
      h("span", { class: "check-name" }, CHECK_LABEL[c.check] || c.check),
      h("span", { class: "check-reason" }, c.reason),
      h("span", { class: "check-count" }, ev.length ? `${ev.length} row${ev.length > 1 ? "s" : ""}` : "no rows")),
    h("div", { class: "evidence" }, ev.length ? evidenceTable(ev) : h("p", { class: "muted small" },
      "No matching rows in the data pack.")));
}

function evidenceTable(rows) {
  return h("table", {},
    h("thead", {}, h("tr", {}, h("th", {}, "Source"), h("th", {}, "Row"), h("th", {}, "Values used"))),
    h("tbody", {}, rows.map((r) => h("tr", {},
      h("td", {}, r.source),
      h("td", {}, h("code", {}, r.id)),
      h("td", {}, Object.entries(r.values).filter(([k, v]) => v !== null && v !== "" && k !== "found")
        .map(([k, v]) => `${k.replaceAll("_", " ")}: ${v}`).join(" · "))))));
}

function statusCard(s) {
  if ("claims" in s) { // asked by stockist + batch, no claim number
    return h("div", { class: `callout ${s.claims.length ? "ok" : "warn"}` },
      h("h3", {}, s.claims.length ? `Claims on batch ${s.batch_no}` : `Not found: no claim on batch ${s.batch_no}`),
      s.claims.length ? evidenceTable(s.claims.map((c) => ({ source: "expiry_claims.csv", id: c.claim_no, values: c })))
        : h("p", {}, `The register has no claim from ${s.stockist_code || "this sender"} on this batch.`));
  }
  if (!s.found) {
    return h("div", { class: "callout warn" },
      h("h3", {}, `Not found: ${s.claim_no}`),
      h("p", {}, "This claim number is not in the claims register. Ask the stockist to confirm it."));
  }
  return h("div", { class: "callout ok" },
    h("h3", {}, `${s.claim_no}: ${s.status}`),
    evidenceTable([{ source: "expiry_claims.csv", id: s.claim_no, values: s }]));
}

function renderError(err) {
  $("process-meta").textContent = "Stopped";
  $("results").replaceChildren(h("div", { class: "callout bad" },
    h("h3", {}, "Something went wrong"),
    h("p", {}, err.message),
    h("p", { class: "small" }, "Nothing was decided. Try again, or check /api/health and the server logs.")));
}

// ---------- Wire up ----------
$("filter").addEventListener("input", renderInbox);
document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => showMode(t.dataset.mode)));
$("run").addEventListener("click", () => selected && runCheck(selected));
$("paste-form").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const f = Object.fromEntries(new FormData(ev.target));
  selected = { ...f, from_name: "Pasted email" };
  $("paste").hidden = true;
  openEmail(selected);
  runCheck(selected);
});
$("paste-form").received_date.valueAsDate = new Date();

api("/api/health").then((hl) => {
  $("health").className = `pill ${hl.model_key_set ? "pill-ok" : "pill-warn"}`;
  $("health").textContent = hl.model_key_set ? "Model connected" : "Model off · checks still run";
}).catch(() => { $("health").className = "pill pill-warn"; $("health").textContent = "Server unreachable"; });

api("/api/emails").then((list) => {
  inbox = list;
  renderInbox();
  // ?email=EML-017 opens and checks that email: a shareable link to one case.
  const linked = inbox.find((e) => e.email_id === new URLSearchParams(location.search).get("email"));
  if (linked) { openEmail(linked); runCheck(linked); }
})
  .catch((err) => $("inbox-list").replaceChildren(h("li", { class: "pad" }, `Could not load the inbox: ${err.message}`)));
