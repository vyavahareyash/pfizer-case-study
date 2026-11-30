// Scenario Lab: the agreed check set. Opens on the last saved lab run (instant, no model cost); run any
// selection live, one request per scenario, and open any result for expected vs actual and the trace.
const { h, api, num, dateTime } = UI;
UI.nav("lab");
UI.$("controls").before(UI.guide("lab", {
  what: "This page shows how far the tool can be trusted. Each scenario is a test case: an input such as a claim email, and the "
    + "result a person agreed by hand. The page sends it through the same code the three screens use and compares the two.",
  steps: [
    "The page opens on the last saved run of every scenario, so the score at the top shows at once with no model cost.",
    "Running a scenario sends it through the real code again, live, one at a time.",
    "Scenarios marked simulated (F-) swap in a fake model that fails on purpose, to show the guards catching it.",
  ],
  you: [
    "Narrow the list with the dropdowns: part, category or result.",
    "Tick the scenarios you want and press Run selected, or press Run shown, live for everything in the list.",
    "Press Open on any row to compare the expected and actual results and see how the tool got there.",
  ],
}));

const PARTS = { A: "A · Claims", F: "Failures (simulated)", B: "B · Allocation", C: "C · Schemes" };
let catalog = [];
const results = new Map(); // id → result
let source = "";
let savedRecord = null;
const chosen = new Set();
const filter = { part: "", category: "", status: "" };
let running = false;

const emails = new Map(); // email_id → email, so email scenarios can show the text the model was given
Promise.all([api("/api/scenarios"), api("/api/runs/scenarios/latest").catch(() => null), api("/api/emails").catch(() => [])]).then(([cat, saved, inbox]) => {
  catalog = cat;
  inbox.forEach((e) => emails.set(e.email_id, e));
  if (saved) {
    saved.result.results.forEach((r) => results.set(r.id, r));
    source = `Saved lab run · ${dateTime(saved.record.generated_at)} · ${saved.record.model_calls} model calls · $${saved.record.tokens_and_cost.usd}`;
    savedRecord = saved.record;
  }
  const p = new URLSearchParams(location.search).get("part");
  if (p) filter.part = p;
  controls();
  draw();
}).catch((err) => UI.$("table").append(UI.errorBox(err)));

function score() {
  const agreed = catalog.filter((c) => c.agreed);
  const ran = agreed.map((c) => results.get(c.id)).filter((r) => r && (r.status === "PASS" || r.status === "FAIL"));
  const pass = ran.filter((r) => r.status === "PASS").length;
  const ok = pass === ran.length && ran.length > 0;
  UI.$("score").replaceChildren(h("div", { class: `tile ${ok ? "ok" : "bad"}`, style: "min-width:230px" },
    h("div", { class: "num" }, `${pass} / ${ran.length}`), h("div", { class: "lbl" }, `agreed scenarios pass · ${agreed.length} agreed in total`),
    h("div", { class: "small muted", style: "margin-top:4px" }, source)));
}

function controls() {
  const sel = (key, opts, lbl) => {
    const s = h("select", { class: "input", "aria-label": lbl }, h("option", { value: "" }, `All ${lbl}`), opts.map(([v, t]) => h("option", { value: v }, t)));
    s.value = filter[key];
    s.addEventListener("change", () => { filter[key] = s.value; draw(); });
    return s;
  };
  const cats = [...new Set(catalog.map((c) => c.category))].sort().map((c) => [c, c]);
  UI.$("controls").replaceChildren(h("div", { class: "row" },
    h("div", { style: "width:200px" }, sel("part", Object.entries(PARTS), "parts")),
    h("div", { style: "width:170px" }, sel("category", cats, "categories")),
    h("div", { style: "width:150px" }, sel("status", [["PASS", "Passed"], ["FAIL", "Failed"], ["", "–"]].slice(0, 2), "results")),
    h("span", { class: "spacer" }),
    h("button", { class: "btn", id: "run-sel", onclick: () => runMany([...chosen]) }, "Run selected"),
    h("button", { class: "btn primary", id: "run-all", onclick: () => runMany(visible().map((c) => c.id)) }, "Run shown, live"),
    savedRecord ? h("button", { class: "btn", onclick: () => UI.openRecord(savedRecord) }, "Saved run record") : null),
  h("div", { id: "progress", hidden: true, style: "margin-top:12px" }));
}

const visible = () => catalog.filter((c) => (!filter.part || c.part === filter.part) && (!filter.category || c.category === filter.category)
  && (!filter.status || results.get(c.id)?.status === filter.status));

function draw() {
  score();
  const rows = visible();
  UI.$("table").replaceChildren(h("div", { class: "table-wrap" }, h("table", { class: "lab-table" },
    h("thead", {}, h("tr", {},
      h("th", {}, h("input", { type: "checkbox", "aria-label": "Select all shown", checked: rows.length && rows.every((r) => chosen.has(r.id)),
        onchange: (e) => { rows.forEach((r) => e.target.checked ? chosen.add(r.id) : chosen.delete(r.id)); draw(); } })),
      ["Id", "Part", "Category", "Scenario", "Expected", "Result", ""].map((x) => h("th", {}, x)))),
    h("tbody", {}, rows.map((c) => {
      const r = results.get(c.id);
      return h("tr", { class: "clickable", onclick: (e) => { if (e.target.tagName !== "INPUT") open(c); } },
        h("td", {}, h("input", { type: "checkbox", "aria-label": `Select ${c.id}`, checked: chosen.has(c.id),
          onchange: (e) => { e.target.checked ? chosen.add(c.id) : chosen.delete(c.id); } })),
        h("td", {}, h("code", {}, c.id)),
        h("td", {}, c.part === "F" ? h("span", { class: "pill tone-model" }, "simulated") : c.part),
        h("td", {}, c.category),
        h("td", {}, h("b", {}, c.title), h("div", { class: "small muted" }, c.why)),
        h("td", { class: "small" }, expectedText(c.expected)),
        h("td", {}, h("span", { class: `status ${r?.status || ""}` }, r?.status || "–"),
          c.agreed ? h("div", { class: "small muted" }, "agreed") : h("div", { class: "small muted" }, "draft")),
        h("td", {}, h("button", { class: "btn small", onclick: (e) => { e.stopPropagation(); open(c); } }, "Open")));
    })))));
}

const expectedText = (e) => Object.entries(e).map(([k, v]) => `${k.replace("_contains", " contains")}: ${Array.isArray(v) ? v.join(", ") : v}`).join(" · ");

async function runMany(ids) {
  if (running || !ids.length) return;
  running = true;
  const prog = UI.$("progress");
  prog.hidden = false;
  source = "Live run in this browser";
  let done = 0;
  for (const id of ids) {
    prog.replaceChildren(h("div", { class: "small muted", style: "margin-bottom:6px" }, `Running ${id} (${done + 1} of ${ids.length})…`),
      h("div", { class: "progress" }, h("div", { style: `width:${done / ids.length * 100}%` })));
    results.set(id, { ...results.get(id), status: "RUNNING" });
    draw();
    try { results.set(id, await api(`/api/scenarios/${id}/run`, {})); }
    catch (err) { results.set(id, { id, status: "FAIL", error: err.message, comparisons: [] }); }
    done++;
    draw();
  }
  prog.replaceChildren(h("div", { class: "small muted" }, `Ran ${ids.length} scenario${ids.length > 1 ? "s" : ""} live.`));
  running = false;
}

function open(c) {
  const r = results.get(c.id);
  if (!r || r.status === "RUNNING") return UI.drawer(`${c.id} · ${c.title}`, "Not run yet", [h("p", {}, "Run this scenario first."),
    h("button", { class: "btn primary", onclick: () => { UI.closeDrawer(); runMany([c.id]); } }, "Run it now")]);
  const out = r.output || {};
  const body = [
    h("div", { class: "row" }, h("span", { class: `status ${r.status}` }, r.status), r.simulate ? h("span", { class: "pill tone-model" }, `Simulated: ${r.simulate_label}`) : null,
      h("span", { class: "small muted" }, c.agreed ? `Expected result agreed by ${c.agreed_by} on ${c.agreed_on}` : "Draft: not yet agreed")),
    h("section", { class: "layer" }, h("div", { class: "layer-head" }, h("h3", {}, "Expected vs actual")),
      h("div", { class: "layer-body" }, r.reason ? h("p", {}, r.reason) : null, r.error ? h("p", {}, r.error) : null,
        h("div", { class: "table-wrap" }, h("table", { class: "cmp" }, h("thead", {}, h("tr", {}, ["", "Fact", "Expected", "Actual"].map((x) => h("th", {}, x)))),
          h("tbody", {}, (r.comparisons || []).map((x) => h("tr", {}, h("td", { class: x.ok ? "ok" : "bad" }, x.ok ? "✓" : "✕"),
            h("td", {}, x.key), h("td", {}, JSON.stringify(x.expected)),
            h("td", { class: "small" }, typeof x.actual === "string" && x.actual.length > 160 ? x.actual.slice(0, 160) + "…" : JSON.stringify(x.actual))))))))),
    h("section", { class: "layer" }, h("div", { class: "layer-head" }, h("h3", {}, "Why this scenario matters")),
      h("div", { class: "layer-body" }, h("p", {}, c.why), h("dl", { class: "kv" }, [h("dt", {}, "Source"), h("dd", {}, c.source),
        h("dt", {}, "Input"), h("dd", {}, h("code", {}, JSON.stringify(c.input)))]))),
    emailLayer(emails.get(c.input.email_id)),
    ...outputLayers(out),
    r.record ? h("button", { class: "btn", onclick: () => UI.openRecord(r.record) }, "Open the run record") : null,
  ];
  UI.drawer(`${c.id} · ${c.title}`, PARTS[c.part], body);
}

const emailLayer = (e) => e ? h("section", { class: "layer" }, h("div", { class: "layer-head" }, h("h3", {}, "The email, as received")),
  h("div", { class: "layer-body" }, h("p", { class: "small muted" }, `${e.from_name} · ${e.stockist_code || "no stockist code"} · ${e.received_date} · ${e.subject}`),
    h("pre", { class: "block" }, e.body))) : null;

function outputLayers(out) {
  const L = (title, ...b) => h("section", { class: "layer" }, h("div", { class: "layer-head" }, h("h3", {}, title)), h("div", { class: "layer-body" }, b));
  const parts = [];
  if (out.read !== undefined) parts.push(L("What the model read (structured output)", h("pre", { class: "block" }, out.read ? JSON.stringify(out.read, null, 2) : "No reading.")));
  if (out.problems?.length) parts.push(L("Stopped for a person", h("ul", { class: "notes" }, out.problems.map((p) => h("li", {}, p)))));
  for (const [i, ln] of (out.lines || []).entries()) {
    if (!ln.checks || !ln.claim) continue;
    parts.push(L(`Line ${i + 1} · ${ln.claim.batch_no} · ${ln.verdict}`, h("p", {}, ln.explanation),
      h("span", { class: "by" }, UI.kindBadge(ln.explained_by === "model" ? "model" : "code"), `explained by ${ln.explained_by}`), UI.checks(ln.checks)));
  }
  if (out.status?.length) parts.push(L("Answer from the register", UI.evidence(out.status.flatMap((s) => "claims" in s
    ? s.claims.map((c) => ({ source: "expiry_claims.csv", id: c.claim_no, values: c })) : [{ source: "expiry_claims.csv", id: s.claim_no, values: s }]))));
  if (out.verdict && out.checks && !out.line) parts.push(L(`Result · ${out.verdict}`, out.explanation ? h("p", {}, out.explanation) : null,
    out.explained_by ? h("span", { class: "by" }, UI.kindBadge(out.explained_by === "model" ? "model" : "code"), `explained by ${out.explained_by}`) : null,
    UI.checks(out.checks), out.evidence ? UI.evidence(out.evidence) : null));
  if (out.line) parts.push(L(`Order line · ${out.line.verdict}`, UI.checks(out.line.checks), h("p", { class: "small muted" }, `Stockist: ${out.stockist.title} · ${out.stockist.verdict}`)));
  if (out.summary) parts.push(L("Review summary", h("pre", { class: "block" }, JSON.stringify(out.summary, null, 2))));
  if (out.not_found) parts.push(L("Item not found", h("pre", { class: "block" }, JSON.stringify(out.not_found))));
  if (out.trace) parts.push(L("Process", UI.trace(out.trace)));
  return parts;
}
