// Overview: three users, one system. Who uses it and when, what the last scheduled run found, how it is built,
// and the check-set score.
const { h, api, num, inr, dateTime, kindBadge } = UI;
UI.nav("home");

const USERS = [
  {
    href: "/claims.html", av: "", initials: "NB", name: "Neha Bansal", job: "Controller · Commercial Finance",
    decides: "Credit notes for expiry, breakage and short-supply claims", when: "Every morning, after the 07:00 run",
    part: "claims", stat: (r) => {
      const s = r.summary, v = s.lines_by_verdict;
      return `${s.emails} emails · ${s.claim_lines} claim lines: ${v.REJECT} to reject, ${v["NEEDS A PERSON"]} need a person, ${v.ELIGIBLE} eligible · ${s.status_queries} status queries`;
    },
  },
  {
    href: "/allocation.html", av: "b", initials: "VK", name: "Vaishali Kapoor & Kavita Rao", job: "Demand Planning · Head of Supply Chain",
    decides: "Stock returns to CDC and re-allocation between C&Fs", when: "Each month, on the new C&F stock snapshot",
    part: "allocation", stat: (r) => {
      const s = r.summary;
      return `${s.short_pairs} short C&F × SKU pairs · ${s.moves} moves worth ${inr(s.value_to_move_inr)} · ${s.stranded} stranded batches (${inr(s.stranded_value_inr)})`;
    },
  },
  {
    href: "/schemes.html", av: "c", initials: "AS", name: "Arjun Sethi", job: "NSM, Primary Care · with Sales Ops",
    decides: "Quarter-end scheme terms per order", when: "Quarter-end, from the 22nd of the last month",
    part: "schemes", stat: (r) => {
      const s = r.summary, v = s.lines_by_verdict;
      return `${num(s.order_lines)} scheme orders from ${s.stockists} stockists · ${v["HOLD SCHEME TERMS"]} below the minimum · free goods ${s.free_if_all_filled_pct}% of primary if all filled (cap ${s.cap_pct}%)`;
    },
  },
];

const main = UI.$("main");
main.append(
  h("section", { class: "card hero" },
    h("div", { class: "eyebrow" }, "Project Sankalp · Pilot"),
    h("h1", {}, "Three users, one system"),
    h("p", {}, "Weekly action on claims, stock placement and scheme terms, with a person deciding every time. "
      + "Each screen opens on its latest scheduled run; every recommendation shows what the model did, what the code decided, "
      + "the data rows behind it, and the guards that ran."),
    h("div", { class: "principles" },
      h("div", { class: "principle" }, h("b", {}, "Code decides"), h("span", { class: "small muted" }, "Every rule is plain Python with a test and a policy clause.")),
      h("div", { class: "principle" }, h("b", {}, "The model reads and explains"), h("span", { class: "small muted" }, "It turns emails into a form and results into sentences. Guards check both.")),
      h("div", { class: "principle" }, h("b", {}, "A person approves"), h("span", { class: "small muted" }, "Nothing is posted to SAP. Credit notes, stock moves and scheme terms stay with their owner.")))),
  h("section", { class: "users", id: "users" }),
  h("section", { class: "card", id: "proof" }, UI.loading("Loading how it is built…")),
);

Promise.all([api("/api/system"), ...USERS.map((u) => api(`/api/runs/${u.part}/latest`).catch(() => null))])
  .then(([sys, ...runs]) => { drawUsers(runs); drawProof(sys); })
  .catch((err) => main.append(UI.errorBox(err)));

function drawUsers(runs) {
  UI.$("users").replaceChildren(...USERS.map((u, i) => {
    const run = runs[i];
    return h("a", { class: "card user-card", href: u.href },
      h("div", { class: "persona" }, h("div", { class: `avatar ${u.av}` }, u.initials),
        h("div", {}, h("h2", { style: "font-size:17px" }, u.name), h("div", { class: "small muted" }, u.job))),
      h("div", {}, h("div", { class: "eyebrow" }, "Decides"), h("div", {}, u.decides)),
      h("div", {}, h("div", { class: "eyebrow" }, "Uses it"), h("div", {}, u.when)),
      run ? h("div", { class: "callout", style: "padding:10px 12px" },
        h("div", { class: "eyebrow" }, `Last run · ${dateTime(run.record.generated_at)} · ${run.record.model_calls} model calls`),
        h("div", { class: "stat" }, u.stat(run.result)))
        : h("div", { class: "callout warn" }, "No saved run yet: run scripts/run_batch.py"),
      h("span", { class: "btn primary", style: "justify-self:start" }, "Open workspace →"));
  }));
}

function drawProof(sys) {
  const cs = sys.check_set;
  const nodes = sys.graphs.flatMap((g) => g.nodes);
  const model = nodes.filter((n) => n.kind === "model").length;
  UI.$("proof").replaceChildren(
    h("div", { class: "title-row" },
      h("div", {}, h("div", { class: "eyebrow" }, "How it is built"), h("h2", {}, "Four LangGraph graphs, one data layer")),
      h("div", { class: "row" },
        h("span", { class: "pill tone-code" }, `${nodes.length - model} code steps`),
        h("span", { class: "pill tone-model" }, `${model} model steps`),
        cs ? h("a", { class: `pill dot ${cs.agreed_passed === cs.agreed_run ? "tone-ok" : "tone-bad"}`, href: "/lab.html" },
          `Check set: ${cs.agreed_passed} / ${cs.agreed_run} agreed scenarios pass`) : null)),
    h("div", { class: "graphs" }, sys.graphs.map((g) => h("figure", { class: "graph", style: "margin:0" },
      h("img", { src: g.image, alt: `${g.name} graph`, loading: "lazy" }),
      h("figcaption", {}, h("b", {}, `Part ${g.part} · ${g.name.replace("_", " ")}`),
        h("div", { class: "chips" }, g.nodes.map((n) => h("span", { class: `pill ${n.kind === "model" ? "tone-model" : "tone-code"}`, style: "font-size:11px;padding:1px 7px" }, n.id))))))),
    h("div", { class: "title-row", style: "margin-top:18px" }, h("h3", {}, "Data read (no database, no vector store)"),
      h("span", { class: "small muted" }, "Loaded once, cleaned with the same rules as the analysis notebooks")),
    h("div", { class: "table-wrap" }, UI.table(["File", "Rows", "Fingerprint"],
      sys.data_files.map((f) => [f.file, num(f.rows), h("code", {}, f.sha256)]), { num: [1] })),
    h("div", { class: "title-row", style: "margin-top:18px" }, h("h3", {}, "Saved scheduled runs"),
      h("span", { class: "small muted" }, "Open any one for its full run record")),
    h("div", { class: "table-wrap" }, UI.table(["Part", "Run", "Schedule", "Model calls", "Cost", "Seconds", ""],
      sys.runs.map((r) => [r.part, r.run_id, r.schedule, num(r.model_calls), `$${r.tokens_and_cost.usd}`, r.seconds,
        h("button", { class: "btn small", onclick: () => UI.openRecord(r) }, "Record")]), { num: [3, 5] })));
}
