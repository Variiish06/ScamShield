# ScamShield — Gaps, Discrepancies, and To-Do Checklist (`04_gaps_and_todo.md`)

Everything you must verify, supply, or fix before final submission and viva defense.

---

## 1. Placeholders & Personal Details to Fill In
- [ ] **`[Team Names]` and `[USN]`** in `ScamShield_Final_Report.md` (Title Page) and `ScamShield_PPT_Outline.md` (Slide 1).
- [ ] **`[Guide Name]`** in `ScamShield_Final_Report.md` (Title Page) and `ScamShield_PPT_Outline.md` (Slide 1).
- [ ] **Confirm Department & Institution:** Currently set to `Department of Computer Science and Engineering, RVCE Bengaluru` (verify exact formatting required by RVCE EL template).

---

## 2. Screenshots to Capture Before PPT / Submission
Start the server (`http://localhost:8000`) and capture the 6 screenshots listed in `ScamShield_PPT_Outline.md` (use **Projector** or **Light** theme for clean slides):
- [ ] `shot_01_scam_check.png`: `#/check` → *"Digital arrest (Hinglish)"* (`SCAM` badge, spans, margin notes, English tab).
- [ ] `shot_02_kannada_tab.png`: `#/check` → **ಕನ್ನಡ** tab active with `1930` / `cybercrime.gov.in` advice.
- [ ] `shot_03_hard_negative_otp.png`: `#/check` → *"Legit: bank OTP (tricky)"* (`SAFE`).
- [ ] `shot_04_entity_risk_xai.png`: `#/check` → *"KYC expiry link (English)"* (`sbi-yono-pan.cc/update` `High risk` + Occlusion/LIME bar chart).
- [ ] `shot_05_live_call.png`: `#/live` → replay of `scam_digital_arrest_en.wav` *(Note: requires `faster-whisper==1.2.1` + `av==15.1.0` installed first; currently `audio_enabled: false` in global Python)*.
- [ ] `shot_06_results_dashboard.png`: `#/results` → live `/metrics` tables + confusion matrices.

---

## 3. Reproducibility & Code Action Items
- [ ] **Missing Training Scripts (`src/scamshield/models/`):** Upstream GitHub omitted `src/scamshield/models/` because `.gitignore` line 4 has `models/` instead of `/models/`. `joint.py` and `decode.py` were reconstructed locally so inference and `pytest` run, but **`baseline.py` and `train_transformer.py` are still missing from the repo**. Action: ask the team member who trained the models to change `.gitignore` to `/models/` and commit `src/scamshield/models/baseline.py` and `train_transformer.py`.
- [ ] **Audio Support & Dependency Alignment (`faster-whisper`, `scikit-learn 1.9.1`):** On this machine's global Python 3.13.3 environment, `faster-whisper` and `av` are missing (`audio_enabled: false`) and `baseline.joblib` raises `InconsistentVersionWarning` (`1.9.1` vs `1.8.0`). Run `.\run.ps1 setup` to create `.venv` with the exact `requirements.txt` versions before live audio demos.
- [ ] **Pytest `TestClient` Timeout Note:** `tests/test_pipeline.py` passed (`18/18` in `48.46 s`), whereas running `tests/test_api.py` via `TestClient` stalled beyond `45 s` in the sandbox (likely ~50 s cold MuRIL load + `anyio`/asyncio interaction). Confirm `.\run.ps1 test` passes cleanly inside `.venv` outside the sandbox.

---

## 4. Document vs. JSON / Code Discrepancies Found During Audit
*(Per instructions, `reports/metrics_eval.json` and actual code/data files were treated as the ground truth in `ScamShield_Final_Report.md`.)*

| Item | Conflicting Value in Repo Docs | Verified Ground Truth (`metrics_eval.json` / Code / Data) |
|---|---|---|
| **Scam template family count** | `README.md` line 53 says **"48 hand-written scam template families"** | `load_templates()` parses **47 scam families** + 34 legitimate = **81 total** (`templates_scam_1.txt`, `templates_scam_2.txt`, `templates_legit.txt`; matches `51 + 15 + 15 = 81` in `DATASET_CARD.md`). |
| **Template dataset size** | `README.md` line 55 & `PROJECT_REPORT.md` line 13 say **"~3,660"** | Exact count in `data/processed/` is **3,664** template rows (`2,268 + 700 + 696`) + `318` `hand_test` = **3,982 total** (`all.jsonl`). |
| **MuRIL CPU latency** | `reports/PROJECT_REPORT.md` line 147 says **"MuRIL ≈ 66 ms"** | `reports/metrics_eval.json` (`latency.muril-base-cased (joint).mean_ms`) is **59.96 ms** (`p50: 59.81 ms`, `p95: 101.73 ms`), matching `60.0 ms` in `RESULTS.md` line 172. |
| **Hybrid span partial F1 (`hand_test`)** | `reports/PROJECT_REPORT.md` line 148 & `PROGRESS.md` line 95 say **"hybrid 0.688"** (older M4 log) | `reports/metrics_eval.json` & `RESULTS.md` line 85 report **0.7352** (`0.735`). |
| **Pytest test count** | `PROGRESS.md` line 15 says **"34 pytest tests"** (v1) and line 63 says **"45 pass"** (v2) | Current `tests/` files contain **45 test cases** (`test_data.py`: 9, `test_pipeline.py`: 18, `test_api.py`: 7, `test_features.py`: 11). |
| **Pre-existing `PROJECT_REPORT.md` scope** | `reports/PROJECT_REPORT.md` predates v2 (no live call, no LIME/occlusion, no entity risk checker, no Phase-I Literature Review / Novelty / Feasibility tables) | Reconciled in `final_submission/ScamShield_Final_Report.md`. |
| **Kannada electricity example (`examples.py #4`)** | `DEMO_SCRIPT.md` line 38 says *"~24% ... SUSPICIOUS ... digital_arrest"* | Verified live output: `SUSPICIOUS`, `prob=0.2353` (24%), `cat=digital_arrest`, `tactics=['AUTHORITY_IMPERSONATION', 'PAYMENT_DEMAND', 'URGENCY_THREAT']`. |
| **Police advisory (`examples.py #8`) note** | `DEMO_SCRIPT.md` line 33 expects note *"Some scam-like words were found, but overall the message looks safe"* | In live run, `examples.py #8` returned `SAFE` (`0.0129`) with `tactics=[]` and `risk` marking `cybercrime.gov.in` & `1930` as `official` (note appears only if a high-risk tactic matched prior to clearing). |

---

## 5. Every `[VERIFY]` Item in `ScamShield_Final_Report.md`
1. **Whisper ASR Timings (`7–21 s` for sample clips; `3.5–6 s` per 5 s live chunk):** Found only as prose in `PROGRESS.md` (lines 59, 99), `DECISIONS.md` (#24), and `PROJECT_REPORT.md` (line 147); **no saved ASR log or WER benchmark exists in `reports/`**. *(Clip durations `10.98 s`, `12.40 s`, and `20.69 s` were verified directly via `wave` on `data/samples/audio/*.wav`.)*
2. **Ref [1] (PIB / MHA 2024 cybercrime stats):** Confirm exact Lok Sabha / Rajya Sabha question number, date, and PIB URL (`1,23,672` incidents; `₹1,935.51 crore`).
3. **Ref [2] (I4C Digital Arrest Advisory, 6 March 2025):** Confirm exact I4C / NCRP advisory URL or press-release ID.
4. **Ref [5] (*The News Minute*, 13 Dec 2024):** Confirm exact author name and article URL (`₹109 crore` Karnataka, `₹9.45 crore` recovered, `480/641` Bengaluru `₹42.4 crore`).
5. **Refs [6–9] (MuRIL, IndicNLPSuite, Vistaar, IndicSUPERB):** Confirm full author lists, venue page numbers, and DOIs against the published PDFs.
6. **Ref [10] (AI4Bharat ASR / IndicWhisper):** Confirm exact GitHub/paper citation and URL.
7. **Refs [11–14] (Truecaller, Google Messages, WhatsApp, Sanchar Saathi Chakshu):** Add official product/portal URLs and access dates.
8. *(Optional additional citations if desired)*: `src/scamshield/explain/attribution.py` implements LIME (Ribeiro et al., KDD 2016) and `src/scamshield/asr/transcribe.py` uses Whisper (Radford et al., ICML 2023). Add them to Section 16 only if you verify and wish to extend the 14-item reference list.

---

## 6. Evaluations Not Done (Confirm Honesty Framing for Viva)
- **Audio ASR WER:** Not evaluated (only 3 offline TTS `.wav` clips exist, with English SAPI voice reading Hinglish).
- **Human Evaluation of Explanations:** Not evaluated (native Kannada/Hindi speaker review recommended in `PROGRESS.md`).
- **Standalone `rules-only` Verdict Accuracy:** Not logged in `reports/metrics_eval.json` (only rule span P/R/F1 is logged).
- **Linear SVM & IndicBERT Comparisons:** Not trained or evaluated.
