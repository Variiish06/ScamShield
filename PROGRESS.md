# PROGRESS

## ☀️ MORNING SUMMARY

### What works
* **End-to-end app**: text and audio in; verdict (SCAM/SUSPICIOUS/SAFE) + probability, category, highlighted tactic
  spans with legend, EN/ಕನ್ನಡ explanation that always includes the 1930 / cybercrime.gov.in advice. Mobile-friendly UI
  with 8 preloaded examples, fully offline after the first model download.
* **Dataset**: 3,664 template examples (48 scam + 34 legit families, 5 language variants, noise) + 318 hand-written
  test messages; validator passes with 0 problems; `data/DATASET_CARD.md`.
* **Models**: TF-IDF+LR baseline, multilingual regex tactic lexicon, joint MuRIL model (verdict + category + BIO spans,
  trained 3 epochs on CPU). Runtime default = 50/50 ensemble + rules-first hybrid spans + fusion rule.
* **Audio**: faster-whisper small int8 on CPU; 3 sample WAVs in `data/samples/audio/`.
* **API**: `/health`, `/analyze/text`, `/analyze/audio`, `/examples`, `/whatsapp/webhook` (Twilio TwiML stub), docs at `/docs`.
* **Tests**: 34 pytest tests pass (fresh venv, main venv, and baseline-only fallback mode).
* **Final check (M11) done**: fresh venv from `requirements.txt` → tests pass → `.\run.ps1 app` → `/health` OK →
  3 curl `/analyze/text` calls correct (Hinglish digital arrest = SCAM, HDFC OTP = SAFE, Kanglish parcel scam = SCAM) +
  audio upload = SCAM.

### Commands to start the demo (Windows, PowerShell, from the project folder)
```powershell
.\run.ps1 app          # opens http://localhost:8000 (first start ~10-20 s to load MuRIL)
.\run.ps1 test         # optional: 34 tests
```
(`make` is not installed on this PC; `run.ps1` has the same targets: setup, data, train, eval, app, test.
If PowerShell blocks the script: `Set-ExecutionPolicy -Scope Process Bypass` first.)
Demo walkthrough: `reports/DEMO_SCRIPT.md`. First audio upload downloads/loads Whisper (~10-20 s); do one warm-up.

### Final key metrics (all from `reports/RESULTS.md`)
| | Template test (unseen families) | Hand-written test |
|---|---|---|
| Pipeline flagged accuracy: ensemble (runtime) / TF-IDF / MuRIL | **0.997** / 0.931 / 0.987 | **0.950** / 0.937 / 0.906 |
| Category macro-F1: ensemble / TF-IDF / MuRIL | **0.469** / 0.352 / 0.433 | 0.522 / **0.740** / 0.353 |
| Tactic span partial F1: hybrid / rules / MuRIL | **0.769** / 0.761 / 0.677 | **0.735** / 0.733 / 0.508 |
Hand-written test, runtime pipeline: misses 14/164 scams and wrongly flags 2/154 legitimate messages. Latency ≈ 65 ms/message on CPU.

### What failed, was cut or is weaker than hoped
* **MuRIL alone generalises poorly to hand-written text** (verdict macro-F1 0.728 vs TF-IDF 0.912): it over-fits the
  template style after 3 CPU epochs and misses many hand-written Hinglish/Kanglish scams. I made the **ensemble** the
  runtime default *after* seeing this, and that is stated openly in RESULTS.md / DECISIONS #14 (so the ensemble's hand-test numbers are optimistic).
* Training run 1 (bs16, lr3e-5) underfit the span head (F1 0.0 after epoch 1) and was restarted (bs8, lr5e-5).
* **Category accuracy is mediocre** (macro-F1 ≈ 0.35–0.52 on unseen scenarios / hand test with the transformer); common confusions:
  courier vs digital arrest, task-job vs investment. The demo's Kannada electricity example gets SUSPICIOUS with the wrong category (the demo script says so).
* Hinglish TTS sample is read by an English voice → garbled transcript (no Hindi/Kannada offline TTS voice installed).
* Streamlit/Gradio alternative skipped (optional). Split is 57/18/18 rather than 70/15/15 (family-level split with few families).
* Screenshots and team names are placeholders in README / report.

### The 3 most important things to check or improve yourself
1. **Have a native Kannada (and Hindi) speaker review** the Kannada explanation templates (`src/scamshield/explain/generator.py`)
   and the native-script data. I wrote them carefully but they have not been checked by a native speaker.
2. **Test on real messages** (your family's SMS/WhatsApp, with consent; real Hindi/Kannada voice notes). The data is
   synthetic and every score is an upper bound. Add any failures as new seeds/templates and retrain.
3. **Verify the references** in `reports/PROJECT_REPORT.md` and add screenshots + team details; consider retraining MuRIL
   for more epochs on a GPU (Colab) with more style-diverse templates. That is the clearest path to beating the TF-IDF baseline on hand-written text.

## 2026-11-29 v2: Live call, word importance, link risk, new UI
- Review feedback: the project looked basic and the UI looked AI-generated. Added three features and a new UI.
- Live call over WebSocket with pause-based chunking; on the sample call the verdict moves SAFE -> SUSPICIOUS -> SCAM
  sentence by sentence, Whisper takes 3.5-6 s per chunk on CPU.
- Word importance: occlusion (~4 s for a 38-word message) and LIME (~14 s, R^2 0.78 on the Hinglish example).
- Offline link / phone / UPI / amount risk check, shown in every result.
- UI rebuilt in OptiTeach's visual language with Light / Dark / Projector themes; checked at laptop and phone width.
- Tests: 45 pass (11 new: risk rules, attribution on a toy model, explain/metrics/samples endpoints, live socket).

## 2026-10-23 M11 — Final check
- Fresh venv (`.venv_fresh`, deleted afterwards) installed from README commands + requirements.txt without errors; 34/34 tests pass.
- `.\run.ps1 app` → /health OK (ensemble backend, audio enabled); 3 curl text checks + 1 audio check correct; emoji-only handled.
- Last fixes found during the check: rules-first hybrid spans (val-justified), no mid-word rule spans, clearer wording for fusion-based SCAM verdicts.

## 2026-10-23 M0 — Scaffold
- Repo layout, venv (.venv, Python 3.13.7), requirements.txt, Makefile, run.ps1, run.sh, DECISIONS.md created.
- CPU-only machine (no CUDA), 15.6 GB RAM.

## 2026-10-23 M1 — Dataset
- 48 scam template families + 34 legit families (hand-written, 2-5 language variants each), slot filling, span-preserving noise.
- 164 hand-written scam seeds + 154 legit seeds -> separate `hand_test` (318 rows, never augmented).
- Total ~3,980 examples; validator passes (0 problems, no family leakage). Dataset card generated from real stats.
- Note: split by family gives ~57/18/18, not 70/15/15 (few families per category) — documented in the card.

## 2026-10-23 M2 — Baselines
- TF-IDF (char_wb 2-5 + word 1-2) + LogisticRegression for verdict and category -> models/baseline.joblib, reports/metrics_baseline.json.
- Verdict acc: val 0.970, test 0.907, hand_test 0.912. Category (hierarchical) macro-F1: test 0.352, hand_test 0.740.
- Rule-based tactic detector (src/scamshield/tactics/rules.py): partial-overlap span F1 test 0.760, hand_test 0.734; exact F1 ~0.2 (rule spans are shorter than gold clause-level spans).
- Weakness: category on *unseen template families* is poor (whole scenarios held out, only 2-8 train families per category).

## 2026-10-23 M3 — Transformer (joint MuRIL)
- google/muril-base-cased, one encoder + verdict/category/BIO heads, CPU, 3 epochs × ~17.5 min, best = epoch 3.
- Run 1 (bs16, lr3e-5) underfit the token head (span F1 0.0 after epoch 1) → restarted with bs8, lr5e-5.
- Val (epoch 3): verdict F1 0.883, category F1 0.323, span partial F1 0.610. Weights in models/transformer (git-ignored).

## 2026-10-23 M4 — Evaluation
- reports/RESULTS.md + figures + metrics_eval.json, generated by `make eval`.
- Hand-written test, full pipeline flagged accuracy: TF-IDF 0.937, MuRIL 0.906, ensemble 0.950. Template test: 0.931 / 0.986 / 0.997.
- MuRIL alone is weak on hand-written Hinglish/Kanglish (overfits template style); runtime default = ensemble (DECISIONS #14).
- Spans (hand test, partial F1): rules 0.733, MuRIL 0.508, hybrid 0.688. Latency: full pipeline ~65 ms/message on CPU.

## 2026-10-23 M5 — Audio
- faster-whisper small int8 CPU works (av pinned to 15.1.0). 3 TTS samples in data/samples/audio (pyttsx3/SAPI).
- English samples transcribe almost perfectly (~7-21 s each while training ran in parallel); the Hinglish sample read by an English voice transcribes badly (TTS limitation).

## 2026-10-23 M6/M7/M8 — Explanations, API, UI, WhatsApp stub
- Template EN/KN explanations with mandatory advice; fusion rule documented in README/DECISIONS.
- FastAPI: GET /health, GET /examples, POST /analyze/text, POST /analyze/audio, POST /whatsapp/webhook (TwiML), UI at /.
- Mobile-friendly single page with examples dropdown, colour highlights + legend, EN/ಕನ್ನಡ toggle, audio upload. No Streamlit/Gradio (optional, skipped).

## 2026-10-23 M9 — Tests
- 34 pytest tests (data validator, span alignment incl. noise, 10 fixed pipeline examples, empty/emoji/long input, fusion, API, WhatsApp). All pass with the ensemble and with the baseline backend.

## 2026-10-23 M10 — Documentation
- README (problem, Mermaid architecture, setup for Windows/macOS/Linux, run, retrain, results summary, WhatsApp setup, limitations, future work).
- reports/PROJECT_REPORT.md (academic draft), reports/DEMO_SCRIPT.md (5-min walkthrough checked against actual outputs), reports/SLIDES_OUTLINE.md.
