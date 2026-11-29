// Vaishali Kapoor and Kavita Rao: the monthly allocation review as a focus queue.
// Context: months of cover by C&F. Then sidebar (moves, no source, stranded), one item in focus, and how we got there.
const { h, api, num, inr, date } = UI;
UI.nav("allocation");
document.querySelector(".page-head").after(UI.guide("allocation", {
  what: "Stock sits at six C&F warehouses. Some run short while others hold months of extra stock, and batches that do not move "
    + "get too close to expiry to sell. Each month this review reads the C&F stock snapshot and lists what to move, what to "
    + "plan for and what is stuck.",
  steps: [
    "Code compares each C&F's stock with what it ships a month. Under half a month of cover counts as short.",
    "For each short C&F, code finds one with extra stock and sizes a move: up to 2 months of cover, at most 1.2 months per shipment. "
      + "C&Fs cannot ship to each other, so a move is a return to the central warehouse (CDC), then a new allocation: 10 to 14 days.",
    "Code finds batches that have not moved across 3 snapshots and dates when they will be blocked (60 days before expiry).",
    "The model writes a short explanation of each item, and code checks every number in it against the results.",
  ],
  you: [
    "Pick a month at the top right. The saved run opens at once; other months run live in about 20 seconds.",
    "Open a group on the left: Moves to approve, Short with nothing to move, or Stranded batches.",
    "Approve or reject each move, add shortages to the supply plan, and raise stranded batches with the C&F. Nothing is sent to SAP.",
  ],
}));

const KINDS = [
  { kind: "PROPOSE MOVE", title: "Moves to approve", tone: "ok", owner: "Kavita Rao",
    keys: ["receiver_short", "sender_long", "shipment_size"],
    actions: [{ id: "approve", label: "Approve: raise return to CDC", primary: true }, { id: "reject", label: "Reject", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }] },
  { kind: "NO SOURCE", title: "Short, nothing to move", tone: "warn", owner: "Vaishali Kapoor", keys: ["receiver_short"],
    actions: [{ id: "plan", label: "Add to supply plan", primary: true }, { id: "dismiss", label: "Dismiss", needsReason: true }] },
  { kind: "RAISE WITH C&F", title: "Stranded batches", tone: "bad", owner: "Kavita Rao with the RDM", keys: ["unmoved"],
    actions: [{ id: "raise", label: "Raise with the C&F", primary: true }, { id: "dismiss", label: "Dismiss", needsReason: true }] },
];

let current = null;
let selected = null;
let savedRuns = [];
let pick = null;

Promise.all([api("/api/allocation/dates"), api("/api/runs")]).then(([dates, runs]) => {
  savedRuns = runs.filter((r) => r.part === "allocation");
  const monthly = dates.filter((d) => d >= "2026-03-31").reverse();
  pick = h("select", { "aria-label": "Snapshot date" }, monthly.map((d) =>
    h("option", { value: d }, `${date(d)}${savedRuns.some((r) => r.run_id === d) ? " · saved run" : " · run live"}`)));
  pick.addEventListener("change", () => load(pick.value));
  pick.value = savedRuns[0]?.run_id || monthly[0];
  load(pick.value);
}).catch((err) => UI.$("body").append(UI.errorBox(err)));

async function load(asOf) {
  const saved = savedRuns.some((r) => r.run_id === asOf);
  UI.$("body").replaceChildren(UI.loading(saved ? "Loading the saved run…" : "Running the review live: code finds every move, the model explains each (about 20 s)…"));
  try {
    const r = saved ? await api(`/api/runs/allocation/${asOf}`) : await api("/api/allocation", { as_of: asOf });
    current = saved ? { result: r.result, record: r.record, live: false } : { result: r, record: r.record, live: true };
    draw();
  } catch (err) { UI.$("body").replaceChildren(UI.errorBox(err)); }
}

function draw() {
  const res = current.result, s = res.summary;
  UI.$("runline").replaceChildren(pick, UI.runLine(current.record, current.live ? "Live run" : "Monthly run"));
  if (res.problems?.length) return UI.$("body").replaceChildren(h("div", { class: "callout warn" }, h("h3", {}, "Not found"), res.problems.join(" ")));
  const fefo = res.fefo?.found ? res.fefo.breach_pct : null;
  UI.$("body").replaceChildren(
    h("section", { class: "card context" },
      h("h2", {}, `Stock on ${date(res.as_of)} at a glance`),
      h("p", {}, `${s.short_pairs} C&F × SKU pairs are under half a month of stock. ${s.moves} moves of ${num(s.packs_to_move)} packs (${inr(s.value_to_move_inr)}) would fix most of them; ${s.no_source} need a supply plan.`),
      res.stranded_note ? h("p", {}, res.stranded_note) : null,
      UI.more("Show the chart: months of cover by C&F",
        h("p", { class: "small muted" }, `National ${s.national_cover} months · short under 0.5 months (pilot threshold) · top-up norm 2 months (Doc 03 p.3)${fefo ? ` · FEFO = packs shipped past an older batch, ${date(res.fefo.from)} to ${date(res.fefo.to)}` : ""}.`),
        coverBars(s.cover_by_cnf, fefo))),
    h("section", { class: "ws" }, h("aside", { class: "list", id: "list" }), h("div", { id: "detail" }), h("div", { id: "tl" })));
  drawList();
  select(res.items[0]);
}

function coverBars(byCnf, fefo) {
  const max = 6;
  const pos = (v) => `${Math.min(v, max) / max * 100}%`;
  const first = Object.keys(byCnf)[0];
  return h("div", { class: "bars", style: "margin-top:20px" }, Object.entries(byCnf).map(([cnf, v]) => {
    const c = v.cover ?? 0;
    return h("div", { class: "bar-row" },
      h("span", {}, h("b", {}, v.cnf_city), ` ${cnf}`, fefo && fefo[cnf] > 0 ? h("span", { class: "pill tone-bad", style: "margin-left:4px;font-size:11px;padding:0 6px" }, `FEFO ${fefo[cnf]}%`) : null),
      h("div", { class: "bar-track" }, h("div", { class: `bar-fill ${c < 0.5 ? "bad" : c > 2 ? "warn" : "ok"}`, style: `width:${pos(c)}` }),
        h("div", { class: "bar-mark", style: `left:${pos(0.5)}` }), h("div", { class: "bar-mark", style: `left:${pos(2)}` }),
        cnf === first ? [h("span", { class: "bar-mark-label", style: `left:${pos(0.5)}` }, "0.5"), h("span", { class: "bar-mark-label", style: `left:${pos(2)}` }, "2 months")] : null),
      h("b", { class: "num" }, `${c}`));
  }));
}

const keyOf = (i) => `allocation:${current.result.as_of}:${i.kind}:${i.sku_code || ""}:${i.to_cnf || ""}:${i.from_cnf || ""}:${i.batch_no || ""}`;

function drawList() {
  UI.$("list").replaceChildren(...UI.worklist(`Review of ${date(current.result.as_of)}`, KINDS.map((k) => ({
    title: k.title, tone: k.tone,
    items: current.result.items.filter((i) => i.kind === k.kind).map((i) => ({
      name: listName(i), sub: listSub(i), right: i.value_inr ? inr(i.value_inr) : null,
      active: selected === i, done: !!UI.decision(keyOf(i)), onclick: () => select(i),
    })),
  }))));
}

function listName(i) {
  if (i.kind === "PROPOSE MOVE") return `${i.sku_code} → ${i.to_cnf}`;
  if (i.kind === "NO SOURCE") return `${i.sku_code} at ${i.to_cnf}`;
  return `${i.batch_no} at ${i.cnf_code}`;
}
function listSub(i) {
  if (i.kind === "PROPOSE MOVE") return `${num(i.packs)} packs from ${i.from_cnf}`;
  if (i.kind === "NO SOURCE") return i.checks.at(-1).reason.replace("No move: ", "");
  return `${num(i.packs)} packs · blocked from ${date(i.block_date)}`;
}

function select(i) {
  if (!i) return;
  selected = i;
  drawList();
  const k = KINDS.find((x) => x.kind === i.kind);
  UI.$("detail").replaceChildren(UI.focus({
    eyebrow: `${i.id} · review of ${date(current.result.as_of)}${current.live ? " · live run" : ""}`,
    verdict: i.verdict, title: i.title,
    sub: i.kind === "PROPOSE MOVE" ? `${inr(i.value_inr)} at PTS · return to CDC, then allocate · 10 to 14 days`
      : i.kind === "RAISE WITH C&F" ? `${num(i.packs)} packs · ${inr(i.value_inr)} at PTS · enters the 60-day block on ${date(i.block_date)}` : null,
    explanation: i.explanation, checks: i.checks, keyChecks: k.keys,
    extra: i.batches ? h("div", { class: "table-wrap" }, UI.table(["Batch to send", "Expiry", "Packs"],
      i.batches.map((b) => [h("code", {}, b.batch_no), date(b.expiry_date), num(b.packs)]), { num: [2] })) : null,
    actions: current.live ? h("p", { class: "small muted" }, "Live run: decisions are recorded on the scheduled run.")
      : UI.decisionBar(keyOf(i), k.owner, k.actions, () => { drawList(); UI.$("tl").replaceChildren(timelineFor(i, k)); }),
    links: [["Full trace", () => why(i)]],
  }));
  UI.$("tl").replaceChildren(timelineFor(i, k));
}

function timelineFor(i, k) {
  const by = (name) => i.checks.find((c) => c.check === name)?.reason;
  const asOf = date(current.result.as_of);
  const steps = [{ kind: "code", title: "Code loaded the stock snapshot", detail: `${asOf}: every C&F, SKU and batch on hand` }];
  if (i.kind === "RAISE WITH C&F") {
    steps.push({ kind: "code", title: "Code compared 3 snapshots", detail: by("unmoved") },
      { kind: "code", title: "Code dated the 60-day block", detail: `Blocked from ${date(i.block_date)}; destroyed after that` });
  } else {
    steps.push({ kind: "code", title: "Code found the short C&F", detail: by("receiver_short") });
    if (i.kind === "PROPOSE MOVE") steps.push({ kind: "code", title: "Code picked the source and size", detail: by("shipment_size") });
    else steps.push({ kind: "code", title: "Code found no source", detail: by("source") });
  }
  steps.push(UI.explainStep(i.explained_by), UI.youStep(keyOf(i), k.owner));
  return UI.timeline(steps);
}

function why(i) {
  UI.why({
    title: `${i.id} · ${i.title}`, subtitle: `Allocation review as of ${date(current.result.as_of)}`,
    verdict: i.verdict, model: [], explanation: i.explanation, explainedBy: i.explained_by, explainPrompt: "explain_allocation",
    checks: i.checks, evidence: i.evidence,
    guards: [
      ["ok", "Every number here was computed by code from the stock snapshot; the model only explains."],
      ["ok", "Norms are policy values in config.py with their source: 2-month top-up and 1.2-month shipment cap (Doc 03 p.3); the 0.5-month short threshold is a pilot choice, labelled."],
      ...(i.kind === "PROPOSE MOVE" ? [["ok", "Batches that would enter the 60-day block during the 14-day return are never proposed."]] : []),
      UI.numberGuard(i.explained_by),
    ],
    trace: current.result.trace, record: current.record,
  });
}
