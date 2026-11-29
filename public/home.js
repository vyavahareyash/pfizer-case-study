// Overview: three users, one system. Who uses it and when, what the last scheduled run found, how it is built,
// and the check-set score.
const { h, api, num, inr, dateTime, kindBadge } = UI;
UI.nav("home");

const USERS = [
  {
    href: "/claims.html", av: "", initials: "NB", name: "Neha Bansal", job: "Controller · Commercial Finance", screen: "Claims Desk",
    built: "A claims checker. It reads each stockist's claim email and recommends reject, approve, or ask a person, with the policy reason.",
    how: ["The model copies the claim from the email into a form", "Code checks it against sales and claims records", "Neha's team confirms or overrides"],
    when: "Every morning, after the 07:00 run",
    part: "claims", stat: (r) => {
      const s = r.summary, v = s.lines_by_verdict;
      return `${s.emails} emails: ${v.REJECT} lines to reject, ${v["NEEDS A PERSON"]} need a person, ${v.ELIGIBLE} ready to approve`;
    },
  },
  {
    href: "/allocation.html", av: "b", initials: "VK", name: "Vaishali Kapoor & Kavita Rao", job: "Demand Planning · Head of Supply Chain", screen: "Allocation Review",
    built: "A stock alert. It finds warehouses (C&Fs) running short, where to move stock from, and batches stuck close to expiry.",
    how: ["Code reads the monthly C&F stock snapshot", "Code sizes each move and dates each stuck batch", "Kavita approves every move"],
    when: "Each month, on the new C&F stock snapshot",
    part: "allocation", stat: (r) => {
      const s = r.summary;
      return `${s.moves} moves worth ${inr(s.value_to_move_inr)} · ${s.stranded} stranded batches worth ${inr(s.stranded_value_inr)}`;
    },
  },
  {
    href: "/schemes.html", av: "c", initials: "AS", name: "Arjun Sethi", job: "NSM, Primary Care · with Sales Ops", screen: "Scheme Review",
    built: "A scheme check. It flags quarter-end orders too small for free goods and shows when free goods pass the 3% cap.",
    how: ["Code checks every scheme order in date order", "Code keeps a running total against the cap", "Arjun accepts, overrides or escalates"],
    when: "Quarter-end, from the 22nd of the last month",
    part: "schemes", stat: (r) => {
      const s = r.summary, v = s.lines_by_verdict;
      return `${num(s.order_lines)} scheme orders · ${v["HOLD SCHEME TERMS"]} below the minimum · free goods ${s.free_if_all_filled_pct}% if all filled (cap ${s.cap_pct}%)`;
    },
  },
];

const main = UI.$("main");
main.append(
  h("section", { class: "hero" },
    h("div", { class: "eyebrow" }, "Project Sankalp · Pilot"),
    h("h1", {}, "Three users, one system"),
    h("p", {}, "This pilot does the checking work for three teams: stockist claims, where stock sits, and quarter-end scheme orders. "
      + "Each screen lists what needs a decision and why, and a person makes every decision. Pick a team below to open its screen."),
    h("div", { class: "principles" },
      h("div", { class: "principle" }, h("b", {}, "Written rules decide"), h("span", { class: "small muted" }, "Each rule comes from a company policy, is tested, and names its clause.")),
      h("div", { class: "principle" }, h("b", {}, "The AI model only reads and explains"), h("span", { class: "small muted" }, "It turns emails into a form and results into sentences. Code checks both.")),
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
      h("div", {}, h("div", { class: "eyebrow" }, "What we built"), h("div", {}, u.built)),
      h("div", {}, h("div", { class: "eyebrow" }, "How it works"), h("ol", { class: "how" }, u.how.map((s) => h("li", {}, s)))),
      h("div", {}, h("div", { class: "eyebrow" }, "When they use it"), h("div", {}, u.when)),
      run ? h("div", { class: "callout", style: "padding:12px" },
        h("div", { class: "eyebrow" }, `Latest run · ${dateTime(run.record.generated_at)}`),
        h("div", { class: "stat" }, u.stat(run.result)))
        : h("div", { class: "callout warn" }, "No saved run yet: run scripts/run_batch.py"),
      h("span", { class: "open" }, `Open the ${u.screen} →`));
  }));
}

function drawProof(sys) {
  const cs = sys.check_set;
  const nodes = sys.graphs.flatMap((g) => g.nodes);
  const model = nodes.filter((n) => n.kind === "model").length;
  UI.$("proof").replaceChildren(
    h("div", { class: "title-row", style: "margin:0" },
      h("div", {}, h("div", { class: "eyebrow" }, "For technical reviewers"), h("h2", {}, "How it is built"),
        h("div", { class: "small muted" }, `Four LangGraph graphs on one data layer: ${nodes.length - model} code steps, ${model} model steps.`)),
      cs ? h("a", { class: `pill dot ${cs.agreed_passed === cs.agreed_run ? "tone-ok" : "tone-bad"}`, href: "/lab.html" },
        `Check set: ${cs.agreed_passed} / ${cs.agreed_run} agreed scenarios pass`) : null),
    UI.more("Show the graphs, data files and saved runs", proofDetails(sys)));
}

function proofDetails(sys) {
  return [
    h("div", { class: "graphs" }, sys.graphs.map((g) => h("figure", { class: "graph", style: "margin:0" },
      h("img", { src: g.image, alt: `${g.name} graph`, loading: "lazy" }),
      h("figcaption", {}, h("b", {}, `Part ${g.part} · ${g.name.replace("_", " ")}`),
        h("div", { class: "chips" }, g.nodes.map((n) => h("span", { class: `pill ${n.kind === "model" ? "tone-model" : "tone-code"}`, style: "font-size:11px;padding:0 6px" }, n.id))))))),
    h("div", { class: "title-row", style: "margin-top:18px" }, h("h3", {}, "Data read (no database, no vector store)"),
      h("span", { class: "small muted" }, "Loaded once, cleaned with the same rules as the analysis notebooks")),
    h("div", { class: "table-wrap" }, UI.table(["File", "Rows", "Fingerprint"],
      sys.data_files.map((f) => [f.file, num(f.rows), h("code", {}, f.sha256)]), { num: [1] })),
    h("div", { class: "title-row", style: "margin-top:18px" }, h("h3", {}, "Saved scheduled runs"),
      h("span", { class: "small muted" }, "Open any one for its full run record")),
    h("div", { class: "table-wrap" }, UI.table(["Part", "Run", "Schedule", "Model calls", "Cost", "Seconds", ""],
      sys.runs.map((r) => [r.part, r.run_id, r.schedule, num(r.model_calls), `$${r.tokens_and_cost.usd}`, r.seconds,
        h("button", { class: "btn small", onclick: () => UI.openRecord(r) }, "Record")]), { num: [3, 5] })),
  ];
}
