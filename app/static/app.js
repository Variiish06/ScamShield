// ScamShield front-end (no build step).
const TACTICS = {
  AUTHORITY_IMPERSONATION: { color: "var(--t-auth)", en: "Impersonating an authority", kn: "ಅಧಿಕಾರಿ ಸೋಗು" },
  URGENCY_THREAT: { color: "var(--t-urg)", en: "Urgency or deadline", kn: "ತುರ್ತು ಒತ್ತಡ" },
  ISOLATION_SECRECY: { color: "var(--t-iso)", en: "Isolation or secrecy", kn: "ಗುಟ್ಟು / ಏಕಾಂತ" },
  PAYMENT_DEMAND: { color: "var(--t-pay)", en: "Demand for money", kn: "ಹಣದ ಬೇಡಿಕೆ" },
  PERSONAL_INFO_REQUEST: { color: "var(--t-info)", en: "Asks for personal details", kn: "ವೈಯಕ್ತಿಕ ಮಾಹಿತಿ" },
  SUSPICIOUS_LINK_OR_APP: { color: "var(--t-link)", en: "Suspicious link or app", kn: "ಅನುಮಾನಾಸ್ಪದ ಲಿಂಕ್" },
  TOO_GOOD_TO_BE_TRUE: { color: "var(--t-good)", en: "Too good to be true", kn: "ನಂಬಲಾಗದ ಆಮಿಷ" },
  FEAR_LEGAL_CONSEQUENCE: { color: "var(--t-fear)", en: "Legal threat or fear", kn: "ಕಾನೂನು ಬೆದರಿಕೆ" },
};
const CATEGORY = {
  digital_arrest: "Digital arrest scam", kyc_bank_fraud: "KYC / bank account fraud", utility_disconnection: "Utility disconnection scam",
  job_task_scam: "Job or task scam", investment_trading: "Investment / trading scam", lottery_prize: "Lottery or prize scam",
  sextortion_blackmail: "Sextortion / blackmail", courier_customs: "Courier or customs scam", other_scam: "Other scam",
  legitimate: "Looks like a genuine message",
};
const VERDICT = { SCAM: "Scam", SUSPICIOUS: "Suspicious", SAFE: "Looks safe" };
const MAX = 2000;
const $ = (id) => document.getElementById(id);
let last = null, lang = "en";

function esc(s) { return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function status(msg, err = false) { $("status").textContent = msg; $("status").className = "status" + (err ? " err" : ""); }
function busy(on) { document.querySelector(".col-out").classList.toggle("busy", on); }

async function loadExamples() {
  try {
    const ex = await (await fetch("/examples")).json();
    ex.forEach((e, i) => {
      // labels look like "Digital arrest (Hinglish)" or "Legit: bank OTP (tricky)"
      const m = e.label.match(/^(Legit:\s*)?(.*?)\s*\(([^)]*)\)$/) || [null, null, e.label, ""];
      const genuine = !!m[1];
      const title = m[2].charAt(0).toUpperCase() + m[2].slice(1);
      const li = document.createElement("li");
      li.innerHTML = `<button type="button"><span class="n">${String(i + 1).padStart(2, "0")}</span>` +
        `<span class="t">${esc(title)}</span><span class="lang${genuine ? " genuine" : ""}">${esc(genuine ? "genuine" : m[3])}</span></button>`;
      li.firstChild.onclick = () => {
        document.querySelectorAll(".ex-list button").forEach((b) => b.classList.remove("active"));
        li.firstChild.classList.add("active");
        $("msg").value = e.text; updateCount(); analyzeText();
      };
      $("examples").appendChild(li);
    });
  } catch (e) { /* examples are optional */ }
}

function highlight(text, spans, order) {
  // Offsets are Unicode code points (Python); index with Array.from so emojis do not shift spans.
  const cps = Array.from(text);
  let html = "", pos = 0;
  [...spans].sort((a, b) => a.start - b.start).forEach((s) => {
    if (s.start < pos) return;
    html += esc(cps.slice(pos, s.start).join(""));
    const t = TACTICS[s.label] || { color: "var(--muted)", en: s.label };
    html += `<mark style="--c:${t.color}" title="${esc(t.en)}">${esc(cps.slice(s.start, s.end).join(""))}</mark>` +
      `<sup style="--c:${t.color}">${order.indexOf(s.label) + 1}</sup>`;
    pos = s.end;
  });
  return html + esc(cps.slice(pos).join(""));
}

function evidence(spans, order) {
  if (!order.length) return "";
  return order.map((k, i) => {
    const t = TACTICS[k] || { color: "var(--muted)", en: k, kn: "" };
    const quotes = [...new Set(spans.filter((s) => s.label === k).map((s) => s.text.trim()))];
    return `<li style="--c:${t.color}"><span class="num">${i + 1}</span><div><span class="name">${esc(t.en)}</span>` +
      `<span class="kn" lang="kn">${esc(t.kn)}</span></div>` +
      `<div class="quotes">${quotes.map((q) => `“${esc(q)}”`).join('<span class="dot">·</span>')}</div></li>`;
  }).join("");
}

function renderExplanation() {
  if (!last) return;
  $("explanation").textContent = lang === "en" ? last.explanation_en : last.explanation_kn;
  $("explanation").lang = lang;
  for (const l of ["en", "kn"]) { $("lang-" + l).classList.toggle("on", lang === l); $("lang-" + l).setAttribute("aria-selected", lang === l); }
}

function render(r) {
  last = r;
  $("empty").hidden = true;
  const res = $("result");
  res.hidden = false;
  res.className = "result " + r.verdict;
  $("badge").textContent = VERDICT[r.verdict] || r.verdict;
  const pct = Math.round(r.probability * 100);
  $("probtxt").textContent = pct + "%";
  $("probbar").style.left = Math.min(100, Math.max(0, r.probability * 100)) + "%";
  $("category").textContent = r.verdict === "SAFE" ? CATEGORY.legitimate : (CATEGORY[r.category] || r.category.replace(/_/g, " "));

  // tactic order = order of first appearance in the message
  const order = [];
  [...r.spans].sort((a, b) => a.start - b.start).forEach((s) => { if (!order.includes(s.label)) order.push(s.label); });
  $("highlighted").innerHTML = r.text ? highlight(r.text, r.spans, order) : "<em>No text</em>";
  $("legend").innerHTML = evidence(r.spans, order);
  $("tacticsblock").hidden = !order.length;

  const fromAudio = r.transcript !== undefined && r.transcript !== null;
  $("annohead").textContent = fromAudio
    ? `Annotated transcript${r.audio_language ? " · detected language: " + r.audio_language : ""}` : "Annotated message";
  $("notes").textContent = (r.notes || []).join(" ");
  $("foot").textContent = `${r.model_used} · ${r.latency_ms} ms`;
  renderExplanation();

  const top = res.getBoundingClientRect().top;
  if (top < 0 || top > window.innerHeight * 0.6) res.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function call(url, opts) {
  const res = await fetch(url, opts);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
  return body;
}

async function analyzeText() {
  const text = $("msg").value;
  if (!text.trim()) { status("Paste a message first.", true); $("msg").focus(); return; }
  $("go").disabled = true; $("go").textContent = "Checking…"; busy(true); status("");
  try {
    render(await call("/analyze/text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) }));
  } catch (e) { status("Something went wrong: " + e.message, true); }
  finally { $("go").disabled = false; $("go").textContent = "Check message"; busy(false); }
}

async function analyzeAudio() {
  const f = $("audio").files[0];
  if (!f) { status("Choose an audio file first.", true); return; }
  const fd = new FormData(); fd.append("file", f);
  $("goaudio").disabled = true; busy(true); status("Transcribing audio…");
  try {
    const r = await call("/analyze/audio", { method: "POST", body: fd });
    $("msg").value = r.transcript || ""; updateCount();
    render(r); status("");
  } catch (e) { status("Audio error: " + e.message, true); }
  finally { $("goaudio").disabled = false; busy(false); }
}

function updateCount() {
  const n = Array.from($("msg").value).length;
  $("count").textContent = `${n} / ${MAX}`;
  $("count").style.color = n > MAX ? "var(--scam)" : "";
}

$("go").onclick = analyzeText;
$("goaudio").onclick = analyzeAudio;
$("audio").onchange = () => { const f = $("audio").files[0]; $("filename").textContent = f ? f.name : "Choose audio file"; };
$("clear").onclick = () => {
  $("msg").value = ""; updateCount(); last = null;
  $("result").hidden = true; $("empty").hidden = false; status("");
  document.querySelectorAll(".ex-list button").forEach((b) => b.classList.remove("active"));
  $("msg").focus();
};
$("msg").addEventListener("input", updateCount);
$("msg").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) analyzeText(); });
$("lang-en").onclick = () => { lang = "en"; renderExplanation(); };
$("lang-kn").onclick = () => { lang = "kn"; renderExplanation(); };
fetch("/health").then((r) => r.json()).then((h) => {
  if (!h.audio_enabled) { $("audiohint").textContent = "Audio input is turned off on this server."; $("goaudio").disabled = true; }
}).catch(() => {});
loadExamples();
