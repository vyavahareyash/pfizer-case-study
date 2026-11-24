// Vaishali Kapoor and Kavita Rao: the monthly allocation review as a focus queue.
// Context: months of cover by C&F. Then sidebar (moves, no source, stranded), one item in focus, and how we got there.
const { h, api, num, inr, date } = UI;
UI.nav("allocation");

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
      h("div", {}, h("div", { class: "title-row" }, h("h2", { style: "font-size:15px" }, "Months of cover by C&F"),
        h("span", { class: "small muted" }, `National ${s.national_cover} months`)), coverBars(s.cover_by_cnf, fefo)),
      h("div", { class: "context-note" },
        h("p", { style: "margin:0 0 8px" }, `${s.short_pairs} C&F × SKU pairs are under half a month. ${s.moves} moves of ${num(s.packs_to_move)} packs (${inr(s.value_to_move_inr)}) would fix most of them; ${s.no_source} need a supply plan.`),
        h("p", { style: "margin:0" }, `Short under 0.5 months (pilot threshold) · top-up norm 2 months (Doc 03 p.3)${fefo ? ` · FEFO = packs shipped past an older batch, ${date(res.fefo.from)} to ${date(res.fefo.to)}` : ""}.`),
        res.stranded_note ? h("p", { style: "margin:8px 0 0" }, res.stranded_note) : null)),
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
      h("span", {}, h("b", {}, v.cnf_city), ` ${cnf}`, fefo && fefo[cnf] > 0 ? h("span", { class: "pill tone-bad", style: "margin-left:6px;font-size:10.5px;padding:0 6px" }, `FEFO ${fefo[cnf]}%`) : null),
      h("div", { class: "bar-track" }, h("div", { class: `bar-fill ${c < 0.5 ? "bad" : c > 2 ? "warn" : "ok"}`, style: `width:${pos(c)}` }),
        h("div", { class: "bar-mark", style: `left:${pos(0.5)}` }), h("div", { class: "bar-mark", style: `left:${pos(2)}` }),
        cnf === first ? [h("span", { class: "bar-mark-label", style: `left:${pos(0.5)}` }, "0.5"), h("span", { class: "bar-mark-label", style: `left:${pos(2)}` }, "2 months")] : null),
      h("b", { class: "num" }, `${c}`));
  }));
}

const keyOf = (i) => `allocation:${current.result.as_of}:${i.kind}:${i.sku_code || ""}:${i.to_cnf || ""}:${i.from_cnf || ""}:${i.batch_no || ""}`;

function drawList() {
  const items = current.result.items;
  const done = items.filter((i) => UI.decision(keyOf(i))).length;
  UI.$("list").replaceChildren(UI.progress(done, items.length, `Review of ${date(current.result.as_of)}`), ...KINDS.map((k) => {
    const mine = items.filter((i) => i.kind === k.kind);
    if (!mine.length) return null;
    return h("div", {},
      h("div", { class: "group-head" }, h("h3", {}, `${k.title} · ${mine.length}`),
        h("span", { class: `pill tone-${k.tone}` }, `${mine.filter((i) => UI.decision(keyOf(i))).length}/${mine.length}`)),
      h("ul", { class: "items" }, mine.map((i) => h("li", {}, h("button", { class: `item${selected === i ? " active" : ""}`, onclick: () => select(i) },
        h("div", { class: "top" }, h("span", { class: "name" }, listName(i)),
          UI.decision(keyOf(i)) ? h("span", { class: "done" }, "✓") : i.value_inr ? h("span", { class: "small muted" }, inr(i.value_inr)) : null),
        h("div", { class: "sub" }, listSub(i)))))));
  }));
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
  const rows = (i.evidence || []).length;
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
    links: [["Full trace", () => why(i)], [`Data rows (${rows})`, () => why(i)]],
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
