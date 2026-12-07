// Live call: capture microphone (or a sample recording), cut it into utterances at pauses, stream each one
// to /ws/live, and show the transcript and the verdict as they update.
"use strict";
(() => {
  const { api, esc, markup, marginNotes, verdictCard } = window.SS;
  const $ = (id) => document.getElementById(id);
  const RATE = 16000;
  // Utterance cutting (a simple energy-based voice activity detector)
  const MIN_SPEECH_MS = 700, END_SILENCE_MS = 600, MAX_UTTER_MS = 7000, PRE_ROLL_MS = 300;

  let ws = null, ctx = null, stream = null, source = null, node = null, sink = null;
  let running = false, frames = [], speaking = false, silenceMs = 0, speechMs = 0, floor = 0.01;
  let pending = 0, startedAt = 0, segStart = 0, lastResult = null, ending = false;
  const segs = [];

  function status(html) { $("live-status").innerHTML = html; }
  function frameMs(f) { return (f.length / RATE) * 1000; }

  async function loadSamples() {
    try {
      const list = await api("/samples");
      $("live-sample").innerHTML = list.map((s) => `<option value="${esc(s.url)}">${esc(s.label)}</option>`).join("");
      if (!list.length) { $("live-sample").innerHTML = "<option value=''>No samples</option>"; $("live-play").disabled = true; }
    } catch (e) { $("live-play").disabled = true; }
  }

  function resetView() {
    segs.length = 0; lastResult = null; pending = 0; ending = false;
    $("live-lines").innerHTML = ""; $("live-marked").innerHTML = '<span class="muted">Listening…</span>';
    $("live-verdict").innerHTML = ""; $("live-strip").innerHTML = ""; $("live-alarm").hidden = true; $("live-lang-out").textContent = "";
  }

  function openSocket(language) {
    return new Promise((resolve, reject) => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${location.host}/ws/live`);
      ws.binaryType = "arraybuffer";
      ws.onopen = () => ws.send(JSON.stringify({ type: "start", language }));
      ws.onerror = () => reject(new Error("Could not connect to the server."));
      ws.onmessage = (ev) => {
        const m = JSON.parse(ev.data);
        if (m.type === "status") status(`<span class="spinner"></span>${esc(m.message)}`);
        else if (m.type === "ready") resolve();
        else if (m.type === "error") { status(esc(m.message)); reject(new Error(m.message)); }
        else if (m.type === "segment") onSegment(m);
        else if (m.type === "skip") onSkip();
        else if (m.type === "final") onFinal(m);
      };
      ws.onclose = () => {
        ws = null;
        if (running || ending) stop(true);
      };
    });
  }

  function clock(ms) { const s = Math.max(0, Math.round(ms / 1000)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; }

  // The server answers every utterance in order, so each reply belongs to the oldest one still waiting
  function onSkip() {
    pending = Math.max(0, pending - 1);
    const seg = segs.find((s) => !s.done);
    if (seg) { seg.done = true; seg.text = ""; }
    renderLines(); updatePending(); maybeFinish();
  }

  function onSegment(m) {
    pending = Math.max(0, pending - 1);
    const seg = segs.find((s) => !s.done);
    if (seg) { seg.done = true; seg.text = m.text; seg.verdict = m.result.verdict; }
    lastResult = m.result;
    renderLines(); renderStrip(); updatePending();
    $("live-lang-out").textContent = m.language ? `language: ${m.language}` : "";
    const r = m.result;
    $("live-marked").innerHTML = markup(r.text, r.spans, r.risk && r.risk.entities) +
      (r.spans.length ? `<div style="margin-top:16px">${marginNotes(r.spans)}</div>` : "");
    $("live-verdict").innerHTML = verdictCard(r);
    $("live-alarm").hidden = r.verdict !== "SCAM";
    maybeFinish();
  }

  function renderLines() {
    $("live-lines").innerHTML = segs.filter((s) => !s.done || s.text).map((s) => `<li><time>${clock(s.at)}</time>${s.done
      ? `<span>${esc(s.text || "")}</span>` : '<span class="pending">transcribing…</span>'}</li>`).join("");
    $("live-lines").scrollTop = $("live-lines").scrollHeight;
  }
  function renderStrip() {
    $("live-strip").innerHTML = segs.filter((s) => s.done && s.text).map((s, i) =>
      `<div class="${s.verdict}" style="flex:${Math.max(0.5, s.dur)}" title="Sentence ${i + 1}: ${esc(s.verdict)}">${i + 1}</div>`).join("");
  }
  function updatePending() {
    if (!running && !ending) return;
    const what = running ? '<span class="rec-dot"></span>Listening' : "Finishing";
    status(`${what}${pending ? ` · transcribing ${pending} sentence${pending > 1 ? "s" : ""} <span class="spinner"></span>` : ""}`);
  }

  // Resample a frame to 16 kHz when the AudioContext could not run at 16 kHz
  function toRate(f) {
    if (!ctx || ctx.sampleRate === RATE) return f;
    const ratio = ctx.sampleRate / RATE, out = new Float32Array(Math.floor(f.length / ratio));
    for (let i = 0; i < out.length; i++) out[i] = f[Math.floor(i * ratio)];
    return out;
  }

  function onFrame(raw) {
    if (!running) return;
    const f = toRate(raw);
    let sum = 0; for (let i = 0; i < f.length; i++) sum += f[i] * f[i];
    const rms = Math.sqrt(sum / f.length);
    $("live-level").style.width = Math.min(100, rms * 600) + "%";
    const speech = rms > Math.max(0.012, floor * 2.5);
    if (!speech && !speaking) floor = 0.95 * floor + 0.05 * rms;  // track background noise between sentences
    frames.push(f);
    const ms = frameMs(f);
    if (speech) { if (!speaking) segStart = performance.now() - startedAt - PRE_ROLL_MS; speaking = true; silenceMs = 0; speechMs += ms; }
    else if (speaking) silenceMs += ms;
    const total = frames.reduce((a, x) => a + frameMs(x), 0);
    if (!speaking) {  // keep only a short pre-roll before speech starts
      while (frames.length && total - frameMs(frames[0]) > PRE_ROLL_MS && frames.length > 3) frames.shift();
      return;
    }
    if ((silenceMs >= END_SILENCE_MS && speechMs >= MIN_SPEECH_MS && pending < 3) || total >= (pending >= 2 ? MAX_UTTER_MS * 2 : MAX_UTTER_MS)) flush();
    else if (silenceMs >= END_SILENCE_MS) { frames = []; speaking = false; speechMs = 0; } // a click or cough
  }

  function flush() {
    if (!frames.length || !ws || ws.readyState !== WebSocket.OPEN) { frames = []; return; }
    const len = frames.reduce((a, f) => a + f.length, 0), buf = new Float32Array(len);
    let o = 0; for (const f of frames) { buf.set(f, o); o += f.length; }
    frames = []; speaking = false; silenceMs = 0; speechMs = 0;
    if (len < RATE * 0.3) return;
    ws.send(buf.buffer);
    pending++;
    segs.push({ id: segs.length + 1, at: Math.max(0, segStart), dur: len / RATE, done: false });
    renderLines(); updatePending();
  }

  async function begin(kind) {
    if (running) return;
    resetView();
    $("live-mic").disabled = $("live-play").disabled = true;
    try {
      status('<span class="spinner"></span>Connecting…');
      await openSocket($("live-lang").value);
      try { ctx = new AudioContext({ sampleRate: RATE }); } catch (e) { ctx = new AudioContext(); }
      await ctx.audioWorklet.addModule("/static/mic-worklet.js");
      node = new AudioWorkletNode(ctx, "pcm-tap");
      node.port.onmessage = (e) => onFrame(e.data);
      sink = ctx.createGain(); sink.gain.value = 0; node.connect(sink); sink.connect(ctx.destination); // keeps the worklet running
      if (kind === "mic") {
        stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
        source = ctx.createMediaStreamSource(stream);
      } else {
        const data = await (await fetch($("live-sample").value)).arrayBuffer();
        const audio = await ctx.decodeAudioData(data);
        source = ctx.createBufferSource(); source.buffer = audio;
        source.connect(ctx.destination);  // the audience hears the call
        source.onended = () => setTimeout(() => stop(), 700);
        source.start();
      }
      source.connect(node);
      running = true; startedAt = performance.now(); floor = 0.01;
      $("live-stop").hidden = false; updatePending();
    } catch (e) {
      status(esc(e.name === "NotAllowedError" ? "Microphone permission was denied. Allow it in the browser's address bar." : e.message));
      cleanup(); $("live-mic").disabled = $("live-play").disabled = false;
    }
  }

  function cleanup() {
    try { if (source && source.stop) source.stop(); } catch (e) { /* already stopped */ }
    if (stream) stream.getTracks().forEach((t) => t.stop());
    if (ctx) ctx.close().catch(() => {});
    stream = source = node = sink = ctx = null;
    $("live-level").style.width = "0";
  }

  function stop(socketClosed) {
    if (!running && !ending) return;
    if (running && speaking && speechMs >= 300) flush();
    running = false; ending = !socketClosed;
    cleanup();
    $("live-stop").hidden = true;
    if (socketClosed) {
      pending = 0; ending = false;
      for (const s of segs) { if (!s.done) { s.done = true; s.text = s.text || ""; } }
      renderLines();
      status(lastResult ? "Connection closed before the call finished." : "Connection closed.");
      $("live-mic").disabled = $("live-play").disabled = false;
      return;
    }
    updatePending(); maybeFinish();
  }

  function maybeFinish() {
    if (!ending || pending > 0 || !ws) return;
    ending = false;
    if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "stop" }));
  }

  function onFinal(m) {
    ws = null;
    $("live-mic").disabled = $("live-play").disabled = false;
    const n = segs.filter((s) => s.done && s.text).length;
    status(m.result ? `Call ended · ${n} sentence${n === 1 ? "" : "s"} · final verdict: <strong>${esc(window.SS.VERDICT[m.result.verdict].word)}</strong>`
      : "Call ended. No speech was heard.");
    if (!m.result) $("live-marked").innerHTML = '<span class="muted">No speech was heard. Check the microphone and the input level.</span>';
  }

  $("live-mic").addEventListener("click", () => begin("mic"));
  $("live-play").addEventListener("click", () => begin("sample"));
  $("live-stop").addEventListener("click", () => stop());
  loadSamples();
})();
