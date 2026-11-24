// Vaishali Kapoor and Kavita Rao: the monthly allocation review. Cover by C&F, FEFO, and a worklist of
// moves (return to CDC, then allocate), short C&Fs with no source, and stranded batches.
const { h, api, num, inr, date } = UI;
UI.nav("allocation");

const KINDS = [
  { kind: "PROPOSE MOVE", title: "Moves to approve", hint: "Return to CDC, then allocate · Head of Supply Chain approves", tone: "ok",
    owner: "Kavita Rao (Head of Supply Chain)",
    actions: [{ id: "approve", label: "Approve: raise return to CDC", primary: true }, { id: "reject", label: "Reject", needsReason: true }, { id: "escalate", label: "Escalate", needsReason: true }] },
  { kind: "NO SOURCE", title: "Short, nothing to move", hint: "Needs a supply plan, not a move", tone: "warn",
    owner: "Vaishali Kapoor (Demand Planning)",
    actions: [{ id: "plan", label: "Add to supply plan", primary: true }, { id: "dismiss", label: "Dismiss", needsReason: true }] },
  { kind: "RAISE WITH C&F", title: "Stranded batches", hint: "Unmoved 3 months; destroyed once blocked", tone: "bad",
    owner: "Kavita Rao with the RDM (Hooghly: Subhajit Banerjee)",
    actions: [{ id: "raise", label: "Raise with the C&F", primary: true }, { id: "dismiss", label: "Dismiss", needsReason: true }] },
];

let current = null;
let selected = null;
let savedRuns = [];

Promise.all([api("/api/allocation/dates"), api("/api/runs")]).then(([dates, runs]) => {
  savedRuns = runs.filter((r) => r.part === "allocation");
  const monthly = dates.filter((d) => d >= "2026-03-31").reverse();
  const pick = h("select", { "aria-label": "Snapshot date" }, monthly.map((d) =>
    h("option", { value: d }, `${date(d)}${savedRuns.some((r) => r.run_id === d) ? " · saved run" : " · run live"}`)));
  pick.addEventListener("change", () => load(pick.value));
  UI.$("runbar").replaceChildren(h("div", { class: "fact" }, pick, h("span", {}, "Snapshot date")));
  load(savedRuns[0]?.run_id || monthly[0]);
  pick.value = savedRuns[0]?.run_id || monthly[0];
}).catch((err) => UI.$("body").append(UI.errorBox(err)));

async function load(asOf) {
  const body = UI.$("body");
  const saved = savedRuns.some((r) => r.run_id === asOf);
  body.replaceChildren(UI.loading(saved ? "Loading the saved run…" : "Running the review live: code finds every move, the model explains each (about 20 s)…"));
  try {
    if (saved) {
      const r = await api(`/api/runs/allocation/${asOf}`);
      current = { result: r.result, record: r.record, live: false };
    } else {
      const r = await api("/api/allocation", { as_of: asOf });
      current = { result: r, record: r.record, live: true };
    }
    draw();
  } catch (err) { body.replaceChildren(UI.errorBox(err)); }
}

function draw() {
  const res = current.result, s = res.summary;
  const bar = UI.$("runbar");
  bar.replaceChildren(bar.firstChild, UI.fact("Run", current.live ? "Live run" : "Monthly scheduled run"), ...UI.runFacts(current.record));
  if (res.problems?.length) return UI.$("body").replaceChildren(h("div", { class: "callout warn" }, h("h3", {}, "Not found"), res.problems.join(" ")));
  const fefo = res.fefo?.found ? res.fefo.breach_pct : null;
  UI.$("body").replaceChildren(
    h("section", { class: "tiles" },
      tile(num(s.short_pairs), "short C&F × SKU pairs", "warn"), tile(num(s.moves), "moves proposed", "ok"),
      tile(num(s.packs_to_move), "packs to move"), tile(inr(s.value_to_move_inr), "value at PTS"),
      tile(num(s.no_source), "short with no source", "warn"), tile(inr(s.stranded_value_inr), `in ${s.stranded} stranded batches`, "bad")),
    h("section", { class: "card" },
      h("div", { class: "title-row" }, h("h2", { style: "font-size:16px" }, "Months of cover by C&F"),
        h("span", { class: "small muted" }, `National ${s.national_cover} months · short under 0.5 (pilot threshold) · top-up norm 2 months (Doc 03 p.3)`)),
      coverBars(s.cover_by_cnf, fefo),
      res.stranded_note ? h("p", { class: "small muted" }, res.stranded_note) : null,
      fefo ? h("p", { class: "small muted" }, `FEFO breach = share of packs dispatched ${date(res.fefo.from)} to ${date(res.fefo.to)} while an older batch of the same SKU stayed on the shelf. Target 0% (Doc 03 p.4).`) : null),
    h("section", { class: "work" }, h("aside", { class: "card flush list", id: "list" }), h("div", { class: "stack", id: "detail" })));
  drawList();
  select(res.items[0]);
}

const tile = (n, lbl, cls = "") => h("div", { class: `tile ${cls}` }, h("div", { class: "num" }, n), h("div", { class: "lbl" }, lbl));

function coverBars(byCnf, fefo) {
  const max = 6;
  const pos = (v) => `${Math.min(v, max) / max * 100}%`;
  return h("div", { class: "bars", style: "margin-top:22px" }, Object.entries(byCnf).map(([cnf, v]) => {
    const c = v.cover ?? 0;
    const cls = c < 0.5 ? "bad" : c > 2 ? "warn" : "ok";
    return h("div", { class: "bar-row" },
      h("span", {}, h("b", {}, cnf), ` ${v.cnf_city}`, fefo && fefo[cnf] > 0 ? h("span", { class: "pill tone-bad", style: "margin-left:6px;font-size:10.5px;padding:0 6px" }, `FEFO ${fefo[cnf]}%`) : null),
      h("div", { class: "bar-track" }, h("div", { class: `bar-fill ${cls}`, style: `width:${pos(c)}` }),
        h("div", { class: "bar-mark", style: `left:${pos(0.5)}` }), h("div", { class: "bar-mark", style: `left:${pos(2)}` }),
        cnf === Object.keys(byCnf)[0] ? [h("span", { class: "bar-mark-label", style: `left:${pos(0.5)}` }, "0.5"), h("span", { class: "bar-mark-label", style: `left:${pos(2)}` }, "2 months")] : null),
      h("b", { class: "num" }, `${c}`));
  }));
}

const keyOf = (i) => `allocation:${current.result.as_of}:${i.kind}:${i.sku_code || ""}:${i.to_cnf || ""}:${i.from_cnf || ""}:${i.batch_no || ""}`;

function drawList() {
  const items = current.result.items;
  UI.$("list").replaceChildren(...KINDS.map((k) => {
    const mine = items.filter((i) => i.kind === k.kind);
    if (!mine.length) return null;
    const done = mine.filter((i) => UI.decision(keyOf(i))).length;
    return h("div", {},
      h("div", { class: "group-head" }, h("div", {}, h("h3", {}, `${k.title} · ${mine.length}`), h("div", { class: "hint" }, k.hint)),
        h("span", { class: `pill tone-${k.tone}` }, `${done}/${mine.length} done`)),
      h("ul", { class: "items" }, mine.map((i) => h("li", {}, h("button", { class: `item${selected === i ? " active" : ""}`, onclick: () => select(i) },
        h("div", { class: "top" }, h("span", { class: "name" }, i.title),
          UI.decision(keyOf(i)) ? h("span", { class: "done" }, "✓ decided") : i.value_inr ? h("span", { class: "small muted" }, inr(i.value_inr)) : null),
        h("div", { class: "sub" }, subline(i)))))));
  }));
}

function subline(i) {
  if (i.kind === "PROPOSE MOVE") return `${i.id} · ${num(i.packs)} packs · ${i.batches.length} batch${i.batches.length > 1 ? "es" : ""}`;
  if (i.kind === "NO SOURCE") return `${i.id} · ${i.checks.at(-1).reason.replace("No move: ", "")}`;
  return `${i.id} · ${num(i.packs)} packs · blocked from ${date(i.block_date)}`;
}

function select(i) {
  if (!i) return;
  selected = i;
  drawList();
  const k = KINDS.find((x) => x.kind === i.kind);
  UI.$("detail").replaceChildren(h("article", { class: `verdict ${UI.tone(i.verdict)}` },
    h("div", { class: "verdict-head" },
      h("div", {}, h("div", { class: "eyebrow" }, `${i.id}${current.live ? " · live run" : ""}`), h("div", { class: "verdict-label" }, i.verdict),
        h("div", { class: "verdict-line" }, i.title)),
      h("div", { class: "verdict-side" }, i.value_inr ? h("b", {}, `${inr(i.value_inr)} at PTS`) : null, h("span", {}, `Decides: ${k.owner}`),
        h("button", { class: "btn small", onclick: () => why(i) }, "Why? See the trace"))),
    h("div", { class: "verdict-body" },
      h("p", { class: "explanation" }, i.explanation),
      h("span", { class: "by" }, UI.kindBadge(i.explained_by === "model" ? "model" : "code"),
        i.explained_by === "model" ? "Written by the model; every number checked against the results" : "Template from the check reasons"),
      i.batches ? h("div", { class: "table-wrap" }, UI.table(["Batch to send", "Expiry", "Packs"],
        i.batches.map((b) => [h("code", {}, b.batch_no), date(b.expiry_date), num(b.packs)]), { num: [2] })) : null,
      UI.checks(i.checks)),
    current.live ? h("div", { class: "actions" }, h("span", { class: "small muted" }, "Live run: decisions are recorded on the scheduled run.")) : UI.decisionBar(keyOf(i), k.owner, k.actions, drawList)));
}

function why(i) {
  UI.why({
    title: `${i.id} · ${i.title}`, subtitle: `Allocation review as of ${date(current.result.as_of)}`,
    verdict: i.verdict, model: [], explanation: i.explanation, explainedBy: i.explained_by, explainPrompt: "explain_allocation",
    checks: i.checks, evidence: i.evidence,
    guards: [
      ["ok", "Every number in this recommendation was computed by code from the stock snapshot; the model only explains."],
      ["ok", "Norms are policy values in config.py with their source: 2-month top-up and 1.2-month shipment cap (Doc 03 p.3); 0.5-month short threshold is a pilot choice, labelled."],
      ...(i.kind === "PROPOSE MOVE" ? [["ok", "Batches that would enter the 60-day block during the 14-day return are never proposed."]] : []),
      UI.numberGuard(i.explained_by),
    ],
    trace: current.result.trace, record: current.record,
  });
}
