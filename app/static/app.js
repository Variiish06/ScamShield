// ScamShield front-end: plain JavaScript, no build step, no CDN (works offline).
"use strict";

const TACTICS = {
  AUTHORITY_IMPERSONATION: { en: "Impersonating an authority", kn: "ಅಧಿಕಾರಿ ಸೋಗು", why: "Pretends to be police, CBI, a bank or a company so you obey without checking." },
  URGENCY_THREAT: { en: "Urgency or deadline", kn: "ತುರ್ತು ಒತ್ತಡ", why: "Creates a deadline so you act before you have time to think or ask someone." },
  ISOLATION_SECRECY: { en: "Isolation and secrecy", kn: "ಗುಟ್ಟು / ಏಕಾಂತ", why: "Keeps you on the call and away from family or friends who might stop you." },
  PAYMENT_DEMAND: { en: "Demand for money", kn: "ಹಣದ ಬೇಡಿಕೆ", why: "Asks you to pay, usually into a 'safe', 'verification' or 'RBI' account." },
  PERSONAL_INFO_REQUEST: { en: "Asks for personal details", kn: "ವೈಯಕ್ತಿಕ ಮಾಹಿತಿ", why: "Asks for an OTP, PIN, Aadhaar or card details that give access to your money." },
  SUSPICIOUS_LINK_OR_APP: { en: "Suspicious link or app", kn: "ಅನುಮಾನಾಸ್ಪದ ಲಿಂಕ್", why: "Sends a link or app that can steal your details or take control of your phone." },
  TOO_GOOD_TO_BE_TRUE: { en: "Too good to be true", kn: "ನಂಬಲಾಗದ ಆಮಿಷ", why: "Promises prizes, easy jobs or high returns to get you to pay first." },
  FEAR_LEGAL_CONSEQUENCE: { en: "Legal threat or fear", kn: "ಕಾನೂನು ಬೆದರಿಕೆ", why: "Threatens arrest, a legal case or exposure to frighten you into obeying." },
};
const CATEGORY = {
  digital_arrest: "Digital arrest scam", kyc_bank_fraud: "KYC / bank account fraud", utility_disconnection: "Utility disconnection scam",
  job_task_scam: "Job or task scam", investment_trading: "Investment / trading scam", lottery_prize: "Lottery or prize scam",
  sextortion_blackmail: "Sextortion / blackmail", courier_customs: "Courier or customs scam", other_scam: "Other scam",
  legitimate: "Genuine message",
};
const VERDICT = {
  SCAM: { word: "Scam", action: "Do not reply, pay or share any code. Hang up, and report it at 1930 or cybercrime.gov.in." },
  SUSPICIOUS: { word: "Suspicious", action: "Be careful. Check it by calling the organisation's official number yourself, not the one in the message." },
  SAFE: { word: "Looks safe", action: "No strong scam signs. Still, never share an OTP, PIN or password with anyone." },
};
const RISK = { high: ["High risk", "danger"], medium: ["Caution", "warning"], low: ["Unverified", "neutral"], official: ["Official", "success"] };
const ENTITY = { url: "Link", phone: "Phone number", upi: "UPI ID", email: "E-mail", amount: "Amount" };
const HIGH_RISK_TACTICS = new Set(Object.keys(TACTICS).filter((k) => k !== "AUTHORITY_IMPERSONATION"));
const MAX = 2000;
const $ = (id) => document.getElementById(id);

function esc(s) { return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function pct(p) { return Math.round(p * 100) + "%"; }
async function api(url, opts) {
  const res = await fetch(url, opts);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
  return body;
}

// ---------------------------------------------------------------------------- shell: theme, router, menu
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem("ss-theme", t); } catch (e) { /* storage may be blocked */ }
  document.querySelectorAll("[data-theme-set]").forEach((b) => {
    const on = b.dataset.themeSet === t; b.classList.toggle("is-on", on); b.setAttribute("aria-checked", on);
  });
}
document.querySelectorAll("[data-theme-set]").forEach((b) => b.addEventListener("click", () => setTheme(b.dataset.themeSet)));
setTheme(document.documentElement.dataset.theme || "light");

const onEnter = {};
function route() {
  const name = (location.hash.replace(/^#\//, "") || "check").split("?")[0];
  const view = document.querySelector(`[data-view="${name}"]`) ? name : "check";
  document.querySelectorAll("[data-view]").forEach((s) => { s.hidden = s.dataset.view !== view; });
  document.querySelectorAll("[data-route]").forEach((a) => {
    const on = a.dataset.route === view; a.classList.toggle("is-active", on);
    if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  closeMenu();
  if (onEnter[view]) onEnter[view]();
  window.scrollTo(0, 0);
}
function closeMenu() { $("app-sidebar").classList.remove("is-open"); $("scrim").classList.remove("is-open"); $("menu-btn").setAttribute("aria-expanded", "false"); }
$("menu-btn").addEventListener("click", () => {
  const open = !$("app-sidebar").classList.contains("is-open");
  $("app-sidebar").classList.toggle("is-open", open); $("scrim").classList.toggle("is-open", open); $("menu-btn").setAttribute("aria-expanded", open);
});
$("scrim").addEventListener("click", closeMenu);
window.addEventListener("hashchange", route);

// ---------------------------------------------------------------------------- shared result rendering
function tacticOrder(spans) {
  const order = [];
  [...spans].sort((a, b) => a.start - b.start).forEach((s) => { if (!order.includes(s.label)) order.push(s.label); });
  return order;
}

// Highlighter on tactic words (numbered like margin notes); risky links/numbers underlined in their risk colour.
// Offsets are Unicode code points from Python, so index with Array.from to keep emojis from shifting them.
function markup(text, spans, entities) {
  const cps = Array.from(text || "");
  const order = tacticOrder(spans || []);
  const marks = [];
  (spans || []).forEach((s) => marks.push({ ...s, kind: "tactic" }));
  (entities || []).forEach((e) => { if (e.type !== "amount" && e.risk !== "low") marks.push({ ...e, kind: "ent" }); });
  marks.sort((a, b) => a.start - b.start || (a.kind === "tactic" ? -1 : 1));
  let html = "", pos = 0;
  for (const m of marks) {
    if (m.start < pos) continue;
    html += esc(cps.slice(pos, m.start).join(""));
    const inner = esc(cps.slice(m.start, m.end).join(""));
    if (m.kind === "tactic") {
      const t = TACTICS[m.label] || { en: m.label };
      html += `<mark title="${esc(t.en)}">${inner}</mark><sup>${order.indexOf(m.label) + 1}</sup>`;
    } else {
      html += `<span class="ent ${m.risk}" title="${esc(RISK[m.risk][0] + ": " + m.reasons[0])}">${inner}</span>`;
    }
    pos = m.end;
  }
  return html + esc(cps.slice(pos).join(""));
}

function marginNotes(spans) {
  const order = tacticOrder(spans);
  if (!order.length) return "";
  return `<ul class="margin-notes">${order.map((k, i) => {
    const t = TACTICS[k] || { en: k, kn: "", why: "" };
    const quotes = [...new Set(spans.filter((s) => s.label === k).map((s) => s.text.trim()))];
    return `<li class="${HIGH_RISK_TACTICS.has(k) ? "is-urgent" : ""}"><div class="head"><span class="n">${i + 1}</span><strong>${esc(t.en)}</strong><span class="kn" lang="kn">${esc(t.kn)}</span></div>
      <p>${quotes.map((q) => `<q>${esc(q)}</q>`).join(", ")}. ${esc(t.why)}</p></li>`;
  }).join("")}</ul>`;
}

function meter(p) {
  return `<div class="meter" role="meter" aria-valuenow="${Math.round(p * 100)}" aria-valuemin="0" aria-valuemax="100" aria-label="Scam probability">
    <div class="meter__fill" style="width:${Math.max(1, p * 100)}%"></div></div>
    <div class="meter__ticks"><span style="left:30%">30</span><span style="left:50%">50</span><span style="left:80%">80</span></div>`;
}

function verdictCard(r) {
  const v = VERDICT[r.verdict] || VERDICT.SAFE;
  const flagged = r.risk ? r.risk.summary.high + r.risk.summary.medium : 0;
  const cat = r.verdict === "SAFE" ? CATEGORY.legitimate : (CATEGORY[r.category] || r.category);
  return `<div class="card verdict ${r.verdict}">
    <div>
      <div class="verdict__word">${v.word}</div>
      <p class="verdict__action">${esc(v.action)}</p>
      <div class="verdict__cat"><span class="badge badge-neutral">${esc(cat)}</span></div>
    </div>
    <dl class="facts">
      <dt>Scam probability</dt><dd>${pct(r.probability)}<div style="margin-top:6px;font-weight:400">${meter(r.probability)}</div></dd>
      <dt>Pressure tactics</dt><dd>${r.tactics.length ? r.tactics.length + " found" : "None found"}</dd>
      <dt>Links and numbers</dt><dd>${r.risk && r.risk.entities.length ? `${r.risk.entities.length} found${flagged ? `, <span style="color:var(--redpen)">${flagged} risky</span>` : ""}` : "None"}</dd>
    </dl>
  </div>`;
}

function riskTable(risk) {
  const ents = (risk && risk.entities) || [];
  if (!ents.length) return `<p class="muted">No links, phone numbers, UPI IDs or amounts in this message.</p>`;
  const order = { high: 0, medium: 1, official: 2, low: 3 };
  const rows = [...ents].sort((a, b) => order[a.risk] - order[b.risk]).map((e) => `<tr>
      <td>${ENTITY[e.type] || e.type}</td><td class="mono" style="overflow-wrap:anywhere;min-width:180px">${esc(e.text)}</td>
      <td><span class="badge badge-${RISK[e.risk][1]}">${RISK[e.risk][0]}</span></td>
      <td><ul class="reasons">${e.reasons.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></td></tr>`).join("");
  return `<div class="card table-wrap"><table class="data-table"><thead><tr><th>What</th><th>Found</th><th>Risk</th><th>Why</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

// One result view, used by Check and Recording. `key` keeps element ids unique per page.
function renderResult(r, root, key) {
  const lang = { v: "en" };
  root.innerHTML = `
    ${verdictCard(r)}
    ${(r.notes || []).map((n) => `<div class="note-item warning">${esc(n)}</div>`).join("")}
    <div class="two-col">
      <section>
        <h2 class="section-title">${r.transcript != null ? "The transcript, marked up" : "The message, marked up"}
          ${r.audio_language ? `<span class="muted">detected language: ${esc(r.audio_language)}</span>` : ""}</h2>
        <div class="card pad"><div class="marked">${r.text ? markup(r.text, r.spans, r.risk && r.risk.entities) : '<span class="muted">No text.</span>'}</div></div>
        ${r.spans.length ? `<h2 class="section-title" style="margin-top:24px">Pressure tactics <span class="muted">numbered as in the message</span></h2>${marginNotes(r.spans)}` : ""}
      </section>
      <section>
        <h2 class="section-title">Explanation</h2>
        <div class="card pad">
          <div class="tab-list" role="tablist"><button class="tab active" role="tab" data-l="en">English</button><button class="tab" role="tab" data-l="kn" lang="kn">ಕನ್ನಡ</button></div>
          <p class="expl" style="margin-top:12px"></p>
        </div>
      </section>
    </div>
    <section>
      <h2 class="section-title">Links, numbers and payments <span class="muted">checked offline</span></h2>
      ${riskTable(r.risk)}
    </section>
    <section>
      <h2 class="section-title">Why the model thinks so <span class="muted">word importance</span></h2>
      <div class="card pad">
        <p class="muted" style="max-width:75ch">Shows which words push the model's scam probability up (red) or down (green).
          Occlusion removes one word at a time; LIME tests many random combinations and is slower but more robust.</p>
        <div class="composer__foot"><button class="btn btn-secondary" data-x="occlusion">Explain with occlusion</button>
          <button class="btn btn-ghost" data-x="lime">Explain with LIME (about 15 s)</button><span class="muted small xstatus"></span></div>
        <div class="xout"></div>
      </div>
    </section>
    <p class="muted small">${esc(r.model_used)} · ${r.latency_ms} ms</p>`;
  const expl = root.querySelector(".expl");
  const showLang = () => {
    expl.textContent = lang.v === "en" ? r.explanation_en : r.explanation_kn; expl.lang = lang.v;
    root.querySelectorAll(".tab[data-l]").forEach((t) => { const on = t.dataset.l === lang.v; t.classList.toggle("active", on); t.setAttribute("aria-selected", on); });
  };
  root.querySelectorAll(".tab[data-l]").forEach((t) => t.addEventListener("click", () => { lang.v = t.dataset.l; showLang(); }));
  showLang();
  root.querySelectorAll("[data-x]").forEach((b) => b.addEventListener("click", () => explainWords(r.text, b.dataset.x, root)));
}

async function explainWords(text, method, root) {
  const st = root.querySelector(".xstatus"), out = root.querySelector(".xout");
  root.querySelectorAll("[data-x]").forEach((b) => (b.disabled = true));
  st.innerHTML = `<span style="display:inline-flex;gap:8px;align-items:center"><span class="spinner"></span>Running the model on edited copies of the message…</span>`;
  try {
    const x = await api("/explain/words", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, method }) });
    const maxAbs = Math.max(1e-6, ...x.units.map((u) => Math.abs(u.weight)));
    const cps = Array.from(text.trim());
    let html = "", pos = 0;
    for (const u of x.units) {
      html += esc(cps.slice(pos, u.start).join(""));
      const a = Math.round((Math.abs(u.weight) / maxAbs) * 55);
      const c = u.weight >= 0 ? "var(--redpen)" : "var(--tick)";
      html += `<span style="background:color-mix(in srgb, ${c} ${a}%, transparent)" title="${u.weight >= 0 ? "+" : ""}${u.weight.toFixed(3)}">${esc(cps.slice(u.start, u.end).join(""))}</span>`;
      pos = u.end;
    }
    html += esc(cps.slice(pos).join(""));
    const top = [...x.top_scam, ...x.top_safe];
    const bars = top.map((u) => `<li><span class="w-word">${esc(u.text)}</span>
      <span><span class="w-bar ${u.weight < 0 ? "neg" : ""}" style="display:block;width:${Math.max(3, (Math.abs(u.weight) / maxAbs) * 100)}%"></span></span>
      <span class="w-val">${u.weight >= 0 ? "+" : ""}${u.weight.toFixed(3)}</span></li>`).join("");
    const how = x.method === "lime"
      ? `LIME: ${x.n_model_calls} model calls, linear fit R² = ${x.r2}. Weights are linear-model coefficients.`
      : `Occlusion: ${x.n_model_calls} model calls. A weight of +0.02 means the probability drops 2 points without that word.`;
    out.innerHTML = `<div class="legend-row" style="margin:14px 0 8px"><span style="--c:var(--redpen)">Pushes towards scam</span><span style="--c:var(--tick)">Pushes towards safe</span></div>
      <div class="weights">${html}</div>
      <h3 class="section-title" style="font-size:.95rem;margin:18px 0 8px">Strongest words</h3><ul class="weight-bars">${bars || '<li class="muted">No single word changes the result much.</li>'}</ul>
      <p class="muted small" style="margin-top:12px">${how} Model probability for the full message: ${pct(x.base_p)}. ${(x.ms / 1000).toFixed(1)} s.</p>`;
    st.textContent = "";
  } catch (e) { st.textContent = "Could not explain: " + e.message; }
  finally { root.querySelectorAll("[data-x]").forEach((b) => (b.disabled = false)); }
}

// ---------------------------------------------------------------------------- Check a message
let examples = [];
async function loadExamples() {
  try {
    examples = await api("/examples");
    examples.forEach((e, i) => { const o = document.createElement("option"); o.value = i; o.textContent = e.label; $("examples").appendChild(o); });
  } catch (e) { /* examples are optional */ }
}
$("examples").addEventListener("change", () => {
  const i = $("examples").value;
  if (i !== "") { $("msg").value = examples[i].text; updateCount(); analyzeText(); }
});
function updateCount() {
  const n = Array.from($("msg").value).length;
  $("count").textContent = `${n} / ${MAX} characters`;
  $("count").style.color = n > MAX ? "var(--redpen)" : "";
}
async function analyzeText() {
  const text = $("msg").value;
  if (!text.trim()) { $("status").textContent = "Paste a message first."; $("msg").focus(); return; }
  $("go").disabled = true; $("status").innerHTML = '<span style="display:inline-flex;gap:8px;align-items:center"><span class="spinner"></span>Checking…</span>';
  try {
    const r = await api("/analyze/text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
    renderResult(r, $("check-result"), "check");
    $("status").textContent = "";
    $("check-result").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) { $("status").textContent = "Something went wrong: " + e.message; }
  finally { $("go").disabled = false; }
}
$("go").addEventListener("click", analyzeText);
$("msg").addEventListener("input", updateCount);
$("msg").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) analyzeText(); });
$("clear").addEventListener("click", () => { $("msg").value = ""; $("examples").value = ""; $("check-result").innerHTML = ""; $("status").textContent = ""; updateCount(); $("msg").focus(); });

// ---------------------------------------------------------------------------- Recording upload
async function analyzeAudio(file) {
  if (!file) return;
  $("drop-label").textContent = file.name;
  $("upload-status").innerHTML = '<span style="display:inline-flex;gap:8px;align-items:center"><span class="spinner"></span>Transcribing and checking…</span>';
  $("upload-result").innerHTML = "";
  const fd = new FormData(); fd.append("file", file);
  try {
    const r = await api("/analyze/audio", { method: "POST", body: fd });
    $("upload-status").textContent = "";
    renderResult(r, $("upload-result"), "upload");
  } catch (e) { $("upload-status").textContent = "Audio error: " + e.message; }
}
$("audio").addEventListener("change", () => analyzeAudio($("audio").files[0]));
["dragenter", "dragover"].forEach((ev) => $("drop").addEventListener(ev, (e) => { e.preventDefault(); $("drop").classList.add("drag-over"); }));
["dragleave", "drop"].forEach((ev) => $("drop").addEventListener(ev, (e) => { e.preventDefault(); $("drop").classList.remove("drag-over"); }));
$("drop").addEventListener("drop", (e) => analyzeAudio(e.dataTransfer.files[0]));

// ---------------------------------------------------------------------------- Results
let resultsLoaded = false;
onEnter.results = async () => {
  if (resultsLoaded) return;
  const body = $("results-body");
  try {
    const m = await api("/metrics");
    resultsLoaded = true;
    const sys = m.systems, prim = m.primary;
    const hand = m.sets.hand_test, tmpl = m.sets.test;
    const pf = hand.cls[prim].pipeline_flagged;
    const cm = pf.confusion; // rows = true [SAFE, SCAM], cols = predicted
    const lat = Object.entries(m.latency).find(([k]) => k.startsWith("Full pipeline"));
    const f = (x) => (x * 100).toFixed(1) + "%";
    const best = (vals) => Math.max(...vals);
    const rowsFor = (getter) => sys.map((s) => [s, getter(tmpl.cls[s]), getter(hand.cls[s])]);
    const table = (title, rows, unit) => {
      const bT = best(rows.map((r) => r[1])), bH = best(rows.map((r) => r[2]));
      return `<h2 class="section-title">${title}</h2><div class="card table-wrap"><table class="data-table"><thead><tr><th>System</th>
        <th class="num">Unseen scenarios (n=${tmpl.n})</th><th class="num">Hand-written (n=${hand.n})</th></tr></thead><tbody>
        ${rows.map((r) => `<tr><td>${esc(r[0])}${r[0] === prim ? ' <span class="badge badge-info">used by the app</span>' : ""}</td>
          <td class="num ${r[1] === bT ? "best" : ""}">${unit(r[1])}</td><td class="num ${r[2] === bH ? "best" : ""}">${unit(r[2])}</td></tr>`).join("")}</tbody></table></div>`;
    };
    const spanRows = Object.keys(hand.spans).map((k) => [k, tmpl.spans[k].partial.f1, hand.spans[k].partial.f1]);
    const langs = Object.entries(hand.by_lang[prim]);
    body.innerHTML = `<div class="stack">
      <div class="card pad"><dl class="health-row">
        <div><dt>Hand-written messages judged correctly</dt><dd>${f(pf.accuracy)}</dd></div>
        <div><dt>Scams missed</dt><dd style="color:var(--redpen)">${cm[1][0]} <span class="muted small">of ${cm[1][0] + cm[1][1]}</span></dd></div>
        <div><dt>Genuine messages wrongly flagged</dt><dd style="color:var(--caution)">${cm[0][1]} <span class="muted small">of ${cm[0][0] + cm[0][1]}</span></dd></div>
        <div><dt>Time per message (CPU)</dt><dd>${lat ? Math.round(lat[1].mean_ms) + " ms" : "–"}</dd></div>
      </dl><p class="muted small" style="margin-top:12px">"Judged correctly" counts Scam or Suspicious as correct for scams and Safe as correct for genuine messages, after the fusion rule.</p></div>
      ${table("Detecting scams <span class='muted'>flagged accuracy after the fusion rule</span>", rowsFor((c) => c.pipeline_flagged.accuracy), f)}
      ${table("Choosing the category <span class='muted'>macro-F1 over 10 classes</span>", rowsFor((c) => c.category.macro_f1), (x) => x.toFixed(3))}
      ${table("Finding pressure-tactic words <span class='muted'>partial-overlap F1</span>", spanRows, (x) => x.toFixed(3))}
      <h2 class="section-title">By language <span class="muted">hand-written test, app's ensemble</span></h2>
      <div class="card table-wrap"><table class="data-table"><thead><tr><th>Language</th><th class="num">Messages</th><th class="num">Judged correctly</th><th class="num">Category macro-F1</th></tr></thead><tbody>
        ${langs.map(([l, v]) => `<tr><td>${esc(l.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase()))}</td><td class="num">${v.n}</td><td class="num">${f(v.pipeline_flagged_acc)}</td><td class="num">${v.category_macro_f1.toFixed(3)}</td></tr>`).join("")}</tbody></table></div>
      <h2 class="section-title">Confusion matrices</h2>
      <div class="figures">
        <figure><img src="/figures/cm_verdict_ensemble_hand_test.png" alt="Verdict confusion matrix, ensemble, hand-written test" loading="lazy"><figcaption>Model probability alone (cut at 50%), before the rules and fusion rule. Compare its missed scams with the ${cm[1][0]} above: the fusion rule recovers the rest.</figcaption></figure>
        <figure><img src="/figures/cm_category_ensemble_hand_test.png" alt="Category confusion matrix, ensemble, hand-written test" loading="lazy"><figcaption>Category, ensemble, hand-written test</figcaption></figure>
        <figure><img src="/figures/lang_breakdown_hand_test.png" alt="Accuracy by language, hand-written test" loading="lazy"><figcaption>By language, hand-written test</figcaption></figure>
      </div>
      <div class="note-item warning"><strong>Read these honestly.</strong> MuRIL alone over-fits our template style (weaker on hand-written text), the ensemble was chosen after seeing the hand-written results, and category is the weakest output. Full details: reports/RESULTS.md.</div>
    </div>`;
  } catch (e) { body.innerHTML = `<p class="muted">Could not load results: ${esc(e.message)}</p>`; }
};

// Expose shared pieces to live.js
window.SS = { api, esc, pct, markup, marginNotes, verdictCard, VERDICT, onEnter };
loadExamples();
updateCount();
route();
