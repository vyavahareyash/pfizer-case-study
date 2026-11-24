// Arjun Sethi: quarter-end scheme review (a replay, order by order in date order) as a focus queue.
// Context: the 3% cap. Then stockists by their most serious order, one in focus, and how we got there.
const { h, api, num, inr, date } = UI;
UI.nav("schemes");

const ORDER = ["HOLD SCHEME TERMS", "NEEDS A PERSON", "NEEDS CFO APPROVAL", "APPROVE TERMS"];
const GROUP = {
  "HOLD SCHEME TERMS": { title: "Hold terms on low orders", tone: "bad" },
  "NEEDS A PERSON": { title: "Needs a person", tone: "warn" },
  "NEEDS CFO APPROVAL": { title: "Needs CFO approval", tone: "warn" },
  "APPROVE TERMS": { title: "Approve terms", tone: "ok" },
};
const SHORT = { "HOLD SCHEME TERMS": "Hold", "NEEDS A PERSON": "Person", "NEEDS CFO APPROVAL": "CFO", "APPROVE TERMS": "Approve" };
const ACTIONS = [
  { id: "accept", label: "Accept the order verdicts", primary: true },
  { id: "override", label: "Override", needsReason: true },
  { id: "escalate", label: "Escalate to CFO", needsReason: true },
];
const RULE = {
  "HOLD SCHEME TERMS": "At least one order is below the 1.5× minimum",
  "NEEDS A PERSON": "An order has no purchase history to set a minimum",
  "NEEDS CFO APPROVAL": "Orders placed after the quarter crossed 3%",
  "APPROVE TERMS": "Every order meets both rules",
};

let current = null;
let selected = null;
let saved = [];
let pick = null;

Promise.all([api("/api/schemes/quarters"), api("/api/runs")]).then(([quarters, runs]) => {
  saved = runs.filter((r) => r.part === "schemes");
  pick = h("select", { "aria-label": "Quarter" }, [...quarters].reverse().map((q) =>
    h("option", { value: q }, `${q}${saved.some((r) => r.run_id === q) ? " · saved run" : " · run live"}`)));
  pick.addEventListener("change", () => load(pick.value));
  pick.value = saved[0]?.run_id || quarters.at(-1);
  load(pick.value);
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
  UI.$("runline").replaceChildren(pick, UI.runLine(current.record, current.live ? "Live replay" : "Quarter-end run"));
  if (res.problems?.length) return UI.$("body").replaceChildren(h("div", { class: "callout warn" }, h("h3", {}, "Cannot review this quarter"), res.problems.join(" ")));
  UI.$("body").replaceChildren(capContext(s),
    h("section", { class: "ws" }, h("aside", { class: "list", id: "list" }), h("div", { id: "detail" }), h("div", { id: "tl" })));
  drawList();
  select(res.items[0]);
}

function capContext(s) {
  const max = Math.max(8, Math.ceil(s.free_if_all_filled_pct + 1));
  const pos = (x) => `${x / max * 100}%`;
  const row = (lbl, pct, cls, first) => h("div", { class: "bar-row" }, h("span", {}, lbl),
    h("div", { class: "bar-track" }, h("div", { class: `bar-fill ${cls}`, style: `width:${pos(pct)}` }), h("div", { class: "bar-mark", style: `left:${pos(s.cap_pct)}` }),
      first ? h("span", { class: "bar-mark-label", style: `left:${pos(s.cap_pct)}` }, `cap ${s.cap_pct}%`) : null),
    h("b", { class: "num" }, `${pct}%`));
  const v = s.lines_by_verdict;
  return h("section", { class: "card context" },
    h("div", {}, h("div", { class: "title-row" }, h("h2", { style: "font-size:15px" }, "Free goods against the 3% cap"),
      h("span", { class: "small muted" }, `Quarter primary ${inr(s.quarter_primary_inr)}`)),
      h("div", { class: "bars", style: "margin-top:20px" },
        row("Every order given terms", s.free_if_all_filled_pct, "bad", true),
        row("Low orders held", s.free_with_holds_pct, s.free_with_holds_pct > s.cap_pct ? "warn" : "ok"))),
    h("div", { class: "context-note" },
      h("p", { style: "margin:0 0 8px" }, `${num(s.order_lines)} scheme orders from ${s.stockists} stockists. ${num(v["HOLD SCHEME TERMS"])} are below the minimum; holding them keeps ${inr(s.free_held_inr)} of free goods.`),
      h("p", { style: "margin:0" }, `Even then the quarter stays above 3%, so ${num(v["NEEDS CFO APPROVAL"])} later orders need the CFO. Replay: the quarter's actual primary is known.`)));
}

const keyOf = (i) => `schemes:${current.result.quarter}:${i.stockist_code}`;

function drawList() {
  const items = current.result.items;
  const done = items.filter((i) => UI.decision(keyOf(i))).length;
  UI.$("list").replaceChildren(UI.progress(done, items.length, `${current.result.quarter} · stockists`), ...ORDER.map((verdict) => {
    const mine = items.filter((i) => i.verdict === verdict);
    if (!mine.length) return null;
    const g = GROUP[verdict];
    return h("div", {},
      h("div", { class: "group-head" }, h("h3", {}, `${g.title} · ${mine.length}`),
        h("span", { class: `pill tone-${g.tone}` }, `${mine.filter((i) => UI.decision(keyOf(i))).length}/${mine.length}`)),
      h("ul", { class: "items" }, mine.map((i) => h("li", {}, h("button", { class: `item${selected === i ? " active" : ""}`, onclick: () => select(i) },
        h("div", { class: "top" }, h("span", { class: "name" }, i.title.split(" · ").slice(0, 2).join(" · ")),
          UI.decision(keyOf(i)) ? h("span", { class: "done" }, "✓") : i.free_held_inr ? h("span", { class: "small muted" }, inr(i.free_held_inr)) : null),
        h("div", { class: "sub" }, `${i.lines.length} orders · ${i.counts["HOLD SCHEME TERMS"]} below minimum`))))));
  }));
}

function select(i) {
  if (!i) return;
  selected = i;
  drawList();
  const ordersBox = h("div", { class: "table-wrap" }, UI.table(["Invoice", "Date", "SKU", "Ordered", "Order verdict"],
    i.lines.map((ln) => [h("code", { title: ln.checks[0].reason }, ln.invoice_no), date(ln.invoice_date).replace(/ \d{4}$/, ""), ln.sku_code, num(ln.ordered_qty), h("span", { class: `pill dot tone-${UI.tone(ln.verdict)}` }, SHORT[ln.verdict])]), { num: [3] }));
  UI.$("detail").replaceChildren(UI.focus({
    eyebrow: `${i.id} · ${current.result.quarter}${current.live ? " · live replay" : ""}`,
    verdict: i.verdict, title: i.title,
    sub: `${i.lines.length} scheme orders · free goods held ${inr(i.free_held_inr)} of ${inr(i.free_if_filled_inr)}`,
    explanation: i.explanation, checks: i.checks, extra: ordersBox,
    actions: current.live ? h("p", { class: "small muted" }, "Live replay: decisions are recorded on the scheduled run.")
      : UI.decisionBar(keyOf(i), "Arjun Sethi", ACTIONS, () => { drawList(); UI.$("tl").replaceChildren(timelineFor(i)); }),
    links: [["Full trace", () => why(i)], [`Data rows (${(i.evidence || []).length})`, () => why(i)]],
  }));
  UI.$("tl").replaceChildren(timelineFor(i));
}

function timelineFor(i) {
  const s = current.result.summary, c = i.counts;
  return UI.timeline([
    { kind: "code", title: `Code loaded ${current.result.quarter} scheme orders`, detail: `${num(s.order_lines)} orders, each with the 3 months of purchases before it` },
    { kind: "code", title: `Code checked ${i.lines.length} orders in date order`, detail: `${c["HOLD SCHEME TERMS"]} below 1.5× · ${c["NEEDS CFO APPROVAL"]} after the cap · ${c["NEEDS A PERSON"]} no history · ${c["APPROVE TERMS"]} fine` },
    { kind: "code", title: `Code decided: ${i.verdict.toLowerCase()}`, detail: RULE[i.verdict] },
    UI.explainStep(i.explained_by),
    UI.youStep(keyOf(i), "Arjun Sethi"),
  ]);
}

function why(i) {
  UI.why({
    title: `${i.id} · ${i.title}`, subtitle: `Scheme review ${current.result.quarter} (replay)`,
    verdict: i.verdict, model: [], explanation: i.explanation, explainedBy: i.explained_by, explainPrompt: "explain_scheme",
    checks: [...i.checks, ...i.lines.flatMap((ln) => ln.checks.slice(0, 2).map((c) => ({ ...c, reason: `${ln.invoice_no} ${ln.sku_code}: ${c.reason}` })))],
    evidence: i.evidence,
    guards: [
      ["ok", "Every order verdict is set by code in order-date order; the model only explains the stockist's result."],
      ["ok", "Policy values from config.py: 1.5× minimum over 3 months (Doc 02 p.5), 3% cap (Doc 02 p.2), tiers 10+2 and 10+1."],
      ["warn", "§4.5 stockist stock norm cannot be checked: no secondary sales data. Shown, never used to decide."],
      ["ok", "Claim-back history is evidence only: no threshold has been agreed with the client."],
      UI.numberGuard(i.explained_by),
    ],
    trace: current.result.trace, record: current.record,
  });
}
