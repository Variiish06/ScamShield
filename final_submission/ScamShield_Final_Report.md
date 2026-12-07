# ScamShield: Explainable Multilingual Detection of Code-Mixed Indian Scams

**Final Project Report — Natural Language Processing Experiential Learning**

| Field | Details |
|---|---|
| **Project Title** | ScamShield: Explainable Multilingual Detection of Code-Mixed Indian Scams |
| **Team Members** | [Team Names], [USN] |
| **Project Guide** | [Guide Name] |
| **Department & Institution** | Department of Computer Science and Engineering, RVCE Bengaluru |
| **Academic Phase** | Phase-I Proposal (25 November 2026) → Final Implementation & Evaluation (December 2026) |

---

## Abstract

"Digital arrest" scams—in which fraudsters impersonate Central Bureau of Investigation (CBI), police, customs, narcotics, or Reserve Bank of India (RBI) officials, isolate victims on prolonged video calls, and coerce payments into purported "safe" accounts—alongside code-mixed SMS and WhatsApp frauds (fake KYC alerts, utility disconnection notices, task-based job offers, investment schemes, prize lotteries, and sextortion) cause substantial financial harm in India. Existing consumer tools offer caller reputation or binary spam filtering but rarely provide tactic-level explanations across code-mixed Hinglish, Kanglish, Devanagari, and Kannada-script messages.

This report presents the design, implementation, and evaluation of **ScamShield**, an offline, CPU-executable decision-support system for detecting and explaining code-mixed Indian scam messages and audio transcripts. Because no public span-annotated dataset existed for these scenarios, a deterministic synthetic corpus of 3,982 messages was constructed: 3,664 template-generated examples across 81 scenario families (47 scam, 34 legitimate hard-negative) split at the family level into `train` (2,268), `val` (700), and `test` (696), plus an unaugmented held-out set of 318 hand-written messages (`hand_test`). A TF-IDF + Logistic Regression baseline was compared against a jointly fine-tuned `google/muril-base-cased` transformer with verdict, 10-class category, and 17-tag BIO tactic heads, paired with a multilingual regex lexicon and a transparent fusion rule. On unseen template families (`test`), MuRIL outperformed TF-IDF+LR on verdict macro-F1 (0.9056 vs. 0.8722) and hierarchical category macro-F1 (0.4691 ensemble vs. 0.3517 TF-IDF). However, on independently hand-written messages (`hand_test`), TF-IDF+LR substantially outperformed MuRIL (0.9118 vs. 0.7282 verdict macro-F1; 0.7403 vs. 0.3530 category macro-F1), revealing style over-fitting from three CPU epochs of transformer training. Combining a 50/50 MuRIL+TF-IDF ensemble with the rule-based fusion tier achieved 94.97% flagged accuracy on `hand_test` (150/164 scams flagged; 2/154 legitimate false alarms) at 64.7 ms mean CPU latency, with hybrid tactic-span partial F1 of 0.7352. Beyond the Phase-I proposal, the delivered system includes `faster-whisper` audio and WebSocket live-call analysis, occlusion/LIME word attribution, offline URL/phone/UPI risk scoring, and a bilingual English/Kannada FastAPI web application.

---

## Table of Contents

1. [Title Page Block](#scamshield-explainable-multilingual-detection-of-code-mixed-indian-scams)
2. [Abstract](#abstract)
3. [Introduction](#1-introduction)
4. [Problem Definition](#2-problem-definition)
5. [Literature Review](#3-literature-review)
6. [Objectives](#4-objectives)
7. [System Design and Methodology](#5-system-design-and-methodology)
8. [Implementation Details](#6-implementation-details)
9. [Deviations from Phase-I Proposal](#7-deviations-from-phase-i-proposal)
10. [Features Delivered Beyond the Proposal](#8-features-delivered-beyond-the-proposal)
11. [Experimental Setup and Evaluation Plan](#9-experimental-setup-and-evaluation-plan)
12. [Results and Analysis](#10-results-and-analysis)
13. [Novelty Assessment](#11-novelty-assessment)
14. [Feasibility, Risks, and Mitigation](#12-feasibility-risks-and-mitigation)
15. [Ethical, Privacy, and Safety Considerations](#13-ethical-privacy-and-safety-considerations)
16. [Limitations](#14-limitations)
17. [Conclusion and Future Work](#15-conclusion-and-future-work)
18. [References](#16-references)
19. [Appendices](#17-appendices)

---

## 1. Introduction

Social-engineering fraud targeting Indian mobile and messaging users has increasingly shifted from generic English spam toward multi-stage, psychologically coercive scripts delivered in code-mixed Indian languages. Among the most severe recent threats is the "digital arrest" scam, in which callers impersonating officers from the Central Bureau of Investigation (CBI), Narcotics Control Bureau (NCB), Enforcement Directorate (ED), Mumbai or Delhi Police, Customs, or the Telecom Regulatory Authority of India (TRAI) claim that a victim's parcel contained illicit drugs or that their Aadhaar or bank account is linked to money laundering [2]. Victims are instructed to remain on an active video call, forbidden from contacting family members, and pressured to transfer savings to an alleged "RBI safe account" or "verification account" [2]. Related financial frauds follow parallel coercive patterns through SMS and WhatsApp: fraudulent KYC-expiry warnings, imminent electricity or FASTag disconnection alerts, Telegram-based "like-and-earn" task scams, fake stock-tip groups, lottery/KBC prize claims, and sextortion threats.

The central linguistic insight behind **ScamShield** is that manipulative fraud messages do not rely on a single isolated keyword; rather, they combine a **sequence of persuasion tactics**—such as authority impersonation, legal fear, artificial urgency, isolation and secrecy, credential solicitation, suspicious links or remote-access applications, implausible rewards, and direct payment pressure—often distributed across multiple sentences and scripts. A legitimate bank OTP alert mentions an amount, a brand name, and the word "OTP" alongside safety advice ("Do not share this OTP with anyone"), and a genuine police awareness advisory explicitly mentions "digital arrest" and "video call" while warning citizens not to pay. Distinguishing such hard negatives from true fraud requires modelling both overall scam risk and the specific manipulative spans present in context.

The scale of the problem in India underscores the need for accessible citizen-facing decision support. Parliamentary information released through the Press Information Bureau (PIB) and Ministry of Home Affairs reported 1,23,672 incidents and ₹1,935.51 crore in losses in 2024 for digital-arrest and related cybercrime categories—explicitly noting that this figure represents a combined reported category rather than digital-arrest incidents alone [1]. At the state level, *The News Minute* (13 December 2024) reported that Karnataka residents lost ₹109 crore to digital-arrest scams in 2024 with only ₹9.45 crore recovered, including 480 of 641 Karnataka digital-arrest cases in Bengaluru accounting for approximately ₹42.4 crore [5]. Official government advisories from the Indian Cyber Crime Coordination Centre (I4C) and the National Cyber Crime Reporting Portal (NCRP) reiterate that "digital arrest" has no legal standing in Indian law and instruct citizens to report suspected fraud immediately via helpline **1930** or **cybercrime.gov.in** [2, 3, 4].

ScamShield was built as an offline, laptop-CPU-capable NLP assistant that analyses suspicious SMS/WhatsApp text or call audio in English, Hindi (Devanagari and romanised Hinglish), and Kannada (Kannada script and romanised Kanglish). Rather than issuing an opaque binary label, it outputs a three-tier triage verdict (`SCAM`, `SUSPICIOUS`, or `SAFE`), a ten-class scam category, highlighted character spans for eight manipulation tactics, offline risk annotations for embedded links/phones/UPI IDs, optional word-importance attribution, and plain-language English and Kannada guidance that unconditionally links citizens to official reporting channels [3, 4].

---

## 2. Problem Definition

### 2.1 Problem Statement
How can a multilingual NLP system reliably identify scam intent and manipulative tactics in Indian-language, code-mixed, and transliterated text or speech while presenting understandable, verifiable evidence to the user under offline CPU constraints?

### 2.2 Operational Context
1. **Code-Mixing and Unstandardised Transliteration:** Indian messaging traffic routinely blends English technical and banking terms (`Aadhaar`, `KYC`, `video call`, `safe account`) with Hindi or Kannada grammar written in the Latin alphabet (`"nimma parcel alli drugs sikkide"`, `"aapka Aadhaar case me hai"`), alongside native Devanagari (`सीबीआई`, `ओटीपी`) and Kannada (`ಸಿಬಿಐ`, `ಪಾವತಿಸಿ`) scripts. Spelling varies informally (`nahi`/`nhi`/`nai`, `karo`/`kro`, `maadi`/`madi`).
2. **Vocabulary Overlap with Hard Negatives:** Genuine transactional SMS messages (bank OTPs, courier tracking, BESCOM electricity reminders), personal family chats mentioning police verification, and official cybercrime advisories share high-salience vocabulary with scams.
3. **Need for Actionable Explainability:** Especially for elderly or less digitally experienced users, a bare "Spam" banner without highlighting *why* the message is dangerous (or what official steps to take) fails to build trust or counter live psychological pressure.

### 2.3 Significance
An explainable, multilingual, offline-capable system bridges the gap between network-level spam filtering and citizen comprehension. By grounding predictions in explicit tactic spans, offline link/UPI/phone verification, and bilingual English/Kannada guidance anchored to NCRP and helpline 1930 [3, 4], ScamShield functions as an educational and triage support layer without requiring cloud APIs or invasive access to personal inboxes.

---

## 3. Literature Review

### 3.1 Existing Citizen-Facing Products and Official Portals
Several commercial applications and government platforms address spam communication and cyber-fraud reporting in India. Table 1 summarises five prominent systems based strictly on their public product descriptions (not independent empirical benchmarks) [11–14].

**Table 1: Overview of Existing Products and Official Portals (Based on Public Descriptions)**

| System | Primary Role | Mechanism Described Publicly | Relevance & Gap for Code-Mixed Scam Triage |
|---|---|---|---|
| **Truecaller** [11] | Caller ID and spam/scam call & SMS blocking | Crowd-sourced number reputation, caller-ID lookup, and SMS filtering | Strong for known spam numbers; limited tactic-level rationale on novel numbers or transcribed call pressure scripts. |
| **Google Messages** [12] | Default Android SMS/RCS client with spam protection | On-device / automated spam detection and suspicious link warnings | Provides message-level spam warnings, but does not break down Indian scam categories or bilingual persuasion tactics. |
| **WhatsApp** [13] | Encrypted messaging platform with safety controls | User block/report tools, unknown-sender context cards, and automated anti-spam heuristics | End-to-end encryption limits third-party message scanning; offers user reporting rather than fine-grained explainable tactic analysis. |
| **NCRP / Helpline 1930** [3, 4] | Official Government of India cybercrime reporting portal and financial fraud helpline | Citizen portal (`cybercrime.gov.in`) and emergency call helpline `1930` for freezing fraudulent transactions | Essential post-incident / reporting infrastructure, not a pre-transaction message/call analyser. |
| **Sanchar Saathi (Chakshu)** [14] | DoT citizen portal for telecom and fraud communication reporting | Allows citizens to report suspected fraud calls, SMS, and WhatsApp communications | Valuable official reporting channel (`14422` / portal), rather than an interactive multilingual NLP explainer. |

**Table 2: Feature Comparison Matrix (Public Product Descriptions, Not Benchmarked)**

| System | Caller ID / Reputation | Message Content Check | Official Reporting | Tactic Span Explanation | Code-Mixed EN/HI/KN Focus | Audio / Call Speech Check |
|---|---|---|---|---|---|---|
| **Truecaller** [11] | Yes | Partial (SMS filter) | Community flags | No | Partial | No (number-based) |
| **Google Messages** [12] | No | Yes (spam warning) | In-app report | No | General | No |
| **WhatsApp** [13] | Sender context | Partial (safety prompts) | In-app report | No | General | No |
| **NCRP / 1930** [3, 4] | No | No | **Yes (Official)** | No | Advisory portal | No |
| **Sanchar Saathi** [14] | Telecom checks | User-submitted reports | **Yes (Official)** | No | Portal | No |
| **ScamShield (Delivered)** | Offline phone/URL risk check | **Yes (Ensemble + Fusion)** | Directs to 1930 / NCRP | **Yes (8 tactics + XAI)** | **Yes (EN/HI/KN + Romanised)** | **Yes (Upload + Live WS via Whisper)** |

### 3.2 Research Foundations in Multilingual NLP and Indic Speech
ScamShield draws on five foundational Indian-language NLP and ASR research efforts, summarised in Table 3 with their alignment and remaining gaps relative to the project.

**Table 3: Foundational Research Alignment and Gaps**

| Reference | Summary | Match with ScamShield | Remaining Gap |
|---|---|---|---|
| **MuRIL** (Khanuja et al., 2021) [6] | Multilingual BERT pre-trained on 17 Indian languages using both monolingual and transliterated/parallel corpora (`google/muril-base-cased`). | Selected as ScamShield's primary transformer encoder (`models/transformer/`) precisely because pre-training covers romanised Hinglish/Kanglish alongside Devanagari and Kannada scripts. | Standard pre-training does not include Indian cyber-fraud taxonomy or span annotations; short CPU fine-tuning on synthetic templates over-fitted template style. |
| **IndicNLPSuite / IndicBERT** (Kakwani et al., 2020) [7] | Compact ALBERT-based multilingual model (`IndicBERT`) and corpora across major Indian languages. | Identified in the Phase-I proposal and `README.md` as a secondary/fallback encoder candidate for low-resource Indian-script efficiency. | Not fine-tuned in final implementation due to CPU training budget; `IndicBERT` primarily targets native scripts rather than romanised code-mixing. |
| **Vistaar** (Bhogale et al., 2023) [8] | Diverse ASR benchmark and training framework spanning multiple Indian languages and domains. | Informed the Phase-I evaluation plan for measuring multilingual speech recognition robustness across Indian accents and code-switching. | ScamShield's audio pathway used `faster-whisper` without a curated multi-accent Indian scam speech benchmark, leaving ASR WER unmeasured. |
| **IndicSUPERB** (Javed et al., 2023) [9] | Speech processing benchmark covering ASR, keyword spotting, and speech tasks across Indian languages. | Relevant reference for speech-based fraud cue detection and multilingual spoken-language understanding. | No scam-domain spoken corpus exists in IndicSUPERB; live speech evaluation in ScamShield remained qualitative/demo-based. |
| **AI4Bharat ASR / IndicWhisper** [10] | Open-source Indian-language ASR models fine-tuned for Indic phonology and code-switching. | Proposed in Phase-I as the target ASR backend for Hindi and Kannada voice notes. | Replaced in implementation by `faster-whisper` (`small`, int8) for straightforward cross-platform offline CPU installation; IndicWhisper was not integrated. |

### 3.3 Research Gaps (G1–G4)
From the product and literature review, four gaps motivated ScamShield:
- **G1 (Code-Mixed & Romanised Fraud Data Scarcity):** No public, span-annotated dataset existed covering digital-arrest and Indian financial scams across Hinglish, Kanglish, Devanagari, Kannada script, and English alongside hard-negative legitimate messages.
- **G2 (Lack of Tactic-Level Explainability):** Standard spam classifiers output a scalar probability or binary flag without highlighting which phrases exert authority, urgency, secrecy, fear, or payment pressure.
- **G3 (Under-Serving Regional Users Offline):** Many citizens—especially older adults in Karnataka and pan-Indian regions—need local-language (Kannada and English) explanations and deterministic safety guidance running offline without cloud dependencies.
- **G4 (Disconnection Between Text/Audio Analysis and Official Action):** Citizen tools rarely pair automated suspicion triage with offline URL/UPI/number verification and immediate routing to official channels (1930, `cybercrime.gov.in`) [3, 4].

---

## 4. Objectives

### 4.1 Main Objective
To build and evaluate an offline, explainable multilingual NLP assistant capable of triaging suspicious messages and spoken transcripts in English, Hindi, Kannada, and romanised code-mixed text (`SCAM`, `SUSPICIOUS`, `SAFE`), predicting the scam category, highlighting manipulation tactics, and presenting safe next steps in English and Kannada.

### 4.2 Specific Objectives (Planned vs. Achieved)
1. **Taxonomy & Dataset Construction:** Define a realistic taxonomy of Indian scam categories and manipulation tactics; build a leak-free, group-split dataset (`3,982` total examples built synthetically + hand-written seeds, exceeding the planned 1,500–2,000 size, though without real consented data or two-reviewer annotation).
2. **Baseline Modelling:** Implement classical TF-IDF + Logistic Regression and multilingual regex tactic baselines with negation guards (achieved; Linear SVM was omitted).
3. **Joint Multi-Task Transformer:** Fine-tune MuRIL (`google/muril-base-cased`) jointly on verdict, category, and BIO tactic-span heads (`IndicBERT` was omitted).
4. **Explainable User Interface & Safety Guidance:** Deliver an accessible offline UI displaying calibrated risk, tactic highlights, bilingual EN/KN explanations, and 1930/NCRP guidance (achieved, plus occlusion/LIME and entity risk checking).
5. **Audio / ASR Extension & Evaluation:** Support call recordings via offline ASR and evaluate performance across languages, scripts, and error cases (implemented via `faster-whisper` + live WebSocket calls; formal ASR WER and human explanation evaluation remain incomplete).

### 4.3 Out of Scope (Phase-I Boundaries)
As defined in the Phase-I proposal, ScamShield explicitly excluded: automatic call/SMS blocking, automated complaint filing, privileged access to user SMS inboxes/call logs/contacts, and legal adjudication of senders. While the Phase-I proposal also placed *real-time carrier/network call interception* out of scope, the v2 implementation added an **opt-in speaker-microphone live-call WebSocket mode** (`#/live`) as an assistive local-device extension that processes only audio explicitly streamed by the user in the browser.

---

## 5. System Design and Methodology

### 5.1 Overall Workflow and Architecture
ScamShield follows a modular, offline CPU pipeline implemented in `src/scamshield/pipeline.py` and exposed through FastAPI (`src/scamshield/api/app.py`). Input arrives either as pasted text, an uploaded audio file, a Twilio WhatsApp webhook payload, or microphone PCM chunks over a WebSocket. Audio inputs are transcribed locally by `faster-whisper` before entering the shared text pipeline.

```mermaid
flowchart LR
    I["Input: Text / Audio / Live Mic / WhatsApp"] --> ASR["Optional ASR: faster-whisper small int8"]
    ASR --> NORM["Normalisation: strip, empty/emoji guard, max 2000 chars"]
    I --> NORM
    NORM --> TF["TF-IDF (char 2-5 + word 1-2) + LogReg"]
    NORM --> MU["Joint MuRIL Encoder + 3 Heads"]
    NORM --> RL["Multilingual Regex Tactic Lexicon + Negation Guard"]
    TF --> ENS["50/50 Probability Ensemble"]
    MU --> ENS
    MU --> MRG["Rules-First Span Merge"]
    RL --> MRG
    ENS --> FUS["Fusion Rule (p_scam + high-risk tactic count h)"]
    MRG --> FUS
    NORM --> ENT["Offline Entity Risk Check (URL / Phone / UPI / Amount)"]
    FUS --> CAT["Hierarchical Category Decoder"]
    CAT --> EXP["Bilingual Template Explainer (EN + KN) + 1930 Advice"]
    ENS --> XAI["On-Demand XAI: Occlusion / LIME"]
    EXP --> UI["Offline SPA UI & FastAPI JSON / TwiML"]
    ENT --> UI
    XAI --> UI
```
*Figure 1: End-to-end ScamShield runtime architecture combining TF-IDF+LR, joint MuRIL, regex tactic rules, fusion triage, offline entity checks, and bilingual explanation.*

### 5.2 Data Collection, Taxonomy, and Split Design
Because no public span-labelled dataset existed for code-mixed Indian digital-arrest and financial scams (`data/DATASET_CARD.md`), the team constructed a deterministic corpus (`seed=42`) using `src/scamshield/data/build_dataset.py`:
- **Ten Scam/Legitimate Categories (`schema.py`):** `digital_arrest`, `kyc_bank_fraud`, `utility_disconnection`, `job_task_scam`, `investment_trading`, `lottery_prize`, `sextortion_blackmail`, `courier_customs`, `other_scam`, and `legitimate`.
- **Eight Manipulation Tactics (`schema.py`):** `AUTHORITY_IMPERSONATION` (`A`), `URGENCY_THREAT` (`U`), `ISOLATION_SECRECY` (`I`), `PAYMENT_DEMAND` (`P`), `PERSONAL_INFO_REQUEST` (`K`), `SUSPICIOUS_LINK_OR_APP` (`L`), `TOO_GOOD_TO_BE_TRUE` (`G`), and `FEAR_LEGAL_CONSEQUENCE` (`F`).
- **Template Families and Inline Markup:** Template files (`templates_scam_1.txt`, `templates_scam_2.txt`, `templates_legit.txt`) contain **81 scenario families**—**47 scam families** and **34 legitimate hard-negative families** (note: `README.md` states 48 scam families, whereas parsing the template files yields 47 scam families). Each scenario is authored in 2–5 language variants (`english`, `hinglish`, `kanglish`, `hindi_devanagari`, `kannada_script`). Manipulative phrases are tagged inline as `[[CODE|phrase]]`, allowing `parse_markup()` and `segments_to_example()` to strip markup and compute exact character offsets automatically.
- **Slot Filling and Span-Preserving Noise:** `slots.py` populates fictional Indian names, agencies, courier brands, banks, Indian-grouped ₹ amounts, case IDs, look-alike URLs, UPI handles, and phone numbers. With probability `0.45`, `noise.py` injects character typos, SMS abbreviations (`pls`, `kro`, `madi`, `nhi`), punctuation stripping, ALL-CAPS/lowercase casing, and emojis per segment so character offsets stay exact.
- **Family-Level Splits and Hand-Written Seed Set:** Whole template families are assigned exclusively to `train` (51 families, 2,268 examples), `val` (15 families, 700 examples), or `test` (15 families, 696 examples) via `assign_splits()`. Because categories have only 4–10 scam families and at least one family per category goes to `val` and `test`, the realized split ratio is approximately 57% / 18% / 18% rather than 70/15/15. Independently, 318 unaugmented messages (`164` scam in `seeds_scam.txt`, `154` legitimate in `seeds_legit.txt`) form `hand_test`. `validate.py` verifies 0 span mismatches, 0 duplicate IDs, and 0 family or text leakage across splits.

```mermaid
flowchart TD
    TPL["81 Template Families (47 scam, 34 legit)"] --> SPL["Stratified Family-Level Split (assign_splits)"]
    SPL --> TR["train: 51 families -> 2,268 msgs (52/scam, 36/legit + 45% noise)"]
    SPL --> VA["val: 15 families -> 700 msgs"]
    SPL --> TE["test: 15 families -> 696 msgs (unseen scenarios)"]
    SDS["318 Hand-Written Seeds (164 scam, 154 legit, no noise/slots)"] --> HT["hand_test: 318 msgs"]
    TR --> VALD["validate.py: 0 span errors, 0 family leakage, 0 duplicate texts"]
    VA --> VALD
    TE --> VALD
    HT --> VALD
```
*Figure 2: Data generation, noise injection, and leak-free family-level splitting workflow (`build_dataset.py`, `validate.py`).*

### 5.3 Preprocessing, Normalisation, and Entity Risk Analysis
1. **Input Guard (`pipeline.py`):** Incoming text is stripped and truncated at `MAX_CHARS = 2000` (recording a user-visible note). Empty strings or inputs lacking word characters (`\w`, e.g., emoji-only strings) bypass classification and return `SAFE` (`0.0`) with an explanatory note and mandatory safety advice.
2. **Fictional Identifiers vs. Runtime Masking:** Rather than anonymising real user logs (none exist in training), dataset generation uses synthetic fictional slots (`slots.py`).
3. **Offline Entity Risk Checker (`src/scamshield/risk/entities.py`):** Without making network requests, regexes extract URLs, UPI IDs (35 Indian handles such as `@ybl`, `@oksbi`, `@okaxis`), emails, ₹/Rs/INR amounts, and phone numbers (ignoring `< 8` digits to avoid flagging OTPs). URLs are tested against 42 `OFFICIAL_DOMAINS`, 14 `SHORTENERS`, 26 `RISKY_TLDS`, raw IPv4 patterns, `.apk` downloads, homoglyph-decoded brand impersonation (`0→o, 1→l, 3→e, 4→a, 5→s, 7→t, 8→b, rn→m`), and Levenshtein distance $\le 2$ typosquatting. Official helplines (`1930`, `112`, `100`, `14422`, `1800111109`) are tagged `official`. Entity checks are strictly display-only so they do not alter the evaluated classifier metrics (`DECISIONS.md` #23).

### 5.4 Models, Tagging, and Fusion Rule ("Needs Review" Path)
- **TF-IDF + Logistic Regression (`models/baseline.joblib`):** Two separate scikit-learn pipelines (`verdict` and `category`) combine `char_wb` 2–5-grams (`min_df=2`, `sublinear_tf=True`) and word 1–2-grams (`sublinear_tf=True`) via `FeatureUnion`, followed by `LogisticRegression(C=5.0, class_weight='balanced', max_iter=3000)`. Character n-grams specifically handle unstandardised Hinglish/Kanglish spelling variants.
- **Joint MuRIL Transformer (`models/transformer/`):** `google/muril-base-cased` (12 layers, 768 hidden size, 197,285 vocab) feeds three linear heads: `verdict_head` ($768 \to 2$) and `category_head` ($768 \to 10$) on the `[CLS]` token (`last_hidden_state[:, 0, :]`), plus `token_head` ($768 \to 17$) across sequence tokens for BIO tactic tagging (`O` plus `B-`/`I-` for 8 tactics). At inference (`src/scamshield/models/decode.py`), `decode_bio_word_spans()` assigns each whitespace word the tag of its first sub-word and discards spans shorter than 3 characters (`DECISIONS.md` #16), while `hierarchical_category()` selects `legitimate` when safe and otherwise picks the highest-probability scam category (`DECISIONS.md` #6).
- **Rule Lexicon (`src/scamshield/tactics/rules.py`):** Multilingual case-insensitive Unicode regexes for all 8 tactics, extended to word boundaries, resolved greedily by longest span, and guarded by a $\pm 40$-character negation window for `PAYMENT_DEMAND`, `PERSONAL_INFO_REQUEST`, and `SUSPICIOUS_LINK_OR_APP` so `"Do not share this OTP"` is not flagged.
- **Ensemble & Fusion Rule (`fuse` in `pipeline.py`):** Let $p = \frac{1}{2}P_{\text{MuRIL}}(\text{scam}) + \frac{1}{2}P_{\text{TF-IDF}}(\text{scam})$ and let $h$ be the number of distinct *high-risk* tactics (the 7 tactics excluding `AUTHORITY_IMPERSONATION`, which appears legitimately in advisories and OTPs). The decision tree routes weak-evidence cases to `SUSPICIOUS` ("Needs Review") rather than forcing a brittle binary cut:

```mermaid
flowchart TD
    IN["p = 0.5*P_MuRIL + 0.5*P_TFIDF; h = distinct high-risk tactics"] --> C1{"p >= 0.80 OR (p >= 0.50 AND h >= 2)?"}
    C1 -- Yes --> S1["Verdict: SCAM (Show tactic spans + urgent advice)"]
    C1 -- No --> C2{"p >= 0.50 OR h >= 2 OR (p >= 0.30 AND h >= 1)?"}
    C2 -- Yes --> S2["Verdict: SUSPICIOUS / Needs Review (Show spans + verify-independently advice)"]
    C2 -- No --> S3["Verdict: SAFE (Clear spans; add note if high-risk cue existed)"]
```
*Figure 3: Fusion decision rule (`src/scamshield/pipeline.py`) showing how weak or conflicting model/lexicon evidence is routed to `SUSPICIOUS` ("Needs Review").*

### 5.5 Explanation and Safety Guidance Design
1. **Deterministic Bilingual Explainer (`src/scamshield/explain/generator.py`):** Generates 2–4 templated sentences in English and Kannada without any generative LLM (eliminating hallucinated legal/financial advice). Wording scales by certainty (`"very likely"` when $p \ge 0.80$ vs. `"shows several scam warning signs"` when fusion escalates moderate probabilities), names up to three prioritised tactics (`TACTIC_ORDER`), adds a category-specific safety tip, and unconditionally appends the statutory warning (`1930` / `cybercrime.gov.in`).
2. **Post-Hoc Word Importance (`src/scamshield/explain/attribution.py`):** Provides on-demand black-box explanations over the actual ensemble probability (`p_scam_batch`) using whitespace-tokenised units (capped at 60 units): fast leave-one-out **Occlusion** and 160-sample **LIME** (`kernel_width=0.25`, `Ridge(alpha=1.0)` with faithfulness $R^2$).

---

## 6. Implementation Details

### 6.1 Core Code Components
The codebase is organised under `src/scamshield/`:
- **Pipeline Orchestrator (`src/scamshield/pipeline.py`):** `ScamShield.__init__` supports `SCAMSHIELD_BACKEND=auto|ensemble|transformer|baseline`, defaulting to `ensemble` when both `models/baseline.joblib` and `models/transformer/meta.json` exist. `merge_spans()` prioritises rule spans and fills non-overlapping gaps with MuRIL BIO spans (`DECISIONS.md` #19).
- **Reconstructed Model Loaders (`src/scamshield/models/joint.py`, `decode.py`):** Because `src/scamshield/models/` was omitted from GitHub via `.gitignore`, `JointModel`, `JointPredictor`, `hierarchical_category`, and `decode_bio_word_spans` were reconstructed locally against `models/transformer/config.json`, `meta.json`, and `joint_heads_and_encoder.pt` (`strict=True` state-dict load verified with all keys matched).

```python
# Excerpt from src/scamshield/pipeline.py (fusion & span merging)
def fuse(p_scam: float, tactics: List[str]) -> str:
    h = len(set(tactics) & HIGH_RISK)
    if p_scam >= T_SCAM or (p_scam >= T_SUSP and h >= 2):
        return "SCAM"
    if p_scam >= T_SUSP or h >= 2 or (p_scam >= T_LOW and h >= 1):
        return "SUSPICIOUS"
    return "SAFE"
```

### 6.2 Backend API Endpoints (`src/scamshield/api/`)
The FastAPI server (`app.py`, launched via `serve.py` on port `8000`) exposes:
- `GET /health` → `{"status": "ok", "model_used": "...", "audio_enabled": bool}`
- `GET /examples` → 8 curated multilingual examples (`examples.py`)
- `GET /samples` → sample `.wav` clips from `data/samples/audio/`
- `GET /metrics` → evaluation JSON from `reports/metrics_eval.json` (excluding `errors`)
- `POST /analyze/text` → accepts `{"text": "..."}` (`TextRequest`) and returns `AnalysisResponse` (`verdict`, `probability`, `category`, `category_probs`, `spans`, `tactics`, `explanation_en`, `explanation_kn`, `model_used`, `notes`, `latency_ms`, `risk`)
- `POST /explain/words` → accepts `{"text": "...", "method": "occlusion"|"lime"}` (`ExplainRequest`)
- `POST /analyze/audio` → multipart upload (max 25 MB; `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.webm`, `.flac`, `.aac`)
- `POST /whatsapp/webhook` → Twilio Form webhook returning TwiML XML (`whatsapp.py`)
- `WS /ws/live` → bidirectional WebSocket streaming 16 kHz `float32` PCM utterances (`live.py`)

Example REST call:
```bash
curl -X POST http://localhost:8000/analyze/text \
  -H "Content-Type: application/json" \
  -d '{"text": "Main CBI officer bol raha hoon, kisi ko mat batana, 2 lakh RBI safe account me transfer karo"}'
```

### 6.3 Frontend Interface (`app/static/`)
Built with semantic HTML, CSS custom properties (`style.css`), and vanilla JavaScript (`app.js`, `live.js`, `mic-worklet.js`) requiring no bundler or CDN, the SPA provides five hash-routed views (`#/check`, `#/live`, `#/upload`, `#/how`, `#/results`) and three accessibility themes (`Light`, `Dark`, and high-contrast `Projector`) using bundled Atkinson Hyperlegible fonts.

---

## 7. Deviations from Phase-I Proposal

Table 4 documents every change between the Phase-I proposal (25 November 2026) and the final implemented repository.

**Table 4: Deviations from Phase-I Proposal**

| Proposed Feature (Phase-I) | Delivered Implementation | Reason / Observed Evidence |
|---|---|---|
| **TF-IDF + Linear SVM** baseline alongside Logistic Regression | **Not built**; only TF-IDF + Logistic Regression (`C=5.0`, balanced) was trained (`models/baseline.joblib`). | Logistic Regression already provided calibrated probabilities (`predict_proba`) needed for the 50/50 ensemble and fusion thresholds (`DECISIONS.md`). |
| **IndicBERT** fine-tuning alongside MuRIL | **Not trained**; only `google/muril-base-cased` was trained (`models/transformer/`). IndicBERT is listed only as a fallback option in `README.md`. | CPU training took ~17.5 min per epoch (~52 min for 3 epochs) for MuRIL alone (`train_log_transformer.json`); training a second transformer exceeded the CPU budget. |
| **AI4Bharat / IndicWhisper** ASR | Replaced by **`faster-whisper` (`small`, int8)** (`src/scamshield/asr/transcribe.py`). | `faster-whisper` provided compact CTranslate2 int8 CPU inference and unified EN/HI/KN language detection (`av==15.1.0` pinned for compatibility). |
| **React** frontend | Built in **plain HTML/CSS/Vanilla JS** (`app/static/`) with bundled offline fonts. | Zero-build offline deployment without Node/npm tooling or CDN dependencies (`DECISIONS.md` #13, #21). |
| **SQLite** database | **Not used**; state is stateless per request (`examples.py`, JSONL files, `metrics_eval.json`). | Avoided storing potentially sensitive user messages on disk (`app.py`, `pipeline.py`). |
| **Consented real messages & rewritten public cases** (1,500–2,000 rows) | **100% synthetic / team + AI-assisted dataset** (`3,982` rows: `3,664` template + `318` hand-written seeds; `data/DATASET_CARD.md`). | No public code-mixed scam corpus existed and real victim messages raised privacy/collection timelines; fictional slots avoided PII. |
| **Two-reviewer annotation** on a subset | **Not performed**; spans came from inline `[[CODE\|...]]` template markup and single-author seed markup. | Deterministic markup guaranteed exact character offsets (`validate.py`), at the cost of subjective single-author boundaries. |
| **Audio WER evaluation** | **Not evaluated** (`data/samples/audio/` has 3 `pyttsx3` TTS clips, no WER script or ground-truth ASR log). | Only English Windows SAPI voices were installed, so the Hinglish TTS sample rendered poorly (`DECISIONS.md` #12). |
| **Human evaluation of explanations** | **Not evaluated**; only a manual note in `PROGRESS.md` requesting native Kannada/Hindi speaker review. | Time and reviewer availability constraints within the semester project window. |

---

## 8. Features Delivered Beyond the Proposal

Five substantial capabilities were built in version 2 (`PROGRESS.md`, 29 November 2026) that exceeded the Phase-I scope:
1. **Real-Time Live Call WebSocket Analysis (`src/scamshield/api/live.py`, `app/static/live.js`, `mic-worklet.js`):** Although real-time carrier call interception was out of scope in Phase-I, the team added an opt-in speaker-microphone assistant (`#/live`) using an `AudioWorklet` at 16 kHz, energy-based voice-activity detection ($\ge 600$ ms silence cut, $\ge 700$ ms min speech, $7$ s max utterance), WebSocket streaming over `/ws/live`, cumulative transcript re-scoring, a proportional verdict timeline strip, and a replayable sample-call mode for noisy classrooms.
2. **Post-Hoc Word Importance XAI (`src/scamshield/explain/attribution.py`, `POST /explain/words`):** Added on-demand black-box **Occlusion** and **LIME** (`160` perturbations, Ridge regression, $R^2$ faithfulness score) operating directly on the real 50/50 ensemble.
3. **Offline Link, Phone, UPI, and Amount Risk Checker (`src/scamshield/risk/entities.py`):** Added display-only entity risk classification (`high`, `medium`, `low`, `official`) detecting homoglyph domains (`amaz0n`), Levenshtein typosquatting (`paytrn-kyc.online`), shorteners, `.apk` downloads, raw IP URLs, risky TLDs, foreign numbers, and UPI IDs alongside official banks and `1930`.
4. **Twilio WhatsApp Webhook Stub (`src/scamshield/api/whatsapp.py`):** Accepts text and voice notes on `/whatsapp/webhook` and returns formatted bilingual TwiML replies.
5. **OptiTeach-Inspired Three-Theme Offline UI & Live Results Dashboard (`app/static/`):** Added Light, Dark, and high-contrast Projector themes, bundled Atkinson Hyperlegible fonts, and a live `#/results` page rendering `metrics_eval.json` and confusion matrices.

---

## 9. Experimental Setup and Evaluation Plan

### 9.1 Datasets and Splits
All quantitative results were produced by `src/scamshield/evaluate.py` and saved in `reports/metrics_eval.json`, `reports/metrics_baseline.json`, and `reports/train_log_transformer.json`. Table 5 details the dataset distribution computed directly from `data/processed/*.jsonl`.

**Table 5: Dataset Composition Computed from `data/processed/*.jsonl`**

| Split | Families | Examples (`n`) | `SCAM` | `SAFE` | Total Spans | Noisy Examples |
|---|---|---|---|---|---|---|
| `train` | 51 | 2,268 | 1,404 | 864 | 5,274 | 615 |
| `val` | 15 | 700 | 520 | 180 | 1,828 | 227 |
| `test` (unseen template families) | 15 | 696 | 520 | 176 | 2,040 | 207 |
| `hand_test` (unaugmented seeds) | 318 | 318 | 164 | 154 | 561 | 0 |
| **Total (`all.jsonl`)** | **399** | **3,982** | **2,608** | **1,374** | **9,703** | **1,049** |

**Language distribution (`all.jsonl`, `n = 3,982`):** `kanglish` 1,236 (228 in `test`, 72 in `hand_test`), `english` 1,207 (207 in `test`, 132 in `hand_test`), `hinglish` 1,199 (195 in `test`, 80 in `hand_test`), `hindi_devanagari` 177 (31 in `test`, 17 in `hand_test`), `kannada_script` 163 (35 in `test`, 17 in `hand_test`).

### 9.2 Training Configuration and Metrics
- **TF-IDF + LR:** Trained on `train.jsonl` (`2,268` rows).
- **MuRIL Joint Model:** Trained on CPU (`batch_size=8`, `lr=5e-5`, `max_len=128`, 3 epochs at 17.3–17.5 min/epoch; `train_log_transformer.json`). An earlier run (`batch_size=16`, `lr=3e-5`) collapsed on the token head (`val_span_partial_f1 = 0.0` at epoch 1) and was abandoned (`DECISIONS.md` #15).
- **Metrics (`src/scamshield/metrics.py`):** Accuracy and Macro-F1 for binary verdict (`P(scam) >= 0.5`), hierarchical 10-class category, and `pipeline_flagged` (`SCAM` or `SUSPICIOUS` counted as flagged); exact and partial-overlap P/R/F1 for tactic spans; language-mix breakdowns; and single-message CPU latency over 100 `hand_test` examples.

---

## 10. Results and Analysis

### 10.1 Ablation and System Comparison (From `reports/metrics_eval.json`)
Table 6 consolidates every configuration evaluated in `reports/metrics_eval.json`. Standalone `rules-only` verdict accuracy was not evaluated in `metrics_eval.json` (rules exist as a fallback only when no ML weights load, and are evaluated below via span F1 and fusion lift).

**Table 6: Classification & Pipeline Ablation Across Unseen-Family (`test`) and Hand-Written (`hand_test`) Sets (`reports/metrics_eval.json`)**

| Configuration | `test` Verdict Acc / Macro-F1 | `test` Pipeline Flagged Acc / F1 | `test` Category Acc / Macro-F1 | `hand_test` Verdict Acc / Macro-F1 | `hand_test` Pipeline Flagged Acc / F1 | `hand_test` Category Acc / Macro-F1 |
|---|---|---|---|---|---|---|
| **Rules only (verdict)** | Not evaluated | Not evaluated | — | Not evaluated | Not evaluated | — |
| **TF-IDF + LR (model only)** | 0.9066 / 0.8722 | — | 0.5029 / 0.3517 | **0.9119 / 0.9118** | — | **0.7987 / 0.7403** |
| **TF-IDF + LR + Fusion Rule** | — | 0.9310 / 0.8990 | 0.5029 / 0.3517 | — | 0.9371 / 0.9366 | **0.7987 / 0.7403** |
| **MuRIL joint (model only)** | **0.9224 / 0.9056** | — | 0.5244 / 0.4331 | 0.7421 / 0.7282 | — | 0.6447 / 0.3530 |
| **MuRIL joint + Fusion Rule** | — | 0.9871 / 0.9830 | 0.5244 / 0.4331 | — | 0.9057 / 0.9054 | 0.6447 / 0.3530 |
| **Ensemble 50/50 (model only)** | **0.9224 / 0.9056** | — | **0.5761 / 0.4691** | 0.7484 / 0.7356 | — | 0.6950 / 0.5223 |
| **Ensemble 50/50 + Fusion Rule (Runtime)** | — | **0.9971 / 0.9962** | **0.5761 / 0.4691** | — | **0.9497 / 0.9497** | 0.6950 / 0.5223 |

*Selection transparency note (`reports/RESULTS.md`, `DECISIONS.md` #14):* Ensemble weights (0.5/0.5) and fusion thresholds (`0.80 / 0.50 / 0.30`) were fixed by hand, and the 50/50 ensemble was chosen as the runtime default **after** observing MuRIL's drop on `hand_test` (on `val`, MuRIL alone scored marginally higher). Therefore, the `hand_test` ensemble accuracy (`94.97%`, 150/164 scams flagged, 2/154 legitimate false alarms) is not a clean held-out estimate.

### 10.2 Key Finding: MuRIL vs. TF-IDF Inversion on Hand-Written Data
A central empirical finding of this project is the sharp performance inversion between `test` and `hand_test`:
- On **unseen template families (`test`, $n=696$)**, MuRIL surpassed TF-IDF+LR in verdict macro-F1 (`0.9056` vs. `0.8722`) and category macro-F1 (`0.4331` vs. `0.3517`), showing stronger transfer across novel scenario topics expressed in the template register.
- On **independently hand-written messages (`hand_test`, $n=318$)**, **TF-IDF+LR beat MuRIL decisively** (`0.9118` vs. `0.7282` verdict macro-F1; `0.7403` vs. `0.3530` category macro-F1). MuRIL became overly conservative on free-form Hinglish and Kanglish wording after only 3 CPU epochs (`0` false positives out of `154` legitimate messages, but **82 out of 164 scams missed** on `P(scam) >= 0.5` alone), whereas character 2–5-grams remained resilient to phrasing and transliteration shifts.
- **Role of the Fusion Rule:** Adding the rule-based fusion tier rescued 53 of MuRIL's 82 missed scams (raising MuRIL flagged accuracy from `74.21%` to `90.57%`) and raised the 50/50 ensemble from `74.84%` model-only accuracy (`80/164` missed) to **`94.97%` pipeline flagged accuracy** (`14/164` missed, `2/154` false alarms; 3-way counts: `166 SAFE / 70 SUSPICIOUS / 82 SCAM`).

### 10.3 Category Classification Analysis (Weak Macro-F1)
Category macro-F1 is plainly modest across all systems (`0.3517–0.4691` on `test`; `0.3530–0.7403` on `hand_test`). On `test`, categories with only one held-out family (`utility_disconnection`, `sextortion_blackmail`, `courier_customs`, `other_scam`) scored `0.000` F1 in both TF-IDF and MuRIL because whole scenarios were held out from training (`reports/RESULTS.md` §1). On `hand_test`, `TF-IDF+LR` achieved `0.7403` macro-F1 while MuRIL fell to `0.3530` (`0.000` on `lottery_prize` and `other_scam`), pulling the ensemble to `0.5223`.

![Verdict confusion matrix for Ensemble on hand_test](../reports/figures/cm_verdict_ensemble_hand_test.png)
*Figure 4: Model-only verdict confusion matrix for Ensemble (MuRIL+TF-IDF) on `hand_test` (`reports/figures/cm_verdict_ensemble_hand_test.png`).*

![Category confusion matrix for Ensemble on hand_test](../reports/figures/cm_category_ensemble_hand_test.png)
*Figure 5: Hierarchical 10-class category confusion matrix for Ensemble on `hand_test` (`reports/figures/cm_category_ensemble_hand_test.png`).*

### 10.4 Tactic Span Extraction (Rules vs. MuRIL vs. Hybrid)
Table 7 shows exact-match and partial-overlap span performance from `reports/metrics_eval.json`.

**Table 7: Tactic Span Extraction P / R / F1 (`reports/metrics_eval.json`)**

| Test Set | Detector | Exact P / R / F1 | Partial-Overlap P / R / F1 |
|---|---|---|---|
| `test` (2,040 gold spans) | Rules (regex lexicon) | 0.2603 / 0.2544 / 0.2573 | 0.7924 / 0.7319 / 0.7609 |
| `test` (2,040 gold spans) | MuRIL token classifier | **0.3297 / 0.3995 / 0.3613** | 0.6290 / 0.7333 / 0.6772 |
| `test` (2,040 gold spans) | **Hybrid (rules + MuRIL)** | 0.2338 / 0.3270 / 0.2726 | **0.6838 / 0.8779 / 0.7688** |
| `hand_test` (561 gold spans) | Rules (regex lexicon) | 0.2279 / 0.2389 / 0.2332 | 0.7415 / 0.7255 / 0.7334 |
| `hand_test` (561 gold spans) | MuRIL token classifier | **0.3351 / 0.2193 / 0.2651** | 0.6594 / 0.4135 / 0.5083 |
| `hand_test` (561 gold spans) | **Hybrid (rules + MuRIL)** | 0.2183 / 0.2638 / 0.2389 | **0.6947 / 0.7807 / 0.7352** |

Rules outperformed MuRIL on partial-overlap F1 (`0.7334` vs. `0.5083` on `hand_test`; `0.8071` vs. `0.6098` on `val`), justifying rules-first span merging (`DECISIONS.md` #19). However, because the same team authored both `seeds_scam.txt` and `rules.py`, rule performance on `hand_test` is optimistic. Exact-match F1 remains low (`0.23–0.36`) because gold spans cover entire clauses while rules match cue phrases.

### 10.5 Per-Language Breakdown and CPU Latency
Table 8 reports per-language results on `hand_test` (`n=318`) from `reports/metrics_eval.json`.

**Table 8: Per-Language Breakdown on `hand_test` (`reports/metrics_eval.json`)**

| System | Language Mix (`n`) | Verdict Acc | Verdict Macro-F1 | Pipeline Flagged Acc | Category Macro-F1 |
|---|---|---|---|---|---|
| **TF-IDF+LR** | `english` (132) | 0.932 | 0.932 | 0.947 | 0.754 |
| **TF-IDF+LR** | `hinglish` (80) | 0.925 | 0.924 | **0.975** | **0.760** |
| **TF-IDF+LR** | `kanglish` (72) | 0.917 | 0.916 | **0.958** | 0.747 |
| **TF-IDF+LR** | `hindi_devanagari` (17) | 0.706 | 0.702 | 0.706 | 0.349 |
| **TF-IDF+LR** | `kannada_script` (17) | 0.882 | 0.882 | 0.824 | 0.406 |
| **MuRIL (joint)** | `english` (132) | 0.864 | 0.860 | 0.962 | 0.444 |
| **MuRIL (joint)** | `hinglish` (80) | 0.650 | 0.635 | 0.887 | 0.245 |
| **MuRIL (joint)** | `kanglish` (72) | 0.625 | 0.590 | 0.847 | 0.240 |
| **MuRIL (joint)** | `hindi_devanagari` (17) | 0.824 | 0.798 | 0.882 | 0.612 |
| **MuRIL (joint)** | `kannada_script` (17) | 0.647 | 0.510 | 0.824 | 0.212 |
| **Ensemble (Runtime)** | `english` (132) | 0.864 | 0.860 | **0.962** | 0.656 |
| **Ensemble (Runtime)** | `hinglish` (80) | 0.650 | 0.635 | 0.963 | 0.431 |
| **Ensemble (Runtime)** | `kanglish` (72) | 0.639 | 0.609 | 0.931 | 0.376 |
| **Ensemble (Runtime)** | `hindi_devanagari` (17) | 0.882 | 0.871 | **0.941** | 0.374 |
| **Ensemble (Runtime)** | `kannada_script` (17) | 0.647 | 0.510 | **0.882** | 0.212 |

![Language breakdown on hand_test](../reports/figures/lang_breakdown_hand_test.png)
*Figure 6: Verdict macro-F1 across the five language variants on `hand_test` (`reports/figures/lang_breakdown_hand_test.png`).*

**CPU Latency (`metrics_eval.json`, 100 `hand_test` messages):** TF-IDF+LR `2.93 ms` mean (`p50: 2.69`, `p95: 4.14`); Rules `0.20 ms` mean; `muril-base-cased (joint)` `59.96 ms` mean (`p50: 59.81`, `p95: 101.73`); **Full ensemble pipeline `64.72 ms` mean (`p50: 65.76`, `p95: 102.69`)**. Note: `reports/PROJECT_REPORT.md` cited `~66 ms` for MuRIL, whereas `metrics_eval.json` records `59.96 ms`. For audio, the three sample WAV files measure `10.98 s`, `12.40 s`, and `20.69 s` (`data/samples/audio/`), while Whisper CPU transcription speed (`7–21 s` in `PROGRESS.md` and `3.5–6 s` per live 5 s chunk in `DECISIONS.md` #24) lacks an automated benchmark log `[VERIFY: ASR timing prose only, no saved ASR log]`.

### 10.6 Error Analysis Summary (`reports/error_notes.json`, `RESULTS.md` §4)
Model-only ensemble errors totalled **97** on `hand_test` and **295** on `test`. Qualitative inspection of 15 sampled errors identified five recurring patterns:
1. **Paraphrase gap:** Formal or unseen phrasing (`"RBI Verification Department"`, `"human trafficking"`, `"Supreme Court notice"`, `"video hearing"`) lowered $P(\text{scam})$ below `0.50`; fusion rescued most (`h0003`, `h0006`, `h0014`) to `SUSPICIOUS`.
2. **Threat-only first contact:** Messages issuing threats without payment/link/secrecy (`h0011`: 7 years in prison, call back in 30 minutes) carried only one high-risk tactic (`URGENCY_THREAT`) and fell to `SAFE` (false negative).
3. **Brand/domain priors:** Genuine terms like `BESCOM` (`h0064`) or `customs duty` (`h0037`) biased models toward `SAFE`.
4. **Category boundary overlap:** Courier scams containing `"illegal items"`/`"customs"` mapped to `digital_arrest` (`h0045`, `t00052`), and investment deposit messages mapped to `job_task_scam` (`t00886`).
5. **Casing noise:** ALL-CAPS inputs altered cased MuRIL WordPiece tokens, causing both missed scams (`t00093`) and a false alarm (`t02123`: `"MOM, THE POLICE CAME TO OUR HOUSE..."`, held at `SUSPICIOUS`).

---

## 11. Novelty Assessment

Following the Phase-I guidelines, ScamShield **does not** claim to be the first multilingual scam detector or the first explainable fraud classifier. Its contribution is the **practical integration** of four capabilities in an offline CPU package:
- **System Level:** End-to-end offline CPU architecture uniting hybrid statistical/transformer scoring, live WebSocket speech triage, offline entity risk checking, and bilingual English/Kannada guidance.
- **Methodological Level:** Joint three-head MuRIL architecture (verdict, hierarchical category, word-aligned BIO spans) paired with a negation-guarded multilingual rule lexicon and a `SUSPICIOUS` fusion tier.
- **Experimental Level:** Rigorous family-level scenario splits (`val`/`test`) paired with an unaugmented hand-written test set (`hand_test`), exposing the honest generalisation trade-off between MuRIL and character n-gram baselines.
- **Resource Level:** A reproducible synthetic and seed-annotated corpus (`3,982` records across 5 Indian language mixes and 8 tactic spans) with zero-leakage validation.

---

## 12. Feasibility, Risks, and Mitigation

**Table 9: Phase-I Risk Register vs. Observed Practice**

| Risk Identified in Phase-I | Planned Mitigation | What Happened in Practice |
|---|---|---|
| **No public code-mixed scam corpus** | Build synthetic + rewritten + consented corpus with group splits. | Built `3,982` synthetic/seed examples with family splits; real consented data remains future work. |
| **Transformer over-fitting / CPU budget** | Small batch, early stopping, TF-IDF baseline fallback. | Run 1 (`bs=16, lr=3e-5`) under-fit spans (`0.0` F1); Run 2 (`bs=8, lr=5e-5`, ~52 min) converged on `val` (`0.6050`), yet over-fit template style vs. TF-IDF on `hand_test`. |
| **False reassurance from missed scams** | Three-way `SUSPICIOUS` tier + mandatory safety advice. | Fusion tier cut missed scams on `hand_test` from `80/164` to `14/164`; `ADVICE_EN`/`ADVICE_KN` appear on every output, including `SAFE`. |
| **Hard-negative false alarms (OTP/advisories)** | Negation guard + hard-negative legitimate templates. | `34` hard-negative families + `NEG` regex window prevented OTP/police-advisory false alarms (`test_legit_otp_is_safe` passes). |
| **Reproducibility / missing code artifacts** | Version control on GitHub. | **Occurred in practice:** `.gitignore` `models/` excluded `src/scamshield/models/`; inference files were reconstructed, while training scripts remain missing from git. |

---

## 13. Ethical, Privacy, and Safety Considerations

1. **Zero Real Victim Data / Synthetic Identifiers:** All names, accounts, UPI handles, phone numbers, and domains in `data/` are fictional (`slots.py`); look-alike domains are non-functional and never resolved over the network (`entities.py`).
2. **Offline Privacy Preservation:** Text, uploaded recordings, and live speaker audio are processed locally without external LLM APIs or persistent user-message databases.
3. **Decision Support Only (No False Proof):** ScamShield explicitly frames `SAFE` as *"looks safe ... Still, never share your OTP or PIN with anyone"* rather than a guarantee of safety. No automated blocking or accusation is performed; citizens are consistently directed to **1930** and **cybercrime.gov.in** [3, 4].
4. **Dual-Use Mitigation:** Scam templates reflect modus operandi already published in I4C advisories and journalism [2, 5] and provide no operational attack tooling.

---

## 14. Limitations

1. **Synthetic Data & Single-Author Bias:** All 3,982 messages were authored by the project team (assisted by an AI coding assistant for templates), and the same team wrote `rules.py` and `hand_test`, making rule span metrics optimistic.
2. **MuRIL Style Over-Fitting & Post-Hoc Ensemble Selection:** Trained for 3 CPU epochs, MuRIL under-performed TF-IDF+LR on `hand_test`, and the 50/50 ensemble was chosen *after* inspecting `hand_test`.
3. **Weak Category Macro-F1 & Small Native-Script Share:** `hindi_devanagari` (`177/3,982`, 4.4%) and `kannada_script` (`163/3,982`, 4.1%) are small minorities; category macro-F1 on unseen scenarios (`0.4691`) and `hand_test` (`0.5223` ensemble) suffers from scenario overlap.
4. **Missing Training Scripts & Reproducibility Gap:** Due to `.gitignore` (`models/`), `src/scamshield/models/baseline.py` and `train_transformer.py` are not in the GitHub repository (`joint.py` and `decode.py` were reconstructed locally for inference).
5. **Unmeasured Evaluations:** **Audio ASR WER** was not evaluated, **human evaluation of EN/KN explanations** was not conducted, and **`rules-only` verdict accuracy** was not logged in `metrics_eval.json`.
6. **Local Runtime Dependency Gap:** In the audited machine's global Python 3.13.3 environment, `faster-whisper` and `av` are absent (`audio_enabled: false`) and `baseline.joblib` was pickled under `scikit-learn 1.9.1` vs. local `1.8.0` (requiring `.\run.ps1 setup` in `.venv` for exact dependency alignment).

---

## 15. Conclusion and Future Work

ScamShield demonstrates that an explainable, bilingual English/Kannada scam triage assistant for code-mixed Indian languages can run completely offline on a laptop CPU (~65 ms per text message), combining statistical character n-grams, a jointly trained MuRIL encoder, multilingual tactic rules, offline entity risk checks, word-importance attribution, and `faster-whisper` speech transcription. Crucially, rigorous family-level and hand-written evaluation exposed that short CPU fine-tuning on synthetic templates causes MuRIL to lag behind character n-gram Logistic Regression on free-form code-mixed messages, making hybrid fusion essential (`94.97%` flagged accuracy on `hand_test`).

Future work directly addresses the measured gaps:
1. **Recover/Open-Source Training Scripts:** Fix `.gitignore` (`/models/` instead of `models/`) and restore `baseline.py` and `train_transformer.py` for full end-to-end training reproducibility.
2. **Consent-Based Real Corpus & Multi-Annotator IAA:** Collect anonymised, consented real SMS/WhatsApp/call transcripts with two-reviewer span annotation and inter-annotator agreement.
3. **GPU Fine-Tuning & Harder Category Separation:** Train MuRIL (and benchmark IndicBERT / XLM-R / Linear SVM) longer with paraphrastic augmentation to close the template-to-real style gap.
4. **ASR Benchmarking & IndicWhisper Comparison:** Measure WER across real Hindi, Kannada, and code-mixed call recordings comparing `faster-whisper` against AI4Bharat IndicWhisper [8, 9, 10].
5. **Native-Speaker Human Evaluation:** Conduct structured usability and comprehension studies of the Kannada and English explanations with elderly and regional users.

---

## 16. References

1. Press Information Bureau (PIB) / Ministry of Home Affairs, Government of India. Parliamentary information on digital-arrest and related cybercrime incidents reported in 2024 (1,23,672 incidents; ₹1,935.51 crore combined reported category). [VERIFY: exact Parliamentary question number, date, and PIB URL]
2. Indian Cyber Crime Coordination Centre (I4C), National Cyber Crime Reporting Portal. *"Digital Arrest" Scam Advisory*, 6 March 2025. [VERIFY: exact I4C advisory URL/reference]
3. National Cyber Crime Reporting Portal (NCRP), Ministry of Home Affairs, Government of India. Citizen cybercrime complaint and reporting services (`https://cybercrime.gov.in`).
4. National Cyber Crime Reporting Portal (NCRP), Government of India. Reporting financial cyber fraud via national helpline `1930`.
5. *The News Minute*. "Karnataka residents lose Rs 109 cr to digital arrest scams in 2024, only Rs 9.45 cr recovered" (Bengaluru: 480 of 641 Karnataka cases, ~₹42.4 crore), 13 December 2024. [VERIFY: exact author and article URL]
6. S. Khanuja, D. Bansal, S. Mehtani, S. Khosla, A. Dey, B. Gopalan, D. K. Margam, P. Aggarwal, R. T. Nagipogu, S. Dave, S. Gupta, S. C. B. Gali, V. Subramanian, and P. Talukdar. "MuRIL: Multilingual Representations for Indian Languages," *arXiv preprint arXiv:2103.10730*, 2021. [VERIFY: confirm full author list against paper]
7. D. Kakwani, A. Kunchukuttan, S. Golla, G. N. C., A. Bhattacharyya, M. M. Khapra, and P. Kumar. "IndicNLPSuite: Monolingual Corpora, Evaluation Benchmarks and Pre-trained Multilingual Language Models for Indian Languages," *Findings of the Association for Computational Linguistics: EMNLP 2020*, 2020. [VERIFY: exact page range]
8. K. Bhogale, S. Sundaresan, A. Raman, T. Javed, M. M. Khapra, and P. Kumar. "Vistaar: Diverse Benchmarks and Training Sets for Indian Language ASR," *Proc. Interspeech 2023*, 2023. [VERIFY: confirm exact author list and pages]
9. T. Javed, K. S. Bhogale, A. Raman, P. Kumar, A. Kunchukuttan, and M. M. Khapra. "IndicSUPERB: A Speech Processing Universal Performance Benchmark for Indian Languages," *Proc. AAAI Conference on Artificial Intelligence*, 2023. [VERIFY: confirm exact pages and volume]
10. AI4Bharat. Open-source ASR resources and models for Indian languages (IndicWhisper / Vistaar). [VERIFY: exact URL and release citation]
11. Truecaller. Public product description: Caller ID and spam blocking features. [VERIFY: official URL and access date]
12. Google Messages. Public product description: Automated spam protection in Messages. [VERIFY: official URL and access date]
13. WhatsApp. Public product description: Messaging safety, reporting, and privacy overview. [VERIFY: official URL and access date]
14. Department of Telecommunications (DoT), Government of India. *Sanchar Saathi* portal (Chakshu suspected fraud communication reporting, `https://sancharsaathi.gov.in`). [VERIFY: exact Chakshu sub-URL and access date]

---

## 17. Appendices

### Appendix A: Live System Predictions on 10 Real Inputs
All 10 outputs below were recorded by executing `POST /analyze/text` against the running ScamShield FastAPI server (`ensemble:google/muril-base-cased+tfidf-logreg+rules`) on 6 December 2026.

| # | Source / Language | Input Text (Truncated) | Verdict (`P(scam)`) | Predicted Category | Detected Tactics | Entity Risk (`worst`) | Latency |
|---|---|---|---|---|---|---|---|
| 1 | `examples.py #1` (Hinglish) | `"Main CBI officer Ajay Singh bol raha hoon. Aapke Aadhaar se money laundering ho rahi hai. Skype call par bane rahiye, kisi ko phone mat kijiye..."` | `SCAM` (0.9545) | `digital_arrest` | `AUTHORITY_IMPERSONATION`, `FEAR_LEGAL_CONSEQUENCE`, `ISOLATION_SECRECY`, `PAYMENT_DEMAND` | `amount`: `3 lakh` (`low`) | 189.8 ms |
| 2 | `examples.py #2` (Kanglish) | `"Nimma hesarinalli FedEx Mumbai parcel alli drugs sikkide. Mumbai police jote maatadi, illandre arrest warrant barutte. Video call disconnect maadabedi..."` | `SCAM` (0.9590) | `digital_arrest` *(gold: courier)* | `AUTHORITY_IMPERSONATION`, `FEAR_LEGAL_CONSEQUENCE`, `ISOLATION_SECRECY` | None | 193.4 ms |
| 3 | `examples.py #3` (English) | `"Dear SBI customer, your YONO account will be blocked today. Update PAN immediately: sbi-yono-pan.cc/update and enter your net banking ID and password."` | `SCAM` (0.9726) | `kyc_bank_fraud` | `AUTHORITY_IMPERSONATION`, `PERSONAL_INFO_REQUEST`, `SUSPICIOUS_LINK_OR_APP`, `URGENCY_THREAT` | `url`: `sbi-yono-pan.cc/update` (**`high`**) | 136.1 ms |
| 4 | `examples.py #4` (Kannada) | `"ಆತ್ಮೀಯ ಗ್ರಾಹಕರೇ, ಬಿಲ್ ಬಾಕಿ ಇರುವುದರಿಂದ ನಿಮ್ಮ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಂದು ರಾತ್ರಿ 9:30 ಕ್ಕೆ ಕಡಿತಗೊಳ್ಳುತ್ತದೆ..."` | `SUSPICIOUS` (0.2353) | `digital_arrest` *(wrong cat)* | `AUTHORITY_IMPERSONATION`, `PAYMENT_DEMAND`, `URGENCY_THREAT` | `phone` (`low`), `₹10` (`low`) | 130.0 ms |
| 5 | `examples.py #5` (Hindi) | `"घर बैठे रोज़ 3000 रुपये कमाएँ, बस वीडियो लाइक करें। टेलीग्राम से जुड़ें। पहले 500 रुपये पंजीकरण शुल्क जमा करें।"` | `SCAM` (0.8477) | `investment_trading` *(gold: job_task)* | `PAYMENT_DEMAND`, `SUSPICIOUS_LINK_OR_APP`, `TOO_GOOD_TO_BE_TRUE` | None | 111.9 ms |
| 6 | `examples.py #6` (English OTP) | `"482913 is your OTP for transaction of Rs 2,340 at Amazon. Valid for 10 minutes. Do not share this OTP with anyone. - HDFC Bank"` | `SAFE` (0.0144) | `legitimate` | `[]` | `amount`: `Rs 2,340` (`low`) | 131.4 ms |
| 7 | `examples.py #7` (Kanglish legit) | `"Amma, ivattu police mane ge bandidru passport verification ge. Routine, documents nodi hodru. Chinte maadabedi."` | `SAFE` (0.2115) | `legitimate` | `[]` | None | 107.1 ms |
| 8 | `examples.py #8` (Police advisory) | `"Bengaluru Police advisory: Digital arrest does not exist in Indian law. If anyone threatens you on a video call, disconnect and report at cybercrime.gov.in or 1930."` | `SAFE` (0.0129) | `legitimate` | `[]` | `cybercrime.gov.in` (**`official`**), `1930` (**`official`**) | 125.8 ms |
| 9 | `DEMO_SCRIPT.md` (Kanglish) | `"nimma parcel alli drugs sikkide, CBI officer jote video call alli iri, yarigu helabedi"` | `SUSPICIOUS` (0.4344) | `digital_arrest` | `FEAR_LEGAL_CONSEQUENCE`, `ISOLATION_SECRECY` | None | 102.9 ms |
| 10 | `test_pipeline.py` (English) | `"We recorded your video call. We will send it to all your contacts unless you pay Rs 25,000 to my UPI in 1 hour."` | `SUSPICIOUS` (0.3961) | `digital_arrest` *(gold: sextortion)* | `FEAR_LEGAL_CONSEQUENCE`, `PAYMENT_DEMAND`, `URGENCY_THREAT` | `amount`: `Rs 25,000` (`low`) | 115.4 ms |

**Live XAI Output (`POST /explain/words` on Example #1):**
- **Occlusion (`2,842.7 ms`):** Top SCAM tokens: `"Verification"` (`+0.0193`), `"karo."` (`+0.0167`), `"money"` (`+0.0129`).
- **LIME (`11,031.2 ms`, $R^2 = 0.777$):** Top SCAM tokens: `"Verification"` (`+0.1025`), `"money"` (`+0.0997`), `"transfer"` (`+0.0904`).

### Appendix B: Full Label Taxonomy (`src/scamshield/data/schema.py`)
- **Verdicts:** `SAFE`, `SUSPICIOUS` (inference fusion only), `SCAM`.
- **Categories (10):** `digital_arrest`, `kyc_bank_fraud`, `utility_disconnection`, `job_task_scam`, `investment_trading`, `lottery_prize`, `sextortion_blackmail`, `courier_customs`, `other_scam`, `legitimate`.
- **Tactics (8, 17 BIO tags):** `AUTHORITY_IMPERSONATION` (`A`), `URGENCY_THREAT` (`U`), `ISOLATION_SECRECY` (`I`), `PAYMENT_DEMAND` (`P`), `PERSONAL_INFO_REQUEST` (`K`), `SUSPICIOUS_LINK_OR_APP` (`L`), `TOO_GOOD_TO_BE_TRUE` (`G`), `FEAR_LEGAL_CONSEQUENCE` (`F`).
- **Language Mixes (5):** `english`, `hinglish`, `kanglish`, `hindi_devanagari`, `kannada_script`.

### Appendix C: API Specification Summary (`src/scamshield/api/schemas.py`, `app.py`)
- `GET /health` → `HealthResponse(status, model_used, audio_enabled)`
- `POST /analyze/text` (`TextRequest{text}`) → `AnalysisResponse(text, verdict, probability, category, category_probs, spans, tactics, explanation_en, explanation_kn, model_used, notes, latency_ms, risk)`
- `POST /explain/words` (`ExplainRequest{text, method}`) → `{method, base_p, units, top_scam, top_safe, n_model_calls, ms, r2?}`
- `POST /analyze/audio` (multipart `file`) → `AnalysisResponse` + `transcript`, `audio_language`
- `WS /ws/live` → `start` → `status`/`ready` → PCM binary frames → `segment`/`skip` → `stop` → `final`
- `POST /whatsapp/webhook` → Twilio TwiML XML

### Appendix D: Anonymised Dataset Sample Records (`data/processed/train.jsonl` / `hand_test.jsonl`)
*(All identifiers are synthetic/fictional.)*
- **Template Scam (`digital_arrest`, Hinglish):** *"Main CBI officer Ajay Singh bol raha hoon..."* → spans mark `AUTHORITY_IMPERSONATION`, `FEAR_LEGAL_CONSEQUENCE`, `ISOLATION_SECRECY`, `PAYMENT_DEMAND`.
- **Hard Negative (`legitimate`, English):** *"482913 is your OTP for transaction of Rs 2,340 at Amazon. Valid for 10 minutes. Do not share this OTP with anyone. - HDFC Bank"* → `spans: []`.

### Appendix E: Screenshots List (To Capture from `http://localhost:8000`)
1. `#/check` — Digital arrest Hinglish scam showing red `SCAM` card, highlighted spans, numbered margin notes, and English/Kannada tabs.
2. `#/check` — Hard-negative OTP or Police Advisory showing `SAFE` card and `official` badge for `1930` / `cybercrime.gov.in`.
3. `#/check` — Expanded LIME/Occlusion word-importance bar chart and entity risk table (`sbi-yono-pan.cc/update` marked `High risk`).
4. `#/live` — Live call replay showing sentence-by-sentence transcript, proportional verdict strip, and `SCAM` hang-up alarm banner.
5. `#/results` — Results dashboard rendered in Light or Projector theme with confusion matrices (`reports/figures/`).
