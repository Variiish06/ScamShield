# ScamShield — Presentation Outline (`ScamShield_PPT_Outline.md`)

**Format:** 19 slides for a final project defense (~10–12 minutes + 5-minute live demo).  
**Order:** Follows the Phase-I structure (Introduction → Problem → Literature Review → Objectives → Methodology → Novelty → Feasibility → Results → Conclusion → References) while integrating Proposal-vs-Delivered, Implementation, Live Demo / Screenshots, Challenges & Limitations, and Future Work.

---

## Slide 1: Title Slide
- **Bullets:**
  - ScamShield: Explainable Multilingual Detection of Code-Mixed Indian Scams
  - Team: `[Team Names]` (`[USN]`) | Guide: `[Guide Name]`
  - Department of CSE, RVCE Bengaluru — NLP Experiential Learning
  - Offline CPU-only detection across English, Hinglish, Kanglish, Hindi, and Kannada
- **Suggested Visual:** Clean title banner with ScamShield shield icon and language/verdict badges (`SCAM`, `SUSPICIOUS`, `SAFE`).
- **Speaker Notes:** Good morning/afternoon. We present ScamShield, an offline NLP decision-support system for detecting digital-arrest and financial scams in code-mixed Indian messages and call recordings. Unlike opaque spam blockers, ScamShield highlights the exact manipulative words and explains why a message is risky in English and Kannada.

## Slide 2: Introduction — The Rise of Code-Mixed & Digital-Arrest Scams
- **Bullets:**
  - Fraudsters impersonate CBI, police, customs, RBI, or TRAI to coerce payments
  - Scams rely on sequential tactics: authority, fear, urgency, secrecy, payment pressure
  - 2024 MHA/PIB data: 1,23,672 cybercrime incidents; ₹1,935.51 crore (combined reported category)
  - Karnataka 2024: ₹109 crore lost to digital-arrest scams; ₹9.45 crore recovered
- **Suggested Visual:** 4-stage digital-arrest attack chain diagram (Authority → Fear/Drugs/Aadhaar → Isolation on video call → "RBI Safe Account" transfer) + 1930 helpline callout.
- **Speaker Notes:** Digital-arrest scams and related SMS/WhatsApp frauds follow a structured psychological script rather than a single keyword. Official advisories from I4C and NCRP emphasize that digital arrest does not exist in Indian law, yet victims—especially older adults—lose life savings when pressured in English or regional code-mixed languages.

## Slide 3: Problem Definition & Significance
- **Bullets:**
  - Detect scam intent and manipulative tactics in code-mixed/transliterated text and speech
  - Handle informal romanised spelling (`nimma parcel alli drugs sikkide`, `kisi ko mat batana`)
  - Avoid false alarms on hard negatives (bank OTPs, police advisories, family chats)
  - Deliver understandable evidence offline on standard laptop CPUs without paid APIs
- **Suggested Visual:** Side-by-side comparison of a Hinglish digital-arrest scam vs. a legitimate HDFC OTP SMS sharing the word "OTP" and "police advisory".
- **Speaker Notes:** Three challenges define this problem: informal Hinglish and Kanglish transliteration, heavy vocabulary overlap with legitimate bank and police messages, and the need for clear explanations. A binary "spam" label alone is rarely persuasive when someone is under active intimidation.

## Slide 4: Literature Review — Existing Products & Official Portals
- **Bullets:**
  - Truecaller & Google Messages offer number reputation or general spam flags
  - WhatsApp provides encrypted safety prompts and user reporting, not tactic analysis
  - NCRP (1930 / `cybercrime.gov.in`) and Sanchar Saathi handle official fraud reporting
  - None combine offline code-mixed NLP, tactic spans, and bilingual EN/KN guidance
- **Suggested Visual:** Compact 6-column feature comparison matrix (Caller ID, Content Check, Reporting, Tactic Spans, Code-Mixed, Audio) from Section 3.1.
- **Speaker Notes:** Based on public product descriptions, commercial apps focus on caller reputation or coarse spam flags, while government portals like NCRP and Sanchar Saathi provide vital post-incident reporting. ScamShield complements these by acting as a pre-transaction, explainable analysis assistant.

## Slide 5: Literature Review — Research Foundations & Gaps (G1–G4)
- **Bullets:**
  - MuRIL (Khanuja et al., 2021): BERT pre-trained on 17 Indian + transliterated languages
  - IndicNLPSuite / IndicBERT (Kakwani et al., 2020): Indian-language corpora and ALBERT model
  - Vistaar, IndicSUPERB, AI4Bharat ASR: Indian speech benchmarks and IndicWhisper resources
  - Gaps G1–G4: no span-annotated code-mixed scam data, no tactic rationale, weak regional UX
- **Suggested Visual:** 4-card Research Gap summary (`G1` Code-mixed dataset, `G2` Tactic explainability, `G3` Bilingual offline UX, `G4` Actionable reporting link).
- **Speaker Notes:** MuRIL gave us strong pre-training coverage for romanised Hinglish and Kanglish. However, literature review revealed four gaps: no public span-labelled Indian scam corpus, minimal tactic-level explainability, scarce Kannada citizen guidance, and weak integration with 1930 reporting.

## Slide 6: Objectives & Scope
- **Bullets:**
  - Build a leak-free code-mixed corpus across 10 categories and 8 manipulation tactics
  - Compare TF-IDF + Logistic Regression and regex rules against a joint MuRIL model
  - Fuse model probability and tactic count into `SCAM`, `SUSPICIOUS`, and `SAFE`
  - Provide bilingual EN/KN explanations, audio transcription, and offline CPU execution
- **Suggested Visual:** Input-to-Output summary box showing 4 outputs (Verdict + Prob, Category, Tactic Spans, EN/KN Advice) and explicit Out-of-Scope boundaries.
- **Speaker Notes:** Our primary objective was an offline, CPU-runnable assistant that produces actionable triage rather than opaque scores. We explicitly excluded automated call blocking, complaint auto-filing, and privileged access to user inboxes or call logs.

## Slide 7: Dataset Design & Leak-Free Splitting
- **Bullets:**
  - 3,982 synthetic/seed messages: 3,664 from 81 template families + 318 hand-written seeds
  - 5 language variants: English, Hinglish, Kanglish, Devanagari Hindi, Kannada script
  - Inline `[[CODE|phrase]]` markup + 45% span-preserving noise (typos, SMS, caps, emojis)
  - Whole template families split into `train` (2,268), `val` (700), `test` (696); `validate.py` passes
- **Suggested Visual:** Mermaid data-split diagram + compact split/language table (`train 51 / val 15 / test 15` families, `hand_test 318`).
- **Speaker Notes:** Because no public corpus existed, we built a deterministic generator using fictional slots and inline tactic markup so every span offset is exact. Critically, whole template families were kept together in single splits so `test` evaluates unseen scam scenarios, alongside 318 unaugmented hand-written messages.

## Slide 8: System Architecture & Methodology
- **Bullets:**
  - Offline ASR (`faster-whisper` small int8) transcribes recordings and live call chunks
  - Parallel detectors: TF-IDF (char 2–5 + word 1–2) + LR, Joint MuRIL, regex lexicon
  - 50/50 ensemble probability + rules-first span merge + fusion rule
  - Offline entity risk check (`entities.py`) and bilingual EN/KN template explainer
- **Suggested Visual:** Clean end-to-end architecture Mermaid diagram (Input/ASR → Normalisation → TF-IDF + MuRIL + Rules → Ensemble & Fusion → Explanation & UI).
- **Speaker Notes:** Every message flows through three parallel detectors. Character n-grams handle noisy romanised spellings, MuRIL captures contextual semantics and BIO spans, and our negation-guarded regex lexicon prevents false flags on safety warnings like "never share your OTP."

## Slide 9: Joint MuRIL Model & Fusion Decision Flow
- **Bullets:**
  - Shared `google/muril-base-cased` encoder trained 3 CPU epochs (`bs=8`, `lr=5e-5`, `max_len=128`)
  - Three heads: `[CLS]` verdict (2), `[CLS]` hierarchical category (10), token BIO (17 tags)
  - Fusion rule (`fuse`): `SCAM` if $p \ge 0.80$ or ($p \ge 0.50$ and $h \ge 2$)
  - `SUSPICIOUS` ("Needs Review") if $p \ge 0.50$, $h \ge 2$, or ($p \ge 0.30$ and $h \ge 1$)
- **Suggested Visual:** Flowchart of the `fuse(p_scam, h)` decision tree + 3-head MuRIL diagram.
- **Speaker Notes:** The joint architecture shares one encoder across all three tasks, cutting CPU inference to ~60 ms. When model confidence is moderate (`0.30–0.79`) but multiple high-risk persuasion tactics appear, the fusion tier escalates the message to `SUSPICIOUS` rather than falsely reassuring the user.

## Slide 10: Implementation & Tech Stack
- **Bullets:**
  - Backend: FastAPI + Uvicorn + WebSockets (`/analyze/text`, `/analyze/audio`, `/ws/live`, `/explain/words`, `/whatsapp/webhook`)
  - Frontend: Zero-build offline HTML/CSS/Vanilla JS SPA with Light, Dark, and Projector themes
  - XAI & Risk: Occlusion, LIME (`160` perturbations, Ridge $R^2$), homoglyph/Levenshtein URL checker
  - Reproducibility note: `src/scamshield/models/` was omitted in git; inference loaders reconstructed locally
- **Suggested Visual:** API & UI architecture card showing the 5 SPA routes (`#/check`, `#/live`, `#/upload`, `#/how`, `#/results`) and `64.7 ms` CPU latency.
- **Speaker Notes:** We implemented a self-contained FastAPI backend and zero-dependency Vanilla JS frontend with bundled Atkinson Hyperlegible fonts so everything runs offline. Note transparently that `.gitignore` accidentally excluded `src/scamshield/models/`, so we reconstructed `joint.py` and `decode.py` for inference while training scripts remain missing from git.

## Slide 11: Proposal vs. Delivered Comparison
- **Bullets:**
  - **Delivered as planned:** MuRIL 3-head model, TF-IDF+LR, multilingual rules, EN/KN UI, family splits
  - **Diverged/omitted:** No Linear SVM, IndicBERT, React, SQLite, real consented data, or WER/human eval
  - **ASR swap:** `faster-whisper` (`small`, int8) replaced IndicWhisper for reliable offline CPU support
  - **Beyond proposal (v2):** Live WebSocket call VAD, LIME/occlusion XAI, URL/UPI risk check, WhatsApp stub
- **Suggested Visual:** Two-column "Planned vs. Delivered + Beyond Proposal" comparison table.
- **Speaker Notes:** Comparing against our Phase-I proposal, we delivered the core explainable multilingual detector and added major v2 features like live speaker-call streaming and LIME attribution. At the same time, Linear SVM, IndicBERT, React, SQLite, real consented data, and ASR WER testing were dropped or deferred.

## Slide 12: Novelty Assessment
- **Bullets:**
  - Does **not** claim "first multilingual scam detector" or "first explainable fraud classifier"
  - System novelty: unified offline CPU app with live speech, XAI, and 1930 routing
  - Methodological novelty: joint 3-head MuRIL + negation-guarded rules + `SUSPICIOUS` fusion
  - Experimental/resource novelty: 3,982-row code-mixed span corpus with family-level split discipline
- **Suggested Visual:** 4-tier novelty pyramid (System / Methodological / Experimental / Resource) with explicit "Not Claimed" callout.
- **Speaker Notes:** Following rigorous academic practice, we do not claim priority as the first multilingual or explainable detector. Our contribution lies in combining code-mixed Indian coverage, joint tactic-span supervision, honest family-level evaluation, and citizen-ready bilingual guidance offline.

## Slide 13: Quantitative Results — Verdict, Category & Ablation
- **Bullets:**
  - Unseen template families (`test`, $n=696$): MuRIL beats TF-IDF (`0.9056` vs `0.8722` verdict F1)
  - Hand-written (`hand_test`, $n=318$): **TF-IDF beats MuRIL** (`0.9118` vs `0.7282` verdict F1)
  - Runtime Ensemble + Fusion on `hand_test`: **94.97% flagged acc** (150/164 scams, 2/154 false alarms)
  - Category macro-F1 remains modest (`0.4691` on `test`, `0.5223` ensemble / `0.7403` TF-IDF on `hand_test`)
- **Suggested Visual:** Ablation & model comparison table (`metrics_eval.json`) + `reports/figures/cm_verdict_ensemble_hand_test.png`.
- **Speaker Notes:** Our most important empirical finding is an inversion between synthetic templates and hand-written messages: MuRIL excelled on unseen template families, but over-fitted template style in 3 CPU epochs and missed 82 of 164 hand-written scams alone. Averaging with character-ngram TF-IDF and applying the fusion rule recovered flagged accuracy to 94.97%, though this ensemble was selected after seeing `hand_test`.

## Slide 14: Quantitative Results — Tactic Spans, Languages & Latency
- **Bullets:**
  - Partial-overlap span F1 (`hand_test`): Hybrid `0.7352`, Rules `0.7334`, MuRIL `0.5083`
  - Exact-match span F1 is `0.2389–0.3613` (clause-level gold spans vs. shorter rule cues)
  - `hand_test` flagged accuracy by language: English `96.2%`, Hinglish `96.3%`, Kanglish `93.1%`, Kannada `88.2%`
  - CPU latency: TF-IDF `2.9 ms`, MuRIL `60.0 ms`, full ensemble pipeline `64.7 ms`
- **Suggested Visual:** Language breakdown chart (`reports/figures/lang_breakdown_hand_test.png`) + CPU latency mini-table.
- **Speaker Notes:** Rule-first hybrid merging gives 0.735 partial span F1 on hand-written text, though rules share authorship with the test set. Per-language results highlight how fusion compensates when MuRIL's raw probability drops on Hinglish (`0.635` model F1 vs. `96.3%` flagged) and Kannada script (`88.2%` flagged).

## Slide 15: Error Analysis & Key Takeaways
- **Bullets:**
  - Paraphrase gaps (`"Supreme Court notice"`) lowered MuRIL $P(\text{scam})$; fusion rescued to `SUSPICIOUS`
  - Threat-only first-contact messages without payment/link/secrecy were missed (`SAFE`)
  - Brand priors (`BESCOM`, `customs duty`) and courier-vs-digital-arrest overlap caused category errors
  - ALL-CAPS noise distorted cased MuRIL tokens (1 legitimate family chat flagged `SUSPICIOUS`)
- **Suggested Visual:** 4-row representative error table from `reports/RESULTS.md` + `reports/figures/cm_category_ensemble_hand_test.png`.
- **Speaker Notes:** Inspecting 15 error cases in `metrics_eval.json` revealed clear failure modes: threat-only first contacts lacking explicit payment cues, legitimate brand priors like BESCOM pulling probabilities down, and scenario overlap between courier customs and digital arrest.

## Slide 16: Live Demo Plan & UI Screenshots
- **Bullets:**
  - Screenshot 1 (`#/check`): Hinglish digital-arrest scam with highlighted tactics & EN/KN tabs
  - Screenshot 2 (`#/check`): Hard-negative HDFC OTP & Bengaluru Police advisory marked `SAFE`
  - Screenshot 3 (`#/check`): LIME/Occlusion word weights & `sbi-yono-pan.cc/update` high-risk badge
  - Screenshot 4 (`#/live` & `#/results`): Live sample call replay & confusion-matrix dashboard
- **Suggested Visual:** Live browser demo at `http://localhost:8000` (with pre-captured fallback screenshots `[Screenshot Placeholder]`).
- **Speaker Notes:** For our live demonstration, we will test a Hinglish digital-arrest script, toggle the Kannada explanation tab, show how our negation guard keeps a legitimate OTP SMS safe, and run a sample call replay on the Live Call page showing the verdict evolve sentence by sentence.

## Slide 17: Challenges, Limitations & Feasibility
- **Bullets:**
  - Synthetic & AI-assisted templates limit lexical diversity; single-author bias on `hand_test` rules
  - MuRIL 3-epoch CPU training over-fitted template style; ensemble selected post-hoc on `hand_test`
  - Missing upstream `src/scamshield/models/` training scripts due to `.gitignore` (`models/`)
  - Unmeasured items: audio ASR WER, human explanation evaluation, global `audio_enabled: false`
- **Suggested Visual:** Risk & Limitation matrix highlighting Empirical Gaps vs. Reproducibility Action Items.
- **Speaker Notes:** We want to be completely transparent about limitations: the corpus is synthetic, category macro-F1 is weak on unseen scenarios, ASR WER and human evaluations were not conducted, and the training scripts must be restored to git after fixing `.gitignore`.

## Slide 18: Conclusion & Future Work
- **Bullets:**
  - Offline CPU hybrid pipeline works end-to-end in `64.7 ms` with bilingual EN/KN guidance
  - Hybrid character n-grams + rules + transformer outperform standalone CPU-trained MuRIL
  - Next: restore training scripts, collect consented real messages with two-reviewer IAA
  - Next: GPU fine-tuning, IndicBERT/SVM benchmarks, IndicWhisper WER evaluation, user study
- **Suggested Visual:** Roadmap arrow diagram (Phase-II Delivered → Real Consented Data → GPU Retraining & IndicWhisper WER → Citizen Field Study).
- **Speaker Notes:** ScamShield proves that explainable, code-mixed scam triage is feasible offline on a laptop CPU, and that honest evaluation against independently written text is essential. Future work focuses on consented real data, IndicWhisper WER benchmarking, and native-speaker usability testing.

## Slide 19: References & Thank You
- **Bullets:**
  - Government & Cybercrime Sources: PIB/MHA (2024), I4C Advisory (2025), NCRP (`1930`), *The News Minute* (2024)
  - NLP & Speech Literature: MuRIL (2021), IndicNLPSuite (2020), Vistaar (2023), IndicSUPERB (2023), AI4Bharat
  - Product Context: Truecaller, Google Messages, WhatsApp, Sanchar Saathi (public descriptions)
  - Questions? — *"Digital arrest does not exist in Indian law. Report at 1930 or cybercrime.gov.in."*
- **Suggested Visual:** Numbered reference list + official `1930` / `cybercrime.gov.in` footer banner.
- **Speaker Notes:** Thank you for your time. Our citations combine official Indian cybercrime advisories, Indic NLP/ASR research, and public product descriptions, and we welcome your questions.

---

## Screenshots Checklist (Capture from `http://localhost:8000` in Light or Projector Theme)
1. **`shot_01_scam_check.png`**: `#/check` with *"Digital arrest (Hinglish)"* selected — showing `Scam (95%)`, `Digital arrest scam`, highlighted spans with margin notes, and English explanation.
2. **`shot_02_kannada_tab.png`**: `#/check` with the **ಕನ್ನಡ** explanation tab active and `1930 / cybercrime.gov.in` visible.
3. **`shot_03_hard_negative_otp.png`**: `#/check` with *"Legit: bank OTP (tricky)"* — showing `Looks safe (1%)` and `No strong scam tactics were found`.
4. **`shot_04_entity_risk_xai.png`**: `#/check` with *"KYC expiry link (English)"* — showing `sbi-yono-pan.cc/update` flagged `High risk`, plus LIME/Occlusion word-importance bars.
5. **`shot_05_live_call.png`**: `#/live` during/after replaying `scam_digital_arrest_en.wav` *(requires `faster-whisper` installed)*.
6. **`shot_06_results_dashboard.png`**: `#/results` showing the live `/metrics` tables and embedded confusion matrices.

## 5-Minute Live Demo Plan (Adapted from `reports/DEMO_SCRIPT.md`)
1. **0:00–0:40 (Hook):** Explain digital-arrest tactics and why code-mixing + bilingual evidence matters.
2. **0:40–1:40 (`#/check` Scam + Kannada):** Select *"Digital arrest (Hinglish)"*, show highlighted spans (`officer Ajay Singh`, `money laundering`, `phone mat kijiye`, `RBI safe account`), switch to **ಕನ್ನಡ** tab.
3. **1:40–2:30 (`#/check` Hard Negatives):** Run *"Legit: bank OTP (tricky)"* and *"Legit: police advisory (tricky)"* to demonstrate negation guarding and `official` tags on `1930` / `cybercrime.gov.in`.
4. **2:30–3:30 (`#/check` Fusion + XAI):** Run *"Electricity disconnection (Kannada)"* (`SUSPICIOUS` via fusion despite `24%` model score), then click **Explain with occlusion** (~3 s) on *"KYC expiry link (English)"* alongside the `High risk` URL table.
5. **3:30–4:30 (`#/live` or `#/upload`):** Play `scam_digital_arrest_en.wav` *(note: install `faster-whisper==1.2.1` + `av==15.1.0` first so `audio_enabled` is `true`)*.
6. **4:30–5:00 (`#/results`):** Open Results view, point out MuRIL vs. TF-IDF honesty takeaway and `95.0%` flagged accuracy.
