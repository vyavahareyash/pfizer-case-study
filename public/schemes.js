// Arjun Sethi: quarter-end scheme review (a replay of the quarter, line by line in order-date order).
// Cap meter, stockists ranked by their worst line, each stockist's lines with the code's verdict per line.
const { h, api, num, inr, date } = UI;
UI.nav("schemes");

const ORDER = ["HOLD SCHEME TERMS", "NEEDS A PERSON", "NEEDS CFO APPROVAL", "APPROVE TERMS"];
const GROUP = {
  "HOLD SCHEME TERMS": { title: "Hold terms on low orders", hint: "Orders below 1.5× the 3-month average", tone: "bad" },
  "NEEDS A PERSON": { title: "Needs a person", hint: "No purchase history to set a minimum", tone: "warn" },
  "NEEDS CFO APPROVAL": { title: "Needs CFO approval", hint: "Ordered after the quarter crossed 3%", tone: "warn" },
  "APPROVE TERMS": { title: "Approve terms", hint: "Every order meets the rules", tone: "ok" },
};
const ACTIONS = [
  { id: "accept", label: "Accept the line verdicts", primary: true },
  { id: "override", label: "Override", needsReason: true },
  { id: "escalate", label: "Escalate to CFO", needsReason: true },
];
const OWNER = "Arjun Sethi (NSM); CFO for orders above the cap";

let current = null;
let selected = null;
let saved = [];

Promise.all([api("/api/schemes/quarters"), api("/api/runs")]).then(([quarters, runs]) => {
  saved = runs.filter((r) => r.part === "schemes");
  const pick = h("select", { "aria-label": "Quarter" }, [...quarters].reverse().map((q) =>
    h("option", { value: q }, `${q}${saved.some((r) => r.run_id === q) ? " · saved run" : " · run live"}`)));
  pick.addEventListener("change", () => load(pick.value));
  UI.$("runbar").replaceChildren(h("div", { class: "fact" }, pick, h("span", {}, "Quarter (replay)")));
  const first = saved[0]?.run_id || quarters.at(-1);
  pick.value = first;
  load(first);
}).catch((err) => UI.$("body").append(UI.errorBox(err)));

async function load(q) {
  const isSaved = saved.some((r) => r.run_id === q);
  UI.$("body").replaceChildren(UI.loading(isSaved ? "Loading the saved run…" : "Replaying the quarter live: code checks every order, the model explains each stockist (about 50 s)…"));
  try {
    const r = isSaved ? await api(`/api/runs/schemes/${q}`) : await api("/api/schemes", { quarter: q });
    current = isSaved ? { result: r.result, record: r.record, live: false } : { result: r, record: r.record, live: true };
    draw();
  } catch (err) { UI.$("body").replaceChildren(UI.errorBox(err)); }
}

function draw() {
  const res = current.result, s = res.summary;
  const bar = UI.$("runbar");
  bar.replaceChildren(bar.firstChild, UI.fact("Run", current.live ? "Live replay" : "Quarter-end scheduled run"), ...UI.runFacts(current.record));
  if (res.problems?.length) return UI.$("body").replaceChildren(h("div", { class: "callout warn" }, h("h3", {}, "Cannot review this quarter"), res.problems.join(" ")));
  const v = s.lines_by_verdict;
  UI.$("body").replaceChildren(
    h("section", { class: "tiles" },
      tile(num(s.order_lines), `scheme orders · ${s.stockists} stockists`), tile(num(v["HOLD SCHEME TERMS"]), "hold terms", "bad"),
      tile(num(v["NEEDS CFO APPROVAL"]), "need CFO approval", "warn"), tile(num(v["NEEDS A PERSON"]), "need a person", "warn"),
      tile(num(v["APPROVE TERMS"]), "approve terms", "ok"), tile(inr(s.free_held_inr), "free goods held", "bad")),
    capMeter(s),
    h("section", { class: "work" }, h("aside", { class: "card flush list", id: "list" }), h("div", { class: "stack", id: "detail" })));
  drawList();
  select(res.items[0]);
}

const tile = (n, lbl, cls = "") => h("div", { class: `tile ${cls}` }, h("div", { class: "num" }, n), h("div", { class: "lbl" }, lbl));

function capMeter(s) {
  const max = Math.max(8, Math.ceil(s.free_if_all_filled_pct + 1));
  const pos = (x) => `${x / max * 100}%`;
  const row = (lbl, pct, cls) => h("div", { class: "bar-row" }, h("span", {}, lbl),
    h("div", { class: "bar-track" }, h("div", { class: `bar-fill ${cls}`, style: `width:${pos(pct)}` }),
      h("div", { class: "bar-mark", style: `left:${pos(s.cap_pct)}` })), h("b", { class: "num" }, `${pct}%`));
  return h("section", { class: "card" },
    h("div", { class: "title-row" }, h("h2", { style: "font-size:16px" }, "Free goods against the 3% cap"),
      h("span", { class: "small muted" }, `Quarter primary ${inr(s.quarter_primary_inr)} (actual, known because this is a replay)`)),
    h("div", { class: "bars", style: "margin-top:20px" },
      h("div", { class: "bar-row" }, h("span", {}), h("div", { class: "bar-track", style: "background:transparent;height:0" },
        h("span", { class: "bar-mark-label", style: `left:${pos(s.cap_pct)}` }, `cap ${s.cap_pct}%`)), h("span", {})),
      row("Every order given terms (as happened)", s.free_if_all_filled_pct, "bad"),
      row("Terms held on orders below 1.5×", s.free_with_holds_pct, s.free_with_holds_pct > s.cap_pct ? "warn" : "ok")),
    h("p", { class: "small muted", style: "margin:12px 0 0" },
      `Free goods as earned if orders are filled (10+2, 10+1). The cap is crossed at invoice ${s.cap_crossed_at_invoice_as_happened} as it happened, `
      + `and at ${s.cap_crossed_at_invoice_with_holds || "no point"} with low orders held. Holding low orders alone does not keep the quarter within the cap.`));
}

const keyOf = (i) => `schemes:${current.result.quarter}:${i.stockist_code}`;

function drawList() {
  const items = current.result.items;
  UI.$("list").replaceChildren(...ORDER.map((verdict) => {
    const mine = items.filter((i) => i.verdict === verdict);
    if (!mine.length) return null;
    const g = GROUP[verdict];
    const done = mine.filter((i) => UI.decision(keyOf(i))).length;
    return h("div", {},
      h("div", { class: "group-head" }, h("div", {}, h("h3", {}, `${g.title} · ${mine.length}`), h("div", { class: "hint" }, g.hint)),
        h("span", { class: `pill tone-${g.tone}` }, `${done}/${mine.length} done`)),
      h("ul", { class: "items" }, mine.map((i) => h("li", {}, h("button", { class: `item${selected === i ? " active" : ""}`, onclick: () => select(i) },
        h("div", { class: "top" }, h("span", { class: "name" }, i.title),
          UI.decision(keyOf(i)) ? h("span", { class: "done" }, "✓ decided") : i.free_held_inr ? h("span", { class: "small muted" }, inr(i.free_held_inr)) : null),
        h("div", { class: "sub" }, `${i.id} · ${i.lines.length} orders · ${Object.entries(i.counts).filter(([, n]) => n).map(([k, n]) => `${n} ${k.toLowerCase()}`).join(", ")}`))))));
  }));
}

function select(i) {
  if (!i) return;
  selected = i;
  drawList();
  UI.$("detail").replaceChildren(h("article", { class: `verdict ${UI.tone(i.verdict)}` },
    h("div", { class: "verdict-head" },
      h("div", {}, h("div", { class: "eyebrow" }, `${i.id} · ${current.result.quarter}${current.live ? " · live replay" : ""}`),
        h("div", { class: "verdict-label" }, i.verdict), h("div", { class: "verdict-line" }, i.title)),
      h("div", { class: "verdict-side" }, h("b", {}, `Free goods held ${inr(i.free_held_inr)} of ${inr(i.free_if_filled_inr)}`),
        h("span", {}, `Decides: ${OWNER}`), h("button", { class: "btn small", onclick: () => why(i) }, "Why? See the trace"))),
    h("div", { class: "verdict-body" },
      h("p", { class: "explanation" }, i.explanation),
      h("span", { class: "by" }, UI.kindBadge(i.explained_by === "model" ? "model" : "code"),
        i.explained_by === "model" ? "Written by the model; every number checked against the results" : "Template from the check reasons"),
      h("div", { class: "table-wrap" }, UI.table(["Invoice", "Date", "SKU", "Ordered", "Line verdict (code)", "Minimum order check"],
        i.lines.map((ln) => [h("code", {}, ln.invoice_no), date(ln.invoice_date), ln.sku_code, num(ln.ordered_qty),
          UI.verdictPill(ln.verdict), h("span", { class: "small" }, ln.checks[0].reason)]), { num: [3] })),
      UI.checks(i.checks)),
    current.live ? h("div", { class: "actions" }, h("span", { class: "small muted" }, "Live replay: decisions are recorded on the scheduled run."))
      : UI.decisionBar(keyOf(i), OWNER, ACTIONS, drawList)));
}

function why(i) {
  UI.why({
    title: `${i.id} · ${i.title}`, subtitle: `Scheme review ${current.result.quarter} (replay)`,
    verdict: i.verdict, model: [], explanation: i.explanation, explainedBy: i.explained_by, explainPrompt: "explain_scheme",
    checks: [...i.checks, ...i.lines.flatMap((ln) => ln.checks.slice(0, 2).map((c) => ({ ...c, check: `${c.check}`, reason: `${ln.invoice_no} ${ln.sku_code}: ${c.reason}` })))],
    evidence: i.evidence,
    guards: [
      ["ok", "Every line verdict is set by code in order-date order; the model only explains the stockist's result."],
      ["ok", "Policy values from config.py: 1.5× minimum over 3 months (Doc 02 p.5), 3% cap (Doc 02 p.2), tiers 10+2 and 10+1."],
      ["warn", "§4.5 stockist stock norm cannot be checked: no secondary sales data. Shown, never used to decide."],
      ["ok", "Claim-back history is evidence only: no threshold has been agreed with the client."],
      UI.numberGuard(i.explained_by),
    ],
    trace: current.result.trace, record: current.record,
  });
}
