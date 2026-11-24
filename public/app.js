// Calls the FastAPI backend. Same origin, so no CORS setup is needed.
const form = document.getElementById("claim");
const status = document.getElementById("status");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const claim = Object.fromEntries(new FormData(form));
  claim.qty = Number(claim.qty);
  if (!claim.expiry_claimed) claim.expiry_claimed = null;
  status.textContent = "Checking...";
  try {
    const res = await fetch("/api/claim", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(claim),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(JSON.stringify(data.detail || data.error) || `Server returned ${res.status}`);
    document.getElementById("verdict").textContent = data.verdict;
    document.getElementById("explanation").textContent = data.explanation;
    const rows = document.getElementById("checks");
    rows.replaceChildren(...data.checks.map((c) => {
      const tr = document.createElement("tr");
      for (const v of [c.check, c.result, c.reason]) tr.insertCell().textContent = v;
      tr.className = c.result.toLowerCase();
      return tr;
    }));
    document.getElementById("out").hidden = false;
    status.textContent = `Explained by ${data.explained_by} · ${data.model_calls} model call(s)`;
  } catch (err) {
    status.textContent = `Something went wrong: ${err.message}. Check /api/health and the logs.`;
  }
});
