// ScamShield front-end (no build step).
const TACTICS = {
  AUTHORITY_IMPERSONATION: { color: "var(--t-auth)", en: "Authority impersonation", kn: "ಅಧಿಕಾರಿ ಸೋಗು" },
  URGENCY_THREAT: { color: "var(--t-urg)", en: "Urgency / deadline", kn: "ತುರ್ತು ಒತ್ತಡ" },
  ISOLATION_SECRECY: { color: "var(--t-iso)", en: "Isolation / secrecy", kn: "ಗುಟ್ಟು / ಏಕಾಂತ" },
  PAYMENT_DEMAND: { color: "var(--t-pay)", en: "Payment demand", kn: "ಹಣದ ಬೇಡಿಕೆ" },
  PERSONAL_INFO_REQUEST: { color: "var(--t-info)", en: "Asks personal info", kn: "ವೈಯಕ್ತಿಕ ಮಾಹಿತಿ" },
  SUSPICIOUS_LINK_OR_APP: { color: "var(--t-link)", en: "Suspicious link / app", kn: "ಅನುಮಾನಾಸ್ಪದ ಲಿಂಕ್" },
  TOO_GOOD_TO_BE_TRUE: { color: "var(--t-good)", en: "Too good to be true", kn: "ನಂಬಲಾಗದ ಆಮಿಷ" },
  FEAR_LEGAL_CONSEQUENCE: { color: "var(--t-fear)", en: "Fear / legal threat", kn: "ಕಾನೂನು ಬೆದರಿಕೆ" },
};
const SHORT = { AUTHORITY_IMPERSONATION: "AUTH", URGENCY_THREAT: "URG", ISOLATION_SECRECY: "ISO", PAYMENT_DEMAND: "PAY",
  PERSONAL_INFO_REQUEST: "INFO", SUSPICIOUS_LINK_OR_APP: "LINK", TOO_GOOD_TO_BE_TRUE: "LURE", FEAR_LEGAL_CONSEQUENCE: "FEAR" };
const $ = (id) => document.getElementById(id);
let last = null, lang = "en";

function esc(s) { return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function status(msg, err = false) { $("status").textContent = msg; $("status").className = "status" + (err ? " err" : ""); }

async function loadExamples() {
  try {
    const ex = await (await fetch("/examples")).json();
    ex.forEach((e, i) => { const o = document.createElement("option"); o.value = i; o.textContent = e.label; $("examples").appendChild(o); });
    $("examples").onchange = () => { const i = $("examples").value; if (i !== "") { $("msg").value = ex[i].text; analyzeText(); } };
  } catch (e) { /* examples are optional */ }
}

function highlight(text, spans) {
  // Offsets are Unicode code points (Python); index with Array.from so emojis do not shift spans.
  const cps = Array.from(text);
  let html = "", pos = 0;
  [...spans].sort((a, b) => a.start - b.start).forEach((s) => {
    if (s.start < pos) return;
    html += esc(cps.slice(pos, s.start).join(""));
    const t = TACTICS[s.label] || { color: "#888", en: s.label };
    html += `<mark style="border-color:${t.color};background:color-mix(in srgb, ${t.color} 16%, transparent)" title="${esc(t.en)}">` +
      `${esc(cps.slice(s.start, s.end).join(""))}<span class="chip" style="color:${t.color}">${SHORT[s.label] || ""}</span></mark>`;
    pos = s.end;
  });
  return html + esc(cps.slice(pos).join(""));
}

function legend(found) {
  return Object.entries(TACTICS).map(([k, t]) =>
    `<li class="${found.includes(k) ? "" : "off"}"><span class="sw" style="background:${t.color}"></span>${t.en} · ${t.kn}</li>`).join("");
}

function renderExplanation() {
  if (!last) return;
  $("explanation").textContent = lang === "en" ? last.explanation_en : last.explanation_kn;
  $("explanation").lang = lang === "en" ? "en" : "kn";
  $("lang-en").classList.toggle("on", lang === "en"); $("lang-kn").classList.toggle("on", lang === "kn");
  $("lang-en").setAttribute("aria-selected", lang === "en"); $("lang-kn").setAttribute("aria-selected", lang === "kn");
}

function render(r) {
  last = r;
  $("result").hidden = false;
  $("badge").textContent = r.verdict; $("badge").className = "badge " + r.verdict;
  const pct = Math.round(r.probability * 100);
  $("probtxt").textContent = `Scam probability: ${pct}%`;
  $("probbar").style.width = pct + "%";
  $("category").textContent = r.category.replace(/_/g, " ");
  $("highlighted").innerHTML = r.text ? highlight(r.text, r.spans) : "<em>(no text)</em>";
  $("legend").innerHTML = legend(r.tactics);
  const tb = $("transcriptbox");
  tb.hidden = !r.transcript && r.transcript !== "";
  $("audiolang").textContent = r.audio_language ? `(detected language: ${r.audio_language})` : "";
  $("notes").textContent = (r.notes || []).join(" ");
  $("foot").textContent = `Model: ${r.model_used} · ${r.latency_ms} ms`;
  renderExplanation();
  $("result").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function call(url, opts) {
  const res = await fetch(url, opts);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
  return body;
}

async function analyzeText() {
  const text = $("msg").value;
  $("go").disabled = true; status("Analysing…");
  try {
    render(await call("/analyze/text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) }));
    status("");
  } catch (e) { status("Error: " + e.message, true); }
  finally { $("go").disabled = false; }
}

async function analyzeAudio() {
  const f = $("audio").files[0];
  if (!f) { status("Choose an audio file first.", true); return; }
  const fd = new FormData(); fd.append("file", f);
  $("goaudio").disabled = true; status("Transcribing audio (first run downloads the Whisper model)…");
  try {
    const r = await call("/analyze/audio", { method: "POST", body: fd });
    $("msg").value = r.transcript || "";
    render(r); status("");
  } catch (e) { status("Audio error: " + e.message, true); }
  finally { $("goaudio").disabled = false; }
}

$("go").onclick = analyzeText;
$("goaudio").onclick = analyzeAudio;
$("clear").onclick = () => { $("msg").value = ""; $("result").hidden = true; $("examples").value = ""; status(""); };
$("msg").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) analyzeText(); });
$("lang-en").onclick = () => { lang = "en"; renderExplanation(); };
$("lang-kn").onclick = () => { lang = "kn"; renderExplanation(); };
fetch("/health").then((r) => r.json()).then((h) => { if (!h.audio_enabled) $("audiohint").textContent = "Audio input is disabled on this server."; }).catch(() => {});
loadExamples();
