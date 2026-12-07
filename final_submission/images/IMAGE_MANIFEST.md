# ScamShield — Image Manifest (`final_submission/images/IMAGE_MANIFEST.md`)

Contains the 7 requested PNG images (`>= 1900 px` wide, 300 dpi, white background) in `final_submission/images/`. No repository source code, dataset, model weight, or metrics file was modified.

| Filename | What It Shows | Data Source or App Route | Pixel Size | Status |
|---|---|---|---|---|
| `fig01_architecture.png` | End-to-end architecture diagram: Inputs (text / audio upload / live mic) → `faster-whisper` ASR (audio only) → normalisation & entity extraction → parallel detectors (TF-IDF+LR, joint MuRIL, regex tactic lexicon with negation guard) → 50/50 ensemble & span merge (rules first) → `fuse(p, h)` → bilingual EN/KN explainer + entity risk checker + on-demand XAI → Web UI / WhatsApp | `src/scamshield/pipeline.py`, `src/scamshield/api/app.py`, `src/scamshield/asr/transcribe.py`, `src/scamshield/risk/entities.py`, `src/scamshield/explain/generator.py` | 2550 × 1380 | OK |
| `fig04_fusion_decision.png` | Decision tree of `fuse(p, h)` exactly as coded in `pipeline.py` (`T_SCAM = 0.80`, `T_SUSP = 0.50`, `T_LOW = 0.30`; `h` = count of distinct high-risk tactics excluding `AUTHORITY_IMPERSONATION`) | `src/scamshield/pipeline.py` (`HIGH_RISK`, `T_SCAM`, `T_SUSP`, `T_LOW`, `fuse`) | 2460 × 1350 | OK |
| `fig06_verdict_macro_f1.png` | Grouped bar chart of model-only verdict macro-F1 for `TF-IDF+LR`, `muril-base-cased (joint)`, and `Ensemble (MuRIL+TF-IDF)` on `test` (`n=696`) vs `hand_test` (`n=318`) | `reports/metrics_eval.json` → `sets.{test,hand_test}.cls.<system>.verdict.macro_f1` | 2160 × 1200 | OK |
| `fig09_language_breakdown.png` | Per-language (`english`, `hinglish`, `kanglish`, `hindi_devanagari`, `kannada_script`) model-only verdict macro-F1 and pipeline flagged accuracy on `hand_test` for `Ensemble (MuRIL+TF-IDF)`, with `n` shown under each label | `reports/metrics_eval.json` → `sets.hand_test.by_lang["Ensemble (MuRIL+TF-IDF)"].<lang>.{n,verdict_macro_f1,pipeline_flagged_acc}` | 2280 × 1230 | OK |
| `shot01_scam_check.png` | Real Chrome capture of `#/check` with *"Digital arrest (Hinglish)"* selected: red `Scam (95%)` badge, `Digital arrest scam`, highlighted spans, numbered margin notes, and English explanation | `http://localhost:8000/#/check` (`src/scamshield/api/examples.py` #1) | 1980 × 1062 | OK |
| `shot03_hard_negative_otp.png` | Real Chrome capture of `#/check` with *"Legit: bank OTP (tricky)"* selected: green `Looks safe (1%)` card, zero tactic highlights | `http://localhost:8000/#/check` (`src/scamshield/api/examples.py` #6) | 1980 × 1062 | OK |
| `shot06_entity_risk_xai.png` | Real Chrome capture of `#/check` with *"KYC expiry link (English)"* selected: `High risk` URL table (`sbi-yono-pan.cc/update`) and Occlusion word-importance bars (`+0.246`) | `http://localhost:8000/#/check` (`src/scamshield/api/examples.py` #3 + `POST /explain/words` occlusion) | 1980 × 1062 | OK |

### Unverified Values
None — every plotted metric and count was extracted directly from `reports/metrics_eval.json`, and all screenshots are live captures from the running app at `http://localhost:8000`.
