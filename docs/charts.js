// Tiny SVG chart helpers for the written deliverables. No library, so the page works offline and prints crisply.
// Every chart gets a hover tooltip; values come from the page (each figure cites its notebook cell).
(() => {
  const NS = "http://www.w3.org/2000/svg";
  // Draw at the host's real width so 11px text stays 11px (half-width figures would otherwise shrink it).
  let W = 640;
  // data-w on the host fixes the drawing width instead; the SVG then scales with its box (slides use this).
  const width = (id) => {
    const host = document.getElementById(id);
    W = +host.dataset.w || Math.max(280, Math.round(host.clientWidth || 640));
  };
  const M = { t: 18, r: 64, b: 26, l: 40 };
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();

  function node(tag, attrs, parent) {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  }

  // one shared tooltip
  const tip = document.createElement("div");
  tip.className = "tip";
  document.addEventListener("DOMContentLoaded", () => document.body.appendChild(tip));
  function hover(target, html) {
    target.addEventListener("mousemove", (e) => {
      tip.innerHTML = html;
      tip.style.left = Math.min(e.clientX + 14, innerWidth - 270) + "px";
      tip.style.top = e.clientY + 14 + "px";
      tip.style.opacity = 1;
    });
    target.addEventListener("mouseleave", () => (tip.style.opacity = 0));
  }

  function niceMax(v) {
    const step = Math.pow(10, Math.floor(Math.log10(v)));
    for (const m of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * step >= v) return m * step;
    return 10 * step;
  }

  function frame(id, h, max, fmt, ticks = 4, min = 0) {
    width(id);
    const host = document.getElementById(id);
    const svg = node("svg", { viewBox: `0 0 ${W} ${h}`, role: "img" }, host);
    const y = (v) => M.t + (h - M.t - M.b) * (1 - (v - min) / (max - min));
    for (let i = 0; i <= ticks; i++) {
      const v = min + ((max - min) / ticks) * i;
      node("line", { x1: M.l, x2: W - M.r, y1: y(v), y2: y(v), stroke: css("--rule"), "stroke-width": i ? 1 : 1.5 }, svg);
      node("text", { x: M.l - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 11 }, svg).textContent = fmt(v);
    }
    return { svg, y, h };
  }

  function xLabels(svg, labels, x, h, every = 1) {
    labels.forEach((l, i) => {
      if (i % every && i !== labels.length - 1) return;
      node("text", { x: x(i), y: h - 6, "text-anchor": "middle", "font-size": 11 }, svg).textContent = l;
    });
  }

  function ref(svg, y, value, label) {
    node("line", { x1: M.l, x2: W - M.r, y1: y(value), y2: y(value), stroke: css("--ink"), "stroke-width": 1, "stroke-dasharray": "4 3" }, svg);
    node("text", { x: W - M.r + 6, y: y(value) + 4, "font-size": 11, "font-weight": 600 }, svg).textContent = label;
  }

  // Line chart. series: [{name, values, color}], one shared y axis. min > 0 is allowed for lines (never for bars).
  window.lineChart = (id, { labels, series, max, min = 0, ticks = 4, fmt = (v) => v, ref: r, h = 210, every = 1, tipFmt }) => {
    max = max || niceMax(Math.max(...series.flatMap((s) => s.values.filter((v) => v != null))));
    const { svg, y } = frame(id, h, max, fmt, ticks, min);
    const x = (i) => M.l + 12 + ((W - M.l - M.r - 24) * i) / Math.max(1, labels.length - 1);
    xLabels(svg, labels, x, h, every);
    if (r) ref(svg, y, r.value, r.label);
    const surface = css("--paper");
    for (const s of series) {
      const pts = s.values.map((v, i) => (v == null ? null : [x(i), y(v)])).filter(Boolean);
      node("path", { d: "M" + pts.map((p) => p.join(",")).join("L"), fill: "none", stroke: s.color, "stroke-width": 2, "stroke-linejoin": "round" }, svg);
      pts.forEach(([px, py]) => node("circle", { cx: px, cy: py, r: 4, fill: s.color, stroke: surface, "stroke-width": 2 }, svg));
      const last = pts[pts.length - 1];
      node("text", { x: last[0] + 9, y: last[1] + 4, "font-size": 11, "font-weight": 600, fill: css("--ink") }, svg).textContent = s.label ?? s.name;
    }
    // crosshair hover: one hit column per x
    const cross = node("line", { y1: M.t, y2: h - M.b, stroke: css("--ink-3"), "stroke-width": 1, opacity: 0 }, svg);
    const step = (W - M.l - M.r - 24) / Math.max(1, labels.length - 1);
    labels.forEach((l, i) => {
      const hit = node("rect", { x: x(i) - step / 2, y: M.t, width: step, height: h - M.t - M.b, fill: "transparent" }, svg);
      const rows = series.filter((s) => s.values[i] != null).map((s) => `<br>${s.name}: <b>${(tipFmt || fmt)(s.values[i])}</b>`);
      hover(hit, `<b>${l}</b>${rows.join("")}`);
      hit.addEventListener("mouseenter", () => { cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("opacity", 1); });
      hit.addEventListener("mouseleave", () => cross.setAttribute("opacity", 0));
    });
  };

  // rounded-top bar anchored to the baseline
  function barPath(x, yTop, w, yBase) {
    const r = Math.min(4, w / 2, (yBase - yTop) / 2);
    return `M${x},${yBase}V${yTop + r}Q${x},${yTop} ${x + r},${yTop}H${x + w - r}Q${x + w},${yTop} ${x + w},${yTop + r}V${yBase}Z`;
  }

  // Vertical bars. colors: one color or a function (i) => color. label: indices that get a value label.
  window.barChart = (id, { labels, values, color, max, ticks = 4, fmt = (v) => v, labelFmt, label = [], ref: r, h = 200, every = 1, tip: tipText }) => {
    labelFmt = labelFmt || fmt;
    max = max || niceMax(Math.max(...values));
    const { svg, y } = frame(id, h, max, fmt, ticks);
    const band = (W - M.l - M.r) / labels.length;
    const w = Math.min(36, band - 2);
    const x = (i) => M.l + band * i + band / 2;
    xLabels(svg, labels, x, h, every);
    values.forEach((v, i) => {
      const c = typeof color === "function" ? color(i) : color;
      if (v > 0) node("path", { d: barPath(x(i) - w / 2, y(v), w, y(0)), fill: c }, svg);
      else node("line", { x1: x(i) - w / 2, x2: x(i) + w / 2, y1: y(0) - 1, y2: y(0) - 1, stroke: c, "stroke-width": 2 }, svg);
      if (label.includes(i)) node("text", { x: x(i), y: y(v) - 6, "text-anchor": "middle", "font-size": 11, "font-weight": 600, fill: css("--ink") }, svg).textContent = labelFmt(v);
      const hit = node("rect", { x: x(i) - band / 2, y: M.t, width: band, height: h - M.t - M.b, fill: "transparent" }, svg);
      hover(hit, tipText ? tipText(i) : `<b>${labels[i]}</b><br>${fmt(v)}`);
    });
    if (r) ref(svg, y, r.value, r.label);
  };

  // Horizontal bars: rows [{label, value, color, note}], refs [{value, label}]
  window.hbarChart = (id, { rows, max, fmt = (v) => v, refs = [], rowH = 30 }) => {
    width(id);
    // label column fits the longest label (~6.8px per 12px character), capped at 45% of the width
    const L = Math.min(W * 0.45, 16 + 6.8 * Math.max(...rows.map((r) => r.label.length))), R = 64;
    const h = rows.length * rowH + 26;
    const host = document.getElementById(id);
    const svg = node("svg", { viewBox: `0 0 ${W} ${h}`, role: "img" }, host);
    max = max || niceMax(Math.max(...rows.map((r) => r.value)));
    const x = (v) => L + ((W - L - R) * v) / max;
    rows.forEach((r, i) => {
      const yy = 6 + i * rowH;
      node("text", { x: L - 10, y: yy + rowH / 2 + 1, "text-anchor": "end", "font-size": 12, fill: css("--ink") }, svg).textContent = r.label;
      const bw = Math.max(3, x(r.value) - L);
      const bh = rowH - 12;
      const top = yy + 6;
      const rr = Math.min(4, bh / 2, bw / 2);
      node("path", { d: `M${L},${top}H${L + bw - rr}Q${L + bw},${top} ${L + bw},${top + rr}V${top + bh - rr}Q${L + bw},${top + bh} ${L + bw - rr},${top + bh}H${L}Z`, fill: r.color }, svg);
      node("text", { x: L + bw + 8, y: yy + rowH / 2 + 1, "font-size": 12, "font-weight": 600, fill: css("--ink") }, svg).textContent = fmt(r.value);
      const hit = node("rect", { x: 0, y: yy, width: W, height: rowH, fill: "transparent" }, svg);
      hover(hit, `<b>${r.label}</b><br>${fmt(r.value)}${r.note ? "<br>" + r.note : ""}`);
    });
    for (const f of refs) {
      node("line", { x1: x(f.value), x2: x(f.value), y1: 2, y2: h - 20, stroke: css("--ink"), "stroke-dasharray": "4 3" }, svg);
      node("text", { x: x(f.value), y: h - 6, "text-anchor": "middle", "font-size": 11, "font-weight": 600 }, svg).textContent = f.label;
    }
  };
})();
