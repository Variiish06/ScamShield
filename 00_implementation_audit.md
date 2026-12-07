# ScamShield — Implementation Audit (`00_implementation_audit.md`)

**Repository audited:** `https://github.com/Variiish06/ScamShield` (commit `5eee7d6` on `main`, plus trained weights from release tag `models-v1` and locally restored `src/scamshield/models/`).  
**Audit basis:** Direct inspection of source files, `models/` artifacts, `data/processed/*.jsonl`, and `reports/*.json` / `reports/*.md`.

---

## 1. Project Folder Tree

```text
ScamShield/
├── .gitignore                        # Git ignore rules (NOTE: unanchored `models/` also ignored `src/scamshield/models/`)
├── DECISIONS.md                      # Chronological engineering/research design log (24 decisions)
├── Makefile                          # Unix targets: setup, models, data, train, eval, app, test
├── PROGRESS.md                       # Milestone log (M0–M11 + v2 feature additions)
├── README.md                         # Project overview, Mermaid architecture, setup, API & results summary
├── requirements.txt                  # Pinned Python 3.10+ dependencies (20 packages)
├── run.ps1                           # Windows PowerShell runner for setup, models, data, train, eval, app, test
├── run.sh                            # POSIX shell runner equivalent to run.ps1
├── app/
│   └── static/
│       ├── index.html                # Single-page UI with 5 views (#/check, #/live, #/upload, #/how, #/results)
│       ├── app.js                    # Vanilla JS router, text/audio analysis, XAI weights, results renderer (no React/build)
│       ├── live.js                   # Live-call VAD, 16 kHz resampling, and /ws/live WebSocket streaming client
│       ├── mic-worklet.js            # AudioWorkletProcessor (pcm-tap) emitting 100 ms float32 audio frames
│       ├── style.css                 # Offline design system (Light, Dark, Projector themes; OptiTeach-inspired palette)
│       └── fonts/                    # Bundled Atkinson Hyperlegible Next & Mono woff2 fonts + OFL.txt
├── data/
│   ├── DATASET_CARD.md               # Auto-generated dataset documentation and split statistics
│   ├── processed/
│   │   ├── all.jsonl                 # Combined 3,982 records (template + hand_test)
│   │   ├── train.jsonl               # 2,268 training records (51 template families)
│   │   ├── val.jsonl                 # 700 validation records (15 template families)
│   │   ├── test.jsonl                # 696 unseen-family test records (15 template families)
│   │   └── hand_test.jsonl           # 318 unaugmented hand-written seed test records
│   └── samples/audio/
│       ├── legit_delivery_en.wav     # Offline TTS sample (484,164 bytes)
│       ├── scam_digital_arrest_en.wav# Offline TTS sample (912,526 bytes)
│       └── scam_kyc_hinglish.wav     # Offline TTS sample (547,006 bytes, English SAPI voice)
├── models/                           # Unpacked from GitHub release `models-v1` (ScamShield-models.zip, 886 MB)
│   ├── baseline.joblib               # Pickled scikit-learn TF-IDF + LogisticRegression pipelines (verdict & category)
│   └── transformer/
│       ├── config.json               # MuRIL BERT architecture config (hidden_size=768, 12 layers, vocab=197,285)
│       ├── joint_heads_and_encoder.pt# 950 MB state_dict (encoder + verdict_head + category_head + token_head)
│       ├── meta.json                 # Encoder name, max_len=128, epoch=3, val_score=0.6050, 17 BIO tags
│       ├── tokenizer.json            # Fast WordPiece tokenizer
│       └── tokenizer_config.json     # Tokenizer settings
├── reports/
│   ├── DEMO_SCRIPT.md                # 5-minute walkthrough script with expected example outputs
│   ├── PROJECT_REPORT.md             # Pre-existing draft report (v1 era, 208 lines, predates v2 features)
│   ├── RESULTS.md                    # Auto-generated evaluation tables from `evaluate.py`
│   ├── SLIDES_OUTLINE.md             # Brief 10-slide EL review outline
│   ├── error_notes.json              # 15 hand-written error analyses (used by `evaluate.py`)
│   ├── metrics_baseline.json         # Baseline + rule validation/test/hand_test JSON metrics
│   ├── metrics_eval.json             # Full evaluation metrics (TF-IDF+LR, MuRIL, Ensemble, spans, latency, errors)
│   ├── train_log_transformer.json    # Epoch 1–3 training loss and validation F1 log
│   └── figures/                      # 13 PNG plots (12 confusion matrices + lang_breakdown_hand_test.png)
├── scripts/
│   └── make_audio_samples.py         # Generates `data/samples/audio/*.wav` offline via `pyttsx3`
├── src/scamshield/
│   ├── __init__.py                   # Package marker
│   ├── download_models.py            # Downloads & unpacks `ScamShield-models.zip` from GitHub release `models-v1`
│   ├── evaluate.py                   # Full evaluation script generating `RESULTS.md`, `metrics_eval.json`, and figures
│   ├── metrics.py                    # `cls_metrics` (accuracy, macro-F1, CM) and `span_metrics` (exact & partial P/R/F1)
│   ├── pipeline.py                   # `ScamShield` orchestrator: ensemble averaging, span merging, fusion rule, explain
│   ├── api/
│   │   ├── app.py                    # FastAPI app, lifespan model loading, REST endpoints, static mounts
│   │   ├── examples.py               # 8 preloaded UI demo messages (scams + tricky hard negatives)
│   │   ├── live.py                   # WebSocket `/ws/live` streaming ASR + cumulative transcript re-scoring
│   │   ├── schemas.py                # Pydantic request/response models
│   │   ├── serve.py                  # Uvicorn launcher (opens browser after 4 s unless `SCAMSHIELD_NO_BROWSER=1`)
│   │   └── whatsapp.py               # Twilio WhatsApp `/whatsapp/webhook` returning TwiML XML
│   ├── asr/
│   │   └── transcribe.py             # `faster-whisper` small (int8 CPU / float16 CUDA) file & live-chunk ASR
│   ├── data/
│   │   ├── build_dataset.py          # Deterministic (seed=42) template slot-filler, splitter, and JSONL writer
│   │   ├── make_card.py              # Generates `data/DATASET_CARD.md` from JSONL splits
│   │   ├── noise.py                  # Span-preserving noise (typos, SMS shorteners, caps/lower, punctuation, emojis)
│   │   ├── schema.py                 # `TACTICS`, `CATEGORIES`, `VERDICTS`, `LANG_TAGS`, JSONL I/O
│   │   ├── seeds_legit.txt           # 154 hand-written legitimate seed messages (no augmentation)
│   │   ├── seeds_scam.txt            # 164 hand-written scam seed messages with inline `[[CODE|...]]` spans
│   │   ├── slots.py                  # Fictional Indian names, banks, agencies, UPI IDs, links, Indian-grouped ₹ amounts
│   │   ├── templates_legit.txt       # 34 legitimate scenario families (OTP, delivery, bank alerts, advisories, chat)
│   │   ├── templates_scam_1.txt      # Scam scenario templates part 1
│   │   ├── templates_scam_2.txt      # Scam scenario templates part 2
│   │   └── validate.py               # Checks span substrings, label consistency, duplicate IDs, family/text leakage
│   ├── explain/
│   │   ├── attribution.py            # Black-box word importance (`occlusion` and `lime` via Ridge) on ensemble
│   │   └── generator.py              # Deterministic bilingual (English + Kannada) template explainer + 1930 advice
│   ├── models/                       # [MISSING IN UPSTREAM GIT DUE TO `.gitignore`; RESTORED LOCALLY]
│   │   ├── __init__.py               # Package marker
│   │   ├── decode.py                 # `hierarchical_category` and `decode_bio_word_spans`
│   │   └── joint.py                  # `JointModel` and `JointPredictor` loading `models/transformer/`
│   ├── risk/
│   │   └── entities.py               # Offline regex + Levenshtein/homoglyph checker for URLs, phones, UPI, emails, amounts
│   └── tactics/
│       └── rules.py                  # Multilingual regex lexicon for 8 tactics + negation guard + greedy length merge
└── tests/
    ├── conftest.py                   # Adds `src/` to `sys.path`
    ├── test_api.py                   # 7 FastAPI `TestClient` tests
    ├── test_data.py                  # 6 dataset validator and span-alignment tests
    ├── test_features.py              # 11 tests (entity risk, occlusion, LIME, `/explain/words`, `/metrics`, `/ws/live`)
    └── test_pipeline.py              # 18 end-to-end pipeline, fusion, negation, truncation, and empty-input tests
```

---

## 2. Tech Stack Actually Used

### Declared in `requirements.txt`
- **Language / Runtime:** Python 3.10+ (developed on 3.13.7 per `DECISIONS.md`; verified locally on Python 3.13.3).
- **ML / NLP / Math:** `torch==2.14.1` (CPU wheel in `run.ps1` / `Makefile`), `transformers==5.20.2`, `accelerate==1.15.0`, `scikit-learn==1.9.1`, `numpy==2.5.4`, `pandas==3.1.0`, `joblib==1.6.0`, `matplotlib==3.11.2`.
- **Backend / API:** `fastapi==0.161.0`, `uvicorn==0.54.0`, `websockets==17.4`, `python-multipart==0.0.32`, `pydantic==2.14.1`, `httpx==0.28.1`, `twilio==9.12.0`.
- **Speech / Audio:** `faster-whisper==1.2.1`, `av==15.1.0` (explicitly pinned to avoid PyAV 19 incompatibility per `DECISIONS.md` #12), `pyttsx3==2.99` (sample WAV generation only).
- **Testing:** `pytest==9.1.1`.
- **Frontend:** Pure HTML5, CSS3 (custom properties, 3 themes), Vanilla ES6 JavaScript (`app.js`, `live.js`), Web Audio API `AudioWorklet` (`mic-worklet.js`), and bundled WOFF2 fonts (`Atkinson Hyperlegible Next` / `Mono`). **No React, no Node/npm build step, no SQLite database, no CDN dependencies.**

### Notable Local Environment Difference Observed
- On this machine, the global Python 3.13.3 environment currently has `torch 2.11.0`, `transformers 4.57.1`, `scikit-learn 1.8.0` (emitting `InconsistentVersionWarning` when unpickling `models/baseline.joblib` saved under `1.9.1`), `fastapi 0.121.3`, `uvicorn 0.38.0`, and `pytest 9.0.1`. `faster-whisper` and `av` are **not** installed globally (`audio_enabled: false` until `.\run.ps1 setup` or `pip install faster-whisper==1.2.1 av==15.1.0` is run).

---

## 3. ML Models Actually Used

### A. TF-IDF + Logistic Regression Baseline (`models/baseline.joblib`)
Inspected directly from the pickled `joblib` object (`keys: ['verdict', 'category']`):
- **Architecture:** Two independent scikit-learn `Pipeline` objects (`verdict` binary classifier `['SAFE', 'SCAM']`; `category` 10-class classifier).
- **Feature Union (`tfidf`):**
  - `char`: `TfidfVectorizer(analyzer='char_wb', min_df=2, ngram_range=(2, 5), sublinear_tf=True)`
  - `word`: `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern='(?u)\\b\\w+\\b')`
- **Classifier (`lr`):** `LogisticRegression(C=5.0, class_weight='balanced', max_iter=3000)`
- **Linear SVM baseline:** **Not implemented** (only Logistic Regression exists in `baseline.joblib` and `reports/`).
- **Training script (`scamshield.models.baseline`):** Referenced in `Makefile` / `run.ps1`, but **absent from git** because `.gitignore` line 4 (`models/`) ignored `src/scamshield/models/`.

### B. Joint MuRIL Transformer (`models/transformer/`)
Inspected directly from `models/transformer/config.json`, `meta.json`, and `joint_heads_and_encoder.pt`:
- **Base Checkpoint:** `google/muril-base-cased` (`BertModel`: 12 layers, 12 attention heads, `hidden_size=768`, `intermediate_size=3072`, `vocab_size=197285`, `max_position_embeddings=512`).
- **IndicBERT:** **Not trained/saved** (listed in `README.md` only as a fallback encoder name if MuRIL fails).
- **Task Heads (shared encoder, `last_hidden_state`):**
  - `verdict_head`: `nn.Linear(768, 2)` on `[CLS]` (`last_hidden_state[:, 0, :]`), indices `0 = SAFE`, `1 = SCAM`.
  - `category_head`: `nn.Linear(768, 10)` on `[CLS]`, ordered by `CATEGORIES` (`schema.py`).
  - `token_head`: `nn.Linear(768, 17)` on token hidden states (`O` + `B-`/`I-` for 8 tactics = 17 BIO tags).
- **Hyperparameters & Training Log (`reports/train_log_transformer.json`, `DECISIONS.md` #8, #15, #16):**
  - `max_len=128`, `batch_size=8`, `lr=5e-5` (heads 20x higher per `DECISIONS.md`), `device=cpu`, 3 epochs (~17.3–17.5 min/epoch; earlier run 1 with batch 16, lr 3e-5 abandoned after epoch 1 produced 0.0 span F1).
  - Loss: sum of three cross-entropy losses. Best epoch: **Epoch 3** (`val_score=0.6050`, mean of `val_verdict_f1=0.8825`, `val_category_f1=0.3228`, `val_span_partial_f1=0.6098`).
  - **Inference decoding:** Hierarchical category decoding (`legitimate` if safe, else argmax over the 9 scam categories); word-level BIO decoding (each whitespace word takes the tag of its first sub-word, spans `< 3` chars dropped).
- **Training scripts (`scamshield.models.train_transformer`, `joint.py`, `decode.py`):** **Absent from upstream git** due to `.gitignore` (`models/`). `decode.py` and `joint.py` (inference) were reconstructed locally to match the saved checkpoint; training scripts remain absent from the repo.

### C. Runtime Ensemble + Fusion (`src/scamshield/pipeline.py`)
- **Probability fusion:** Fixed 50/50 average of MuRIL `P(scam)` and TF-IDF+LR `P(scam)` (`category_probs` also averaged 50/50). Default `SCAMSHIELD_BACKEND=auto` uses `ensemble` when both models exist (`DECISIONS.md` #14).
- **Span merging:** Rule spans take priority; MuRIL BIO spans are added only where they do not overlap rule spans (`DECISIONS.md` #19).
- **Decision fusion rule (`fuse(p_scam, tactics)`):** Let $p = P(\text{scam})$ and $h =$ count of distinct *high-risk* tactics (all 7 tactics except `AUTHORITY_IMPERSONATION`):
  - `SCAM` if $p \ge 0.80$, or ($p \ge 0.50$ and $h \ge 2$)
  - `SUSPICIOUS` if $p \ge 0.50$, or $h \ge 2$, or ($p \ge 0.30$ and $h \ge 1$)
  - `SAFE` otherwise. (If `SAFE`, displayed `spans` and `tactics` are cleared; if any high-risk tactic was found, a note is attached.)

---

## 4. Dataset Details (Computed Directly from `data/processed/*.jsonl` & `src/scamshield/data/`)

- **Source & Construction:** 100% **synthetic / team-authored** (built with an AI coding assistant per `data/DATASET_CARD.md`; **no real victim data**). Generated deterministically (`seed=42`) by `src/scamshield/data/build_dataset.py` from:
  - **81 template families** (47 scam families across 9 categories + 34 legitimate hard-negative families) in `templates_scam_1.txt`, `templates_scam_2.txt`, `templates_legit.txt` *(Note: `README.md` states "48 scam + 34 legit", whereas `load_templates()` actually parses 47 scam + 34 legit = 81 families)*. Each scam family generates 52 slot-filled examples; each legit family generates 36 examples. Inline `[[CODE|phrase]]` markup gives exact character-level tactic spans.
  - **45% noise probability** (`noise.py`): typos (20% on Latin scripts), SMS shorteners (15%), punctuation removal (12%), ALL CAPS (10%) or lowercase (8%), emojis (14%).
  - **318 unaugmented hand-written seeds** (`164` scam in `seeds_scam.txt`, `154` legit in `seeds_legit.txt`) forming `hand_test`.
- **Format:** JSONL (`id`, `text`, `language_mix`, `verdict`, `category`, `spans`, `span_texts`, `family`, `source`, `noise`).
- **Splits (`assign_splits`):** Stratified **family-level** split (`train` 51 families, `val` 15 families, `test` 15 families) ensuring zero scenario/family leakage and at least 1 family per category in `val` and `test` (resulting in ~57% / 18% / 18% by example count rather than 70/15/15). `validate.py` checks 0 errors, 0 duplicate IDs, 0 overlapping/mismatched spans, 0 family/text leakage.

### Computed Split, Verdict, Language, Category, and Tactic Counts
| Metric / Category | `train` | `val` | `test` | `hand_test` | `all` |
|---|---|---|---|---|---|
| **Total examples (`n`)** | **2,268** | **700** | **696** | **318** | **3,982** |
| Template/Seed families | 51 | 15 | 15 | 318 | 399 |
| Noisy examples | 615 | 227 | 207 | 0 | 1,049 |
| Verdict: `SCAM` / `SAFE` | 1,404 / 864 | 520 / 180 | 520 / 176 | 164 / 154 | 2,608 / 1,374 |
| Total tactic spans | 5,274 | 1,828 | 2,040 | 561 | 9,703 |

**Language distribution (`language_mix`):**
| Language mix | `train` | `val` | `test` | `hand_test` | `all` |
|---|---|---|---|---|---|
| `english` | 675 | 193 | 207 | 132 | 1,207 |
| `hinglish` | 703 | 221 | 195 | 80 | 1,199 |
| `kanglish` | 729 | 207 | 228 | 72 | 1,236 |
| `hindi_devanagari` | 91 | 38 | 31 | 17 | 177 |
| `kannada_script` | 70 | 41 | 35 | 17 | 163 |

**Category distribution (10 classes; `hand_test` has 164 scams + 154 legit):**
- `digital_arrest`: train 312, val 104, test 104, hand_test 42 (all 562)
- `kyc_bank_fraud`: train 208, val 52, test 52, hand_test 21 (all 333)
- `courier_customs`: train 156, val 52, test 52, hand_test 13 (all 273)
- `investment_trading`: train 156, val 52, test 52, hand_test 19 (all 279)
- `job_task_scam`: train 156, val 52, test 52, hand_test 18 (all 278)
- `lottery_prize`: train 104, val 52, test 52, hand_test 13 (all 221)
- `other_scam`: train 104, val 52, test 52, hand_test 14 (all 222)
- `sextortion_blackmail`: train 104, val 52, test 52, hand_test 12 (all 220)
- `utility_disconnection`: train 104, val 52, test 52, hand_test 12 (all 220)
- `legitimate`: train 864, val 180, test 176, hand_test 154 (all 1,374)

**Tactic span distribution (8 classes; `all.jsonl` total = 9,703):**
`AUTHORITY_IMPERSONATION` (1,865), `PAYMENT_DEMAND` (1,545), `URGENCY_THREAT` (1,534), `SUSPICIOUS_LINK_OR_APP` (1,212), `TOO_GOOD_TO_BE_TRUE` (1,003), `FEAR_LEGAL_CONSEQUENCE` (1,001), `PERSONAL_INFO_REQUEST` (937), `ISOLATION_SECRECY` (606).

---

## 5. Rule / Evidence Layer

### A. Multilingual Tactic Regex Lexicon (`src/scamshield/tactics/rules.py`)
Case-insensitive Unicode regexes covering English, Hinglish, Kanglish, Devanagari, and Kannada script, extended to full word boundaries and resolved greedily by longest span (tie-break priority: `ISOLATION_SECRECY > PAYMENT_DEMAND > PERSONAL_INFO_REQUEST > SUSPICIOUS_LINK_OR_APP > FEAR_LEGAL_CONSEQUENCE > TOO_GOOD_TO_BE_TRUE > URGENCY_THREAT > AUTHORITY_IMPERSONATION`):
1. `AUTHORITY_IMPERSONATION`: CBI, NCB, TRAI, RBI, SEBI, ED, Customs, Income Tax, Supreme Court, Mumbai/Delhi Police, Cyber Cell, Inspector/DCP/ACP, couriers (FedEx, DHL, Blue Dart, DTDC, India Post, Aramex), banks/brands (SBI, HDFC, ICICI, Axis, Canara, PNB, Kotak, YONO, BESCOM, FASTag, KBC, Paytm, Jio/Airtel), plus Devanagari/Kannada equivalents (`ಸಿಬಿಐ`, `ಪೊಲೀಸ್`, `ಬೆಸ್ಕಾಂ`, `सीबीआई`, `पुलिस`, etc.).
2. `URGENCY_THREAT`: `urgent`, `immediately`, `last warning`, `within X hours`, `will be blocked/disconnected`, `turant`, `jaldi`, `takshana`, `bega`, `ivattu raatri`, `तुरंत`, `ತಕ್ಷಣ`, etc.
3. `ISOLATION_SECRECY`: `do not tell/inform/disconnect`, `stay on video call`, `keep camera on`, `secret investigation`, `kisi ko mat batana`, `katna mat`, `yarigu helabedi`, `horage hogabedi`, `ಹೇಳಬೇಡಿ`, `ಕಟ್ ಮಾಡಬೇಡಿ`, etc.
4. `PAYMENT_DEMAND`: payment verbs (`pay`, `transfer`, `deposit`, `bharo`, `bhejo`, `jama karo`, `kodi`, `kalisi`, `haaki`, `ಪಾವತಿಸಿ`, `ವರ್ಗಾಯಿಸಿ`) near currency (`₹`/`Rs`/`INR`), `fee/charges/tax/deposit/UPI`, `safe/secure/verification RBI account`, UPI handles (`@ybl`, `@okaxis`, `@paytm`, `@oksbi`).
5. `PERSONAL_INFO_REQUEST`: request verbs near `OTP`, `PIN`, `CVV`, `Aadhaar`, `PAN`, `password`, `card/bank details`, `net-banking`, `customer id`, `passport`, plus Devanagari/Kannada equivalents.
6. `SUSPICIOUS_LINK_OR_APP`: shorteners (`bit.ly`, `tinyurl.com`, `wa.me`, `t.me`), cheap/risky TLDs (`.top`, `.xyz`, `.cc`, `.club`, `.online`, `.help`, `.site`, `.icu`, `.live`, `.buzz`, `.co`), `/login|/pay|/verify|/update` paths, `.apk` files, `AnyDesk`/`TeamViewer` installs, QR scan / collect requests.
7. `TOO_GOOD_TO_BE_TRUE`: `earn Rs...`, `guaranteed`, `zero risk`, `10x returns`, `lucky winner`, `KBC/jackpot/free iPhone`, `work from home / ghar baithe`, `pre-approved / bina CIBIL`, `full refund / poora paisa wapas`, Hindi/Kannada equivalents.
8. `FEAR_LEGAL_CONSEQUENCE`: `arrest warrant`, `non-bailable`, `NDPS`, `money laundering`, `hawala`, `digital arrest`, `jail`, `FIR registered`, `drugs/MDMA`, `go viral / send to family/contacts`, Hindi/Kannada equivalents (`ಗಿರಫ್ತಾರ್`/`ಬಂಧನ`/`ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್`, etc.).
- **Negation Guard:** `NEGATION_SENSITIVE = {PAYMENT_DEMAND, PERSONAL_INFO_REQUEST, SUSPICIOUS_LINK_OR_APP}` suppresses matches within a ±40-char sentence window containing negation cues (`do not`, `never`, `kabhi nahi`, `na karein`, `maadabedi`, `ನहीं`, `ಬೇಡ`, etc.), preventing false flags on legitimate bank OTP warnings.

### B. Offline Entity Risk Checker (`src/scamshield/risk/entities.py`) — *v2 addition, display-only*
Extracts URLs, UPI IDs (35 handles), emails, phone numbers, and ₹/Rs/INR amounts without network lookups:
- **URL checks:** `official` allow-list (42 Indian banks/gov/courier domains like `sbi.co.in`, `cybercrime.gov.in`); `high` risk for shorteners (14 domains), raw IPv4 URLs, `.apk` links, brand names inside non-official domains after homoglyph normalization (`0→o, 1→l, 3→e, 4→a, 5→s, 7→t, 8→b, rn→m`), or Levenshtein distance ≤ 2 to an official base domain; `medium` risk for 26 risky TLDs, `http://`, or multi-hyphen/numeric domains; `low` otherwise.
- **Phone checks:** `official` for `1930`, `112`, `100`, `14422`, `1800111109`; `medium` for foreign (`+`/non-`91`) numbers; `low` for Indian mobile/landline/toll-free (`< 8` digits ignored to skip OTPs/years).
- **UPI / Email / Amount:** UPI IDs rated `medium`; emails and amounts rated `low`. Does **not** alter `verdict` or `probability`.

---

## 6. Explanation Layer

1. **Bilingual Template Explainer (`src/scamshield/explain/generator.py`):** No LLM is used. Builds 2–4 deterministic sentences in **English** and **Kannada** (`explanation_en`, `explanation_kn`):
   - Verdict-aware phrasing: `SCAM` with $p \ge 0.80$ ("very likely a ..."); `SCAM` via fusion rule ("likely a ...: it shows several scam warning signs"); `SUSPICIOUS` ("shows warning signs of a possible ..."); `SAFE` ("looks safe ... Still, never share your OTP or PIN").
   - Lists up to 3 detected tactics (prioritized by `TACTIC_ORDER`) plus a category-specific safety tip (`CATEGORY_TIP`).
   - Unconditionally appends `ADVICE_EN` and `ADVICE_KN`: *"Digital arrest does not exist in Indian law. Never transfer money during a call. Report at 1930 or cybercrime.gov.in."*
2. **Post-Hoc Word Importance XAI (`src/scamshield/explain/attribution.py`, `POST /explain/words`) — *v2 addition*:**
   - Model-agnostic black-box attribution over whitespace-tokenized units (capped at 60 units by grouping neighbours; preserves Kannada/Devanagari vowel signs).
   - **Occlusion (default):** $n+1$ calls to the real ensemble `p_scam_batch`; $\text{weight}(w) = p(\text{full}) - p(\text{without } w)$.
   - **LIME:** 160 random binary perturbation masks, cosine-distance exponential kernel ($\sigma = 0.25$), Ridge regression ($\alpha = 1.0$) returning word coefficients, top SCAM/SAFE words, and faithfulness $R^2$.

---

## 7. Backend & Frontend Architecture

### Backend (`src/scamshield/api/`)
FastAPI application (`app.py`) loading the `ScamShield` singleton at startup (`lifespan`):
- `GET /health` → `HealthResponse` (`status`, `model_used`, `audio_enabled`)
- `GET /examples` → 8 curated multilingual demo messages (`examples.py`)
- `GET /samples` → list of WAV files from `data/samples/audio/`
- `GET /metrics` → evaluation JSON (`reports/metrics_eval.json` minus `errors`)
- `POST /analyze/text` (`TextRequest` → `AnalysisResponse`) → empty/emoji-only guard, truncation at 2,000 chars, verdict, probability, category, category_probs, tactic spans, EN/KN explanations, `risk`, latency.
- `POST /explain/words` (`ExplainRequest` with `text`, `method="occlusion"|"lime"`) → per-word attribution weights, `top_scam`, `top_safe`, `r2` (for LIME).
- `POST /analyze/audio` (`UploadFile`, max 25 MB, `.wav/.mp3/.m4a/.ogg/.opus/.webm/.flac/.aac`) → Whisper transcription + text pipeline (`transcript`, `audio_language` added).
- `POST /whatsapp/webhook` (`whatsapp.py`) → Twilio Form webhook (`Body`, `NumMedia`, `MediaUrl0`, `MediaContentType0`) returning TwiML XML (`<Response><Message>...</Message></Response>`).
- `WS /ws/live` (`live.py`) → accepts `start` JSON, binary `float32` 16 kHz PCM frames (up to 30 s/chunk, 15 min/session), filters Whisper silence hallucinations, re-scores cumulative transcript on every segment, returns `segment` / `skip` / `final` JSON.

### Frontend (`app/static/`)
Offline SPA (hash routing, no framework/bundler) with Light, Dark, and high-contrast Projector themes:
- `#/check` (**Message**): example dropdown, 2,000-char composer (`Ctrl+Enter`), verdict card with 30/50/80 threshold meter, highlighted tactic spans + numbered margin notes, EN/ಕನ್ನಡ explanation tabs, entity risk table, on-demand Occlusion/LIME word-importance chart.
- `#/live` (**Live call**): language selector (`auto`/`en`/`hi`/`kn`), mic capture via `AudioWorklet` (`mic-worklet.js`, 100 ms frames) or recorded sample playback, energy-based VAD (700 ms min speech, 600 ms silence cut, 7 s max utterance, 300 ms pre-roll), live transcript timeline, hang-up alarm banner on `SCAM`, and proportional verdict strip.
- `#/upload` (**Recording**): drag-and-drop audio upload rendering the same result view.
- `#/how` (**How it works**) & `#/results` (**Results**): pipeline explanation and live-fetched `/metrics` tables + `/figures/*.png` confusion matrices.

---

## 8. Audio / ASR Pathway

- **Implemented:** Yes, in `src/scamshield/asr/transcribe.py`, wired into `POST /analyze/audio`, `WS /ws/live`, and `POST /whatsapp/webhook`.
- **Model:** `faster-whisper` (`WhisperModel`, default `SCAMSHIELD_WHISPER=small`, `int8` on CPU / `float16` on CUDA), **not** AI4Bharat IndicWhisper as originally proposed.
- **How it works:** File uploads use `beam_size=1, vad_filter=True` with auto-language detection. Live chunks use `temperature=0.0`, `condition_on_previous_text=False`, and the trailing 200 characters of the prior transcript as `initial_prompt` (`live.py`).
- **Runtime caveat:** Can be disabled via `SCAMSHIELD_AUDIO=0`, and automatically disables if `faster-whisper` is missing (`audio_enabled: false` in the current global Python env). Note from `DECISIONS.md` #12: the bundled `scam_kyc_hinglish.wav` was synthesized with an English Windows SAPI voice via `pyttsx3`, so it transcribes poorly. **No ASR Word Error Rate (WER) evaluation exists.**

---

## 9. Evaluation Scripts, Saved Metrics, and Logs

- **Evaluation script:** `src/scamshield/evaluate.py` (compares `TF-IDF+LR`, `muril-base-cased (joint)`, `Ensemble (MuRIL+TF-IDF)`, and `Rules` / `Hybrid` spans across `test` and `hand_test`, computes per-language slices, CPU latency over 100 `hand_test` texts, 13 confusion-matrix/breakdown PNGs, and picks 15 errors for error analysis).
- **Saved outputs already in `reports/`:**
  - `reports/metrics_eval.json` (4,500+ lines of raw classification, span, per-language, latency, and error data)
  - `reports/metrics_baseline.json` (includes `val` metrics + `tactics_rules` val metrics)
  - `reports/train_log_transformer.json` (Epochs 1–3 loss and val F1)
  - `reports/RESULTS.md` (human-readable summary of `metrics_eval.json`)
  - `reports/error_notes.json` (15 hand-written error rationales)
  - `reports/figures/*.png` (13 plots)
- **Unit/Integration tests (`tests/`):** 4 test files (`test_data.py`: 9 parametrized/unit tests; `test_pipeline.py`: 18 tests; `test_api.py`: 7 tests; `test_features.py`: 11 tests) totaling **45 test cases** (`test_pipeline.py` verified 18/18 passing after restoring `src/scamshield/models/`). Note: `PROGRESS.md` mentions "34 pytest tests" for v1 and "45 pass" after v2.

---

## 10. Proposal vs. Actual Implementation Comparison

| Proposed Feature (Phase-I) | Status | Evidence (File Path) | Notes |
|---|---|---|---|
| Explainable EN/HI/KN + code-mixed scam assistant (SCAM / SUSPICIOUS / SAFE) | **Implemented** | `src/scamshield/pipeline.py`, `src/scamshield/explain/generator.py` | Runtime outputs 3-way verdict via fusion rule; explanations in English & Kannada. |
| 10-class scam category + unknown/other fallback | **Implemented** | `src/scamshield/data/schema.py`, `src/scamshield/models/decode.py` | 9 scam categories + `legitimate`, including `other_scam`; hierarchical decoding avoids over-predicting `legitimate`. |
| Annotated dataset (1,500–2,000 examples; advisories, rewritten public cases, consented legit, synthetic, two-reviewer annotation, masked IDs) | **Partially / Diverged** | `src/scamshield/data/build_dataset.py`, `data/DATASET_CARD.md`, `data/processed/*.jsonl` | Larger (`3,982` total: `3,664` synthetic template + `318` hand-written seeds), **100% synthetic/team+AI authored** (no real/consented messages, no two-reviewer IAA study). Fictional slots replace masking. |
| Group-wise (family-level) splits without leakage | **Implemented** | `src/scamshield/data/build_dataset.py`, `src/scamshield/data/validate.py` | Whole template families assigned to single splits; validator verifies 0 leakage. |
| Baselines: TF-IDF + LR, TF-IDF + linear SVM, keyword/rule-based | **Partially implemented** | `models/baseline.joblib`, `src/scamshield/tactics/rules.py` | TF-IDF (char 2–5 + word 1–2) + LR and multilingual regex rules with negation guard implemented. **Linear SVM not implemented.** |
| Fine-tune MuRIL and IndicBERT with multi-task heads (A: risk, B: category, C: BIO tactic spans) | **Partially implemented** | `models/transformer/`, `src/scamshield/models/joint.py`, `DECISIONS.md` | **MuRIL** (`google/muril-base-cased`) fine-tuned jointly with all 3 heads (verdict, category, 17 BIO tags). **IndicBERT not trained** (fallback only in docs). `src/scamshield/models/` was missing in git (`train_transformer.py` / `baseline.py` remain absent). |
| Rule layer supports explanations/fusion but never decides verdict alone | **Implemented (with caveat)** | `src/scamshield/pipeline.py` (`fuse`), `src/scamshield/tactics/rules.py` | Rules never output `SCAM` alone (`p >= 0.8` or `p >= 0.5 & h >= 2`), though `h >= 2` high-risk tactics can raise `SAFE` model probability to `SUSPICIOUS`. |
| Evaluation by language/script/code-mix, span F1, robustness, ablations, human eval, audio WER | **Partially implemented** | `src/scamshield/evaluate.py`, `reports/RESULTS.md`, `reports/metrics_eval.json` | Verdict/category/span F1, per-language slices, noise-tagged examples, and error analysis implemented. **Missing:** audio WER, systematic ablation table, formal human evaluation of explanations. |
| ASR extension (proposed: AI4Bharat / IndicWhisper) | **Implemented (different model) & Went beyond** | `src/scamshield/asr/transcribe.py`, `src/scamshield/api/live.py` | Uses **`faster-whisper` (`small`, int8)** instead of IndicWhisper. Went beyond proposal with real-time `/ws/live` WebSocket call analysis. |
| Planned stack: FastAPI, React, SQLite, Jupyter/Colab | **Diverged** | `app/static/`, `src/scamshield/api/app.py`, `requirements.txt` | Uses FastAPI + **Vanilla JS/HTML/CSS** (no React, no SQLite, no notebooks); trained on local CPU. |
| **Live Call WebSocket + VAD + live verdict strip** | **Went beyond proposal** | `src/scamshield/api/live.py`, `app/static/live.js`, `app/static/mic-worklet.js` | Proposal explicitly scoped out real-time call interception; v2 added speaker-mic live call analysis + recorded-call replay. |
| **Post-hoc Word-Importance XAI (Occlusion & LIME)** | **Went beyond proposal** | `src/scamshield/explain/attribution.py`, `POST /explain/words` | Model-agnostic black-box attribution with $R^2$ faithfulness score on the real ensemble. |
| **Offline Link / Phone / UPI / Amount Risk Checker** | **Went beyond proposal** | `src/scamshield/risk/entities.py` | Homoglyph, Levenshtein typosquatting, risky TLD, shortener, `.apk`, UPI, foreign phone checks (display-only). |
| **Twilio WhatsApp Webhook Bot (Stub)** | **Went beyond proposal** | `src/scamshield/api/whatsapp.py` | Accepts text & audio WhatsApp webhooks and replies with bilingual TwiML. |
| **Offline OptiTeach-style UI (3 themes, bundled fonts, Results dashboard)** | **Went beyond proposal** | `app/static/index.html`, `app/static/style.css`, `app/static/fonts/` | Light/Dark/Projector themes, bundled Atkinson Hyperlegible fonts, live `/metrics` results viewer. |

---

## Key Surprising Findings Flagged for the Report
1. **Missing `src/scamshield/models/` in upstream Git:** `.gitignore` had `models/` instead of `/models/`, so `src/scamshield/models/` (`baseline.py`, `train_transformer.py`, `joint.py`, `decode.py`) was never pushed to GitHub. Inference modules (`decode.py`, `joint.py`) had to be reconstructed locally to run the weights from release `models-v1`; the **training scripts themselves are not in the repository**.
2. **MuRIL over-fit template style (crucial honest finding):** On unseen template families (`test`, $n=696$), MuRIL beats TF-IDF+LR (`0.906` vs `0.872` verdict macro-F1). On independently hand-written messages (`hand_test`, $n=318$), **TF-IDF+LR dramatically outperforms MuRIL** (`0.912` vs `0.728` verdict macro-F1; `0.740` vs `0.353` category macro-F1). Because the 50/50 runtime ensemble was chosen *after* observing `hand_test`, `RESULTS.md` explicitly flags that the ensemble's `hand_test` numbers (`95.0%` pipeline flagged accuracy) are not a clean held-out estimate.
3. **Template count discrepancy in docs:** `README.md` says 48 scam families, whereas the actual template files contain **47 scam families + 34 legitimate families = 81 families**.
4. **Stack & ASR divergence from Phase-I proposal:** No React, no SQLite, no Linear SVM, no IndicBERT, and no IndicWhisper were used; instead, the team built a zero-build Vanilla JS SPA, `faster-whisper` (`small` int8), and several substantial v2 additions (live WebSocket call analysis, LIME/occlusion XAI, offline link/UPI/phone risk checker, WhatsApp TwiML webhook).
5. **Pre-existing report draft & unmeasured gaps:** `reports/PROJECT_REPORT.md` already exists in the repo (a shorter v1 draft), `reports/RESULTS.md` + `metrics_eval.json` contain complete v1 evaluation numbers, while **audio WER**, **human evaluation of explanations**, and **systematic multi-step ablation** were **not evaluated**.
