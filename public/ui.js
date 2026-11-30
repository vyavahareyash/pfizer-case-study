// Shared by every screen: DOM helper, API, formatting, run bar, process trace, the four-layer "Why?" drawer,
// and the person's decisions (kept in this browser only: the pilot posts nothing to SAP).
// Every server value is written with textContent, never innerHTML.

const UI = (() => {
  const $ = (id) => document.getElementById(id);

  function h(tag, attrs = {}, ...children) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    }
    for (const c of children.flat(Infinity)) {
      if (c == null || c === false) continue;
      el.append(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return el;
  }

  async function api(path, body) {
    const res = await fetch(path, body
      ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
      : {});
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const d = Array.isArray(data.detail) ? data.detail.map((x) => x.msg).join("; ") : data.detail || data.error;
      throw new Error(d || `Server returned ${res.status}`);
    }
    return data;
  }

  // ---------- formatting ----------
  const num = (n) => (n == null ? "–" : Number(n).toLocaleString("en-IN"));
  function inr(n) {
    if (n == null) return "–";
    const a = Math.abs(n);
    if (a >= 1e7) return `₹${(n / 1e7).toFixed(2)} cr`;
    if (a >= 1e5) return `₹${(n / 1e5).toFixed(2)} lakh`;
    return `₹${Math.round(n).toLocaleString("en-IN")}`;
  }
  function date(iso) {
    if (!iso) return "";
    const d = new Date(String(iso).length === 10 ? iso + "T00:00:00" : iso);
    return isNaN(d) ? String(iso) : d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
  }
  function dateTime(iso) {
    const d = new Date(iso);
    return isNaN(d) ? String(iso) : d.toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
  }
  const label = (s) => String(s).replaceAll("_", " ");
  // Display only: group bare integers of 4+ digits the en-IN way (18002 → 18,002, ₹232198 → ₹2,32,198) and keep
  // codes like CF-N02 on one line. Skips years, leading zeros, and digits inside codes, invoices, dates and decimals.
  function prose(s, check) {
    if (s == null) return s;
    const text = String(s).replace(/(?<![\w./:-])\d{4,}(?![\w/:-]|\.\d)/g, (d) =>
      d[0] === "0" || /^(19|20)\d\d$/.test(d) ? d : Number(d).toLocaleString("en-IN"));
    return cites(text, check, (t) => t.split(/\b([A-Z]{2,}-[A-Z0-9]+)\b/).map((part, i) => i % 2 ? h("span", { class: "nowrap" }, part) : part));
  }

  // Policy words behind each check (config.POLICY_QUOTES via /api/policy), loaded once.
  let policyCache = null;
  const policy = () => (policyCache ||= api("/api/policy").catch(() => ({})));

  // Citations in text ("§5.2", "Doc 03 p.3") get the policy words as a hover tooltip. A § cite is one section
  // of Doc 02 wherever it appears; a page cite only resolves inside a check, since one page holds many clauses.
  function cites(text, check, wrap = (t) => t) {
    return String(text).split(/(§\d+\.\d+|Doc \d\d p\.\d+)/).map((part, i) => {
      if (i % 2 === 0) return wrap(part);
      const el = h("span", {}, part);
      policy().then((p) => {
        const [, sec] = part.match(/^§(\d+\.\d+)$/) || [];
        const [, doc, page] = part.match(/^Doc (\d\d) p\.(\d+)$/) || [];
        const hit = sec ? Object.values(p).flat().filter((q) => q.doc === "02" && (q.section === sec || q.section.startsWith(`${sec} `)))
          : (p[check] || []).filter((q) => q.doc === doc && q.page === Number(page));
        // One group per document section, so §5.2 reads as one heading with its lines under it.
        const groups = new Map();
        for (const q of new Map(hit.map((x) => [x.quote, x])).values()) {
          const key = `${q.doc}|${q.page}|${q.section}`;
          groups.set(key, [...(groups.get(key) || []), q]);
        }
        if (!groups.size) return;
        const btn = h("a", { href: "#", class: "cite-ref", "aria-haspopup": "dialog",  // a link wraps with the text; a button would not
          onclick: (e) => { e.preventDefault(); e.stopPropagation(); openPop(btn, [...groups.values()]); } }, part);
        el.replaceWith(btn);
      });
      return el;
    });
  }

  // The policy panel: opens on click, closes on ✕, Esc, a click outside, or scrolling the page behind it.
  let pop = null, popFor = null, popAt = 0;
  function closePop() { pop?.remove(); pop = popFor = null; }
  function openPop(btn, groups) {
    const again = popFor === btn;
    closePop();
    if (again) return;
    pop = document.body.appendChild(h("div", { class: "cite-pop", role: "dialog", "aria-label": `Policy behind ${btn.textContent}` },
      h("button", { type: "button", class: "cite-x", "aria-label": "Close", onclick: closePop }, "✕"),
      groups.map((qs) => h("section", {},
        h("div", { class: "cite-doc" }, qs[0].doc_title),
        h("div", { class: "cite-sec" }, `${/^\d/.test(qs[0].section) ? "§" : ""}${qs[0].section} · page ${qs[0].page}`),
        qs.map((q) => h("blockquote", {}, `"${q.quote}"`))))));
    popFor = btn; popAt = Date.now();
    const r = btn.getBoundingClientRect();
    pop.style.left = `${Math.max(8, Math.min(r.left, innerWidth - pop.offsetWidth - 8))}px`;
    pop.style.top = `${r.bottom + 8 + pop.offsetHeight > innerHeight ? Math.max(8, r.top - pop.offsetHeight - 8) : r.bottom + 8}px`;
    pop.querySelector(".cite-x").focus({ preventScroll: true });
  }
  document.addEventListener("click", (e) => { if (pop && !pop.contains(e.target)) closePop(); });
  window.addEventListener("keydown", (e) => {  // capture, so Esc closes the panel before it closes the drawer
    if (pop && e.key === "Escape") { e.stopImmediatePropagation(); const b = popFor; closePop(); b.focus(); }
  }, true);
  // Scrolling still coasting from a trackpad right after the click should not close what was just opened.
  window.addEventListener("scroll", (e) => { if (pop && !pop.contains(e.target) && Date.now() - popAt > 400) closePop(); }, true);
  const TONE = {
    ELIGIBLE: "ok", "APPROVE TERMS": "ok", "PROPOSE MOVE": "ok", PASS: "ok", STATUS: "info",
    "NEEDS A PERSON": "warn", "NEEDS CFO APPROVAL": "warn", "NO SOURCE": "warn", DOUBT: "warn", "RAISE WITH C&F": "warn",
    REJECT: "bad", "HOLD SCHEME TERMS": "bad", FAIL: "bad", INFO: "info",
  };
  const tone = (v) => TONE[v] || "info";
  const verdictPill = (v) => h("span", { class: `pill dot tone-${tone(v)}` }, v);
  const kindBadge = (k) => h("span", { class: `kind tone-${k === "model" ? "model" : "code"}` }, k);

  // ---------- states ----------
  const loading = (text) => h("div", { class: "loading" }, h("div", { class: "spinner" }), text || "Loading…");
  const errorBox = (err) => h("div", { class: "callout bad" }, h("h3", {}, "Something went wrong"),
    h("p", {}, err.message || String(err)), h("p", { class: "small" }, "Nothing was decided. Try again, or check /api/health."));

  // ---------- health in the top bar ----------
  function health() {
    const pill = $("health");
    if (!pill) return;
    api("/api/health").then((x) => {
      pill.className = `pill dot ${x.model_key_set ? "tone-ok" : "tone-warn"}`;
      pill.textContent = x.model_key_set ? "Model connected" : "Model off · code still runs";
    }).catch(() => { pill.className = "pill dot tone-bad"; pill.textContent = "Server unreachable"; });
  }

  // ---------- run bar ----------
  function runFacts(rec, extra = []) {
    if (!rec) return [];
    const c = rec.tokens_and_cost || {};
    return [
      ...extra,
      fact("Generated", dateTime(rec.generated_at)),
      fact("Model calls", num(rec.model_calls)),
      fact("Tokens", num((c.input_tokens || 0) + (c.output_tokens || 0))),
      fact("Cost", c.usd == null ? "–" : `$${c.usd} · ₹${c.inr}`),
      fact("Time", `${rec.seconds} s`),
      h("button", { class: "btn small", onclick: () => openRecord(rec) }, "Run record"),
    ];
  }
  const fact = (lbl, value) => h("div", { class: "fact" }, h("b", {}, value), h("span", {}, lbl));

  function openRecord(rec) {
    const c = rec.tokens_and_cost || {};
    drawer(`Run record · ${rec.part}`, "What produced this result, and what it cost.", [
      h("div", { class: "layer" }, h("div", { class: "layer-body" }, h("dl", { class: "kv" },
        kv("Schedule", rec.schedule), kv("Parameters", JSON.stringify(rec.params)),
        kv("Generated", dateTime(rec.generated_at)), kv("Seconds", rec.seconds),
        kv("Model", rec.model), kv("Model calls", rec.model_calls),
        kv("Tokens in / out", `${num(c.input_tokens)} / ${num(c.output_tokens)}`),
        kv("Estimated cost", c.usd == null ? "–" : `$${c.usd} (₹${c.inr})`), kv("Price basis", rec.price_basis),
        kv("Code commit", rec.code_commit)))),
      h("div", { class: "layer" }, h("div", { class: "layer-head" }, h("h3", {}, "Prompt versions")),
        h("div", { class: "layer-body" }, h("dl", { class: "kv" },
          Object.entries(rec.prompts || {}).map(([k, v]) => kv(label(k), h("code", {}, v)))),
          h("p", { class: "small muted" }, "A version is a fingerprint of the exact prompt text: any change to the prompt changes it."))),
      h("div", { class: "layer" }, h("div", { class: "layer-head" }, h("h3", {}, "Data files read")),
        h("div", { class: "layer-body table-wrap" }, table(["File", "Rows", "Fingerprint"],
          (rec.data_files || []).map((f) => [f.file, num(f.rows), h("code", {}, f.sha256)])))),
    ]);
  }
  const kv = (k, v) => [h("dt", {}, k), h("dd", {}, v)];

  function table(head, rows, opts = {}) {
    return h("table", {},
      h("thead", {}, h("tr", {}, head.map((x, i) => h("th", { class: opts.num?.includes(i) ? "num" : null }, x)))),
      h("tbody", {}, rows.map((r) => h("tr", {}, r.map((c, i) => h("td", { class: opts.num?.includes(i) ? "num" : null }, c))))));
  }

  // ---------- process trace ----------
  const NODE = {
    extract_claim: "Read email", verify_extraction: "Verify reading", check_lines: "Check lines", lookup_claim: "Look up claim",
    check_stockist: "Stockist", check_batch: "Batch & expiry", check_window: "Claim window", check_quantity: "Quantity",
    check_earlier_claims: "Earlier claims", check_invoice: "Invoice", decide: "Decide", explain: "Explain",
    guard_explanation: "Number guard", guard: "Number guard", load_stock: "Load stock", find_stranded: "Find stranded",
    measure_fefo: "Measure FEFO", plan_moves: "Plan moves", load_orders: "Load orders", load_primary: "Load primary sales",
    load_claim_back: "Claim-back history", group: "Group by stockist",
  };
  const PARALLEL = new Set(["check_stockist", "check_batch", "check_window", "check_quantity", "check_earlier_claims",
    "check_invoice", "load_stock", "find_stranded", "measure_fefo", "load_orders", "load_primary", "load_claim_back"]);

  function step(t) {
    return h("li", { class: `step ${t.kind === "model" ? "model" : ""}` },
      h("span", { class: "step-name" }, NODE[t.node] || t.node),
      h("span", { class: "step-meta" }, kindBadge(t.kind), `${t.ms} ms`),
      t.outcome != null ? h("span", { class: "step-out" }, String(t.outcome)) : null);
  }

  function trace(steps) {
    if (!steps || !steps.length) return h("p", { class: "muted small" }, "No trace.");
    const par = steps.filter((t) => PARALLEL.has(t.node));
    const rest = steps.filter((t) => !PARALLEL.has(t.node));
    const parts = [];
    if (par.length) parts.push(h("li", { class: "step", style: "border-style:dashed;background:transparent" },
      h("span", { class: "step-meta" }, `In parallel (${par.length})`), h("ul", { class: "steps" }, par.map(step))));
    rest.forEach((t) => { if (parts.length) parts.push(h("li", { class: "arrow" }, "→")); parts.push(step(t)); });
    return h("ol", { class: "steps" }, parts);
  }

  // ---------- checks and evidence ----------
  const CHECK = {
    stockist: "Stockist known", batch: "Batch & expiry", window: "Claim window", quantity: "Quantity vs supplied",
    earlier_claims: "Earlier claims", invoice: "Invoice", receiver_short: "Receiver is short", sender_long: "Sender is long",
    pickable_on_arrival: "Pickable on arrival", shipment_size: "Shipment size", route: "Route", source: "Source",
    unmoved: "Unmoved", block_date: "60-day block", fefo: "FEFO at this C&F", min_order: "Minimum order", cap: "3% cap",
    stockist_stock: "Stockist stock (§4.5)", no_history: "Purchase history", claim_back: "Claim-back history",
  };

  function checks(list) {
    return h("div", { class: "checks" }, list.map((c) => {
      const ev = c.evidence || [];
      return h("details", { class: "check" },
        h("summary", {},
          h("span", { class: `led ${c.result}`, title: c.result }),
          h("span", { class: "check-name" }, CHECK[c.check] || label(c.check)),
          h("span", { class: "check-reason" }, cites(c.reason, c.check)),
          h("span", { class: "check-count" }, ev.length ? `${ev.length} row${ev.length > 1 ? "s" : ""}` : c.result)),
        h("div", { class: "evidence" }, ev.length ? evidence(ev) : h("p", { class: "muted small" }, "No data rows for this check.")));
    }));
  }

  function evidence(rows) {
    return h("div", { class: "table-wrap" }, table(["Source", "Row", "Values used"], rows.map((r) => [
      r.source, h("code", {}, r.id),
      Object.entries(r.values || {}).filter(([k, v]) => v !== null && v !== "" && k !== "found")
        .map(([k, v]) => `${label(k)}: ${v}`).join(" · "),
    ])));
  }

  // ---------- the person's decision ----------
  const STORE = "sankalp.decisions.v1";
  function loadDecisions() { try { return JSON.parse(localStorage.getItem(STORE) || "{}"); } catch { return {}; } }
  function saveDecision(key, d) {
    const all = loadDecisions();
    if (d) all[key] = d; else delete all[key];
    try { localStorage.setItem(STORE, JSON.stringify(all)); } catch { /* storage blocked: decision lasts this page only */ }
  }
  const decision = (key) => loadDecisions()[key];

  // actions: [{id, label, primary?, needsReason?}]
  function decisionBar(key, who, actions, onChange) {
    const box = h("div", { class: "actions" });
    const draw = () => {
      const d = decision(key);
      if (d) {
        box.replaceChildren(
          h("span", { class: "audit" }, h("b", {}, `✓ ${d.label}`), ` by ${who} · ${dateTime(d.at)}`, d.reason ? ` · reason: ${d.reason}` : ""),
          h("span", { class: "spacer" }),
          h("button", { class: "btn small ghost", onclick: () => { saveDecision(key, null); draw(); onChange?.(); } }, "Undo"),
          h("span", { class: "small muted" }, "Demo: kept in this browser, not sent to SAP"));
        return;
      }
      box.replaceChildren(...actions.map((a) => h("button", {
        class: `btn ${a.primary ? "primary" : ""}`,
        onclick: () => a.needsReason ? askReason(a) : commit(a, ""),
      }, a.label)), h("span", { class: "spacer" }), h("span", { class: "small muted" }, `Decides: ${who}`));
    };
    const commit = (a, reason) => { saveDecision(key, { action: a.id, label: a.label, reason, at: new Date().toISOString() }); draw(); onChange?.(); };
    const askReason = (a) => {
      const input = h("input", { placeholder: `Reason for "${a.label}" (required)`, "aria-label": "Reason" });
      const ok = h("button", { class: "btn primary", onclick: () => input.value.trim() ? commit(a, input.value.trim()) : input.focus() }, "Save");
      box.replaceChildren(h("div", { class: "reason-box" }, input, ok, h("button", { class: "btn", onclick: draw }, "Cancel")));
      input.focus();
    };
    draw();
    return box;
  }

  // ---------- drawer ----------
  function drawer(title, subtitle, body) {
    closeDrawer();
    const back = h("div", { class: "drawer-back", id: "drawer-back", onclick: closeDrawer });
    const panel = h("aside", { class: "drawer", id: "drawer", role: "dialog", "aria-label": title },
      h("div", { class: "drawer-head" },
        h("div", { style: "flex:1" }, h("div", { class: "eyebrow" }, "Traceability"), h("h2", {}, title),
          subtitle ? h("div", { class: "small muted" }, subtitle) : null),
        h("button", { class: "btn small", onclick: closeDrawer, "aria-label": "Close" }, "Close")),
      h("div", { class: "drawer-body" }, body));
    document.body.append(back, panel);
    document.addEventListener("keydown", escClose);
  }
  const escClose = (e) => { if (e.key === "Escape") closeDrawer(); };
  function closeDrawer() {
    $("drawer")?.remove(); $("drawer-back")?.remove();
    document.removeEventListener("keydown", escClose);
  }

  let promptCache = null;
  const prompts = () => (promptCache ||= api("/api/prompts").catch(() => ({})));

  function layer(n, cls, title, sub, ...body) {
    return h("section", { class: `layer ${cls}` },
      h("div", { class: "layer-head" }, h("span", { class: "layer-num" }, n), h("div", {}, h("h3", {}, title),
        sub ? h("div", { class: "small muted" }, sub) : null)),
      h("div", { class: "layer-body" }, body));
  }
  const guardRow = (state, text) => h("div", { class: "guard-row" },
    h("span", { class: `icon ${state}` }, state === "ok" ? "✓" : state === "bad" ? "✕" : "!"), h("span", {}, text));

  // why: {title, subtitle, verdict, model: [{name, prompt, input, output}], explanation, explainedBy,
  //       checks, evidence (extra rows), guards: [[state, text]], trace, record, decisionsByModel}
  async function why(w) {
    const ps = await prompts();
    const promptBlock = (name) => ps[name] ? h("details", {}, h("summary", { class: "small" }, `Prompt "${label(name)}" · version `, h("code", {}, ps[name].version)),
      h("pre", { class: "block" }, ps[name].text)) : null;
    const allEvidence = [...(w.checks || []).flatMap((c) => c.evidence || []), ...(w.evidence || [])];
    drawer(w.title, w.subtitle, [
      w.verdict ? h("div", { class: "row" }, h("span", { class: "small muted" }, "Recommendation"), verdictPill(w.verdict),
        h("span", { class: "small muted" }, `· model decisions: ${w.decisionsByModel || 0}`)) : null,
      layer(1, "model", "What the model did", "Reads messy text into a fixed form, and explains a result. It decides nothing.",
        (w.model || []).map((m) => h("div", { class: "stack", style: "gap:6px" },
          h("div", { class: "row" }, kindBadge("model"), h("b", {}, m.name)), m.input ? h("div", { class: "small muted" }, "Input") : null,
          m.input ? h("pre", { class: "block" }, m.input) : null, m.output ? h("div", { class: "small muted" }, "Output") : null,
          m.output ? h("pre", { class: "block" }, m.output) : null, promptBlock(m.prompt))),
        h("div", { class: "stack", style: "gap:6px" },
          h("div", { class: "row" }, kindBadge(w.explainedBy === "model" ? "model" : "code"),
            h("b", {}, w.explainedBy === "model" ? "Explanation written by the model" : "Explanation from the template (code)")),
          h("p", { class: "explanation", style: "font-size:14px" }, w.explanation || "–"), promptBlock(w.explainPrompt))),
      layer(2, "code", "What the code decided", "Every rule is plain Python with a test; the policy clause is in each reason.",
        w.checks?.length ? checks(w.checks) : h("p", { class: "muted" }, "No checks ran.")),
      layer(3, "data", "The data behind it", `${allEvidence.length} rows from the data pack. Each value on screen comes from one of these.`,
        allEvidence.length ? evidence(allEvidence) : h("p", { class: "muted" }, "No rows.")),
      layer(4, "guard", "Guards that ran", "What stops a wrong or invented answer from reaching a person.",
        (w.guards || []).map(([s, t]) => guardRow(s, t))),
      h("section", { class: "layer" }, h("div", { class: "layer-head" }, h("h3", {}, "Process"),
        h("span", { class: "small muted" }, "every step, code or model, with its time")), h("div", { class: "layer-body" }, trace(w.trace))),
      w.record ? h("button", { class: "btn", onclick: () => openRecord(w.record) }, "Open the run record") : null,
    ]);
  }

  function numberGuard(explainedBy, extra = "") {
    return explainedBy === "model"
      ? ["ok", `Number guard passed: every number in the model's explanation appears in the check results${extra}.`]
      : ["warn", "Model text not used: the model was unavailable or its text had a number not in the results, so the template explains."];
  }

  const PAGES = [
    ["home", "/", "Overview"], ["claims", "/claims.html", "Claims"],
    ["allocation", "/allocation.html", "Allocation"], ["schemes", "/schemes.html", "Schemes"],
    ["lab", "/lab.html", "Scenario Lab"],
  ];
  function nav(active) {
    const top = h("header", { class: "topbar" },
      h("a", { class: "brand", href: "/" }, h("span", { class: "logo", "aria-hidden": "true" }, "S"),
        h("div", {}, h("div", { class: "brand-name" }, "Project Sankalp"), h("div", { class: "brand-sub" }, "Pfizer GM trade channel pilot"))),
      h("nav", { class: "nav", "aria-label": "Screens" }, PAGES.map(([id, href, text]) =>
        h("a", { href, class: id === active ? "active" : null, "aria-current": id === active ? "page" : null }, text))),
      h("span", { class: "spacer" }), h("span", { id: "health", class: "pill dot" }, "Checking…"));
    document.body.prepend(top);
    health();
  }

  // ---------- focus layout (design A) with the "How we got here" timeline (design C) ----------
  // What ran and when; model calls, cost and timing stay in the run record.
  function runLine(rec, what) {
    return h("div", { class: "runline" },
      h("span", {}, what, rec ? h("span", { class: "muted" }, ` · ${dateTime(rec.generated_at)}`) : null),
      rec ? h("button", { class: "btn small", onclick: () => openRecord(rec) }, "Run record") : null);
  }

  function progress(done, total, title) {
    const pct = total ? Math.round(done / total * 100) : 0;
    return h("div", { class: "progress-block" },
      h("div", { class: "small muted" }, title),
      h("div", { class: "progress-num" }, `${done} of ${total} decided`),
      h("div", { class: "progress" }, h("div", { style: `width:${Math.max(pct, 2)}%` })));
  }

  // Sidebar: progress, then each group as a dropdown, so every group heading sits at the top. One group is open:
  // the one the person opened last, else the one holding the selected item.
  // groups: [{title, tone, items: [{name, sub, right, active, done, onclick}]}]
  let openGroup = null;
  function worklist(title, groups) {
    groups = groups.filter((g) => g.items.length);
    const all = groups.flatMap((g) => g.items);
    const show = openGroup ?? groups.find((g) => g.items.some((i) => i.active))?.title;
    return [progress(all.filter((i) => i.done).length, all.length, title), ...groups.map((g) => {
      const d = h("details", { class: "group", name: "worklist", open: g.title === show },
        h("summary", { class: "group-head" }, h("span", { class: `gdot ${g.tone}`, "aria-hidden": "true" }),
          h("h3", {}, `${g.title} · ${g.items.length}`), h("span", { class: "count" }, `${g.items.filter((i) => i.done).length}/${g.items.length}`)),
        h("ul", { class: "items" }, g.items.map((it) => h("li", {}, h("button", { class: `item${it.active ? " active" : ""}`, onclick: it.onclick },
          h("div", { class: "top" }, h("span", { class: "name" }, it.name),
            it.done ? h("span", { class: "done" }, "✓") : it.right ? h("span", { class: "small muted" }, it.right) : null),
          h("div", { class: "sub" }, it.sub))))));
      d.addEventListener("toggle", () => { if (d.open) openGroup = g.title; else if (openGroup === g.title) openGroup = null; });
      return d;
    })];
  }

  // Plain-language panel at the top of a screen: what it is, how it works, what to do. Closed until the person
  // opens it; remembered per screen in this browser.
  function guide(id, { what, steps, you }) {
    const key = `sankalp.guide.${id}`;
    let open = false;
    try { open = localStorage.getItem(key) === "open"; } catch { /* storage blocked: stays closed */ }
    const d = h("details", { class: "guide", open },
      h("summary", {}, "What is this page and how do I use it?"),
      h("div", { class: "guide-body" },
        h("p", { class: "guide-what" }, what),
        h("div", { class: "guide-cols" },
          h("div", {}, h("h3", {}, "How it works"), h("ol", {}, steps.map((s) => h("li", {}, s)))),
          h("div", {}, h("h3", {}, "What you do here"), h("ol", {}, you.map((s) => h("li", {}, s)))))));
    d.addEventListener("toggle", () => { try { localStorage.setItem(key, d.open ? "open" : "closed"); } catch { /* ignore */ } });
    return d;
  }

  // A detail the person asks for: a button-like toggle that shows a chart or table.
  const more = (label, ...body) => h("details", { class: "more" }, h("summary", {}, label), h("div", { class: "more-body" }, body));

  // The reasons that matter (failed or in doubt) as tiles; passed checks collapse into one line.
  // keys: checks to show as tiles even when they pass (the facts behind a positive recommendation)
  function reasons(list, keys = []) {
    const shown = list.filter((c) => c.result === "FAIL" || c.result === "DOUBT" || keys.includes(c.check));
    const passed = list.filter((c) => c.result === "PASS" && !keys.includes(c.check));
    const info = list.filter((c) => c.result === "INFO");
    return [
      shown.length ? h("div", { class: "reason-tiles" }, shown.map((c) =>
        h("div", { class: `reason-tile ${{ FAIL: "bad", DOUBT: "warn" }[c.result] || "info"}` },
          h("div", { class: "reason-name" }, CHECK[c.check] || label(c.check)), h("div", { class: "reason-text" }, prose(c.reason, c.check))))) : null,
      passed.length ? h("p", { class: "passed-line" }, `${shown.length ? `${passed.length} other checks passed` : `All ${passed.length} checks passed`}: `,
        passed.map((c) => (CHECK[c.check] || label(c.check)).toLowerCase()).join(" · ")) : null,
      info.map((c) => h("p", { class: "passed-line" }, `${CHECK[c.check] || label(c.check)}: `, prose(c.reason, c.check))),
    ];
  }

  // focus({eyebrow, verdict, title, sub, source (original email text), explanation, checks, extra, actions, links})
  function focus(f) {
    const src = f.source != null ? h("pre", { class: "block", hidden: true }, f.source) : null;
    const srcBtn = src ? h("button", { class: "btn small", "aria-expanded": "false", onclick: (e) => {
      src.hidden = !src.hidden;
      e.currentTarget.textContent = src.hidden ? "Show original email" : "Hide original email";
      e.currentTarget.setAttribute("aria-expanded", String(!src.hidden));
    } }, "Show original email") : null;
    return h("article", { class: `verdict focus ${tone(f.verdict)}` },
      h("div", { class: "eyebrow-line" }, f.eyebrow),
      h("div", { class: "row" }, h("span", { class: `verdict-chip ${tone(f.verdict)}` }, f.verdict), f.clause ? h("span", { class: "small muted" }, cites(f.clause)) : null,
        srcBtn ? h("span", { class: "spacer" }) : null, srcBtn),
      h("h1", { class: "focus-title" }, prose(f.title)),
      f.sub ? h("p", { class: "focus-sub" }, prose(f.sub)) : null,
      src,
      f.explanation ? h("p", { class: "focus-expl" }, prose(f.explanation)) : null,
      reasons(f.checks || [], f.keyChecks),
      f.extra || null,
      f.actions || null,
      f.links?.length ? h("div", { class: "focus-links" }, f.links.map(([text, fn]) => h("button", { class: "btn small", onclick: fn }, text))) : null);
  }

  // steps: [{kind: "model"|"code", title, detail}]
  function timeline(steps, extra) {
    return h("aside", { class: "timeline card" },
      h("h2", { class: "timeline-title" }, "How we got here"),
      h("ol", { class: "tl" }, steps.map((s) => h("li", { class: `tl-step ${s.kind}` },
        h("span", { class: "tl-dot", "aria-hidden": "true" }),
        h("div", {}, h("div", { class: "tl-head" }, s.title), s.detail ? h("div", { class: "tl-detail" }, prose(s.detail)) : null)))),
      extra || null,
      h("div", { class: "tl-legend" }, h("span", { class: "lg model" }, "Model"), h("span", { class: "lg code" }, "Code"), h("span", { class: "lg person" }, "You")));
  }

  const checkCounts = (list) => {
    const n = (r) => list.filter((c) => c.result === r).length;
    return [n("FAIL") && `${n("FAIL")} failed`, n("DOUBT") && `${n("DOUBT")} in doubt`, n("PASS") && `${n("PASS")} passed`].filter(Boolean).join(" · ");
  };
  const explainStep = (by) => by === "model"
    ? { kind: "model", title: "Model wrote the summary", detail: "Every number in it was checked against the results" }
    : { kind: "code", title: "Summary from the template", detail: "The model was off, or used a number not in the results" };

  function youStep(key, who) {
    const d = decision(key);
    return { kind: "person", title: d ? d.label : `${who} decide${who === "You" ? "" : "s"}`,
      detail: d ? dateTime(d.at) + (d.reason ? ` · ${d.reason}` : "") : "Nothing is posted to SAP" };
  }

  return { youStep, $, h, api, num, inr, date, dateTime, label, tone, verdictPill, kindBadge, loading, errorBox, runFacts, fact,
    openRecord, table, trace, checks, evidence, decision, decisionBar, drawer, closeDrawer, why, guardRow, numberGuard, nav,
    runLine, progress, worklist, guide, more, focus, timeline, checkCounts, explainStep };
})();
