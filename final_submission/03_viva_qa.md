# ScamShield — Viva Questions & Answers (`03_viva_qa.md`)

A set of 28 likely examiner questions grounded strictly in the implemented codebase, dataset, and evaluation results.

---

### 1. Why did you choose MuRIL (`google/muril-base-cased`) as the transformer backbone?
MuRIL is a BERT-base model pre-trained on 17 Indian languages using both native scripts and **transliterated (romanised)** text (`DECISIONS.md`, Khanuja et al., 2021). Because ScamShield targets Hinglish (`"aapka Aadhaar case me hai"`) and Kanglish (`"nimma parcel alli drugs sikkide"`) alongside Devanagari and Kannada scripts, MuRIL aligns directly with the input distribution.

### 2. Why did MuRIL lose to TF-IDF + Logistic Regression on the hand-written test set (`hand_test`)?
On `test` (unseen template families), MuRIL beat TF-IDF (`0.9056` vs. `0.8722` verdict macro-F1). However, on independently written messages (`hand_test`), MuRIL dropped to `0.7282` (`82/164` scams missed, `0` false alarms), while TF-IDF achieved `0.9118` (`reports/metrics_eval.json`). Trained for only 3 CPU epochs on 2,268 template-derived messages, MuRIL over-fitted the synthetic template style and became overly conservative on unseen phrasing, whereas character 2–5-grams stayed robust to spelling and phrasing shifts.

### 3. Why is the runtime ensemble fixed at 50/50 between MuRIL and TF-IDF?
After observing MuRIL's conservative miss rate on `hand_test`, averaging MuRIL and TF-IDF probabilities (`0.5 / 0.5`) balanced MuRIL's scenario transfer and zero false-positive tendency with TF-IDF's resilience on free-form Hinglish/Kanglish (`DECISIONS.md` #14). The weights were intentionally fixed at `0.5/0.5` rather than tuned on `test` or `hand_test` to avoid overfitting thresholds, though choosing the ensemble *after* seeing `hand_test` means `hand_test` ensemble metrics are not a clean held-out estimate.

### 4. Why did you skip the Linear SVM and IndicBERT proposed in Phase-I?
Logistic Regression provides calibrated class probabilities (`predict_proba`) directly usable in the 50/50 ensemble and fusion thresholds (`0.30 / 0.50 / 0.80`), whereas a standard linear SVM outputs uncalibrated margins. IndicBERT was skipped because fine-tuning a single MuRIL joint model already took ~52.2 minutes on CPU (`train_log_transformer.json`: ~17.4 min/epoch × 3), leaving insufficient CPU budget to train and tune a second transformer; IndicBERT remains documented only as a conceptual fallback in `README.md`.

### 5. Why did you use `faster-whisper` (`small`, int8) instead of AI4Bharat IndicWhisper?
`faster-whisper` (CTranslate2, int8 quantization) runs reliably cross-platform on a CPU laptop with automatic English/Hindi/Kannada language detection and supports low-latency chunked decoding with `initial_prompt` for live calls (`src/scamshield/asr/transcribe.py`). IndicWhisper was not integrated, and ASR Word Error Rate (WER) was not evaluated—this is logged as an explicit limitation and future work item.

### 6. What does the `"SUSPICIOUS"` verdict mean, and how does the fusion rule compute it?
`"SUSPICIOUS"` is a "Needs Review" triage state that does not exist in training labels (`train.jsonl` only has `SCAM` and `SAFE`). At inference (`src/scamshield/pipeline.py`), given $p = P(\text{scam})$ and $h =$ count of distinct high-risk tactics (7 tactics, excluding `AUTHORITY_IMPERSONATION`):
- `SCAM` if $p \ge 0.80$, or ($p \ge 0.50$ and $h \ge 2$)
- `SUSPICIOUS` if $p \ge 0.50$, or $h \ge 2$, or ($p \ge 0.30$ and $h \ge 1$)
- `SAFE` otherwise.
This ensures messages with moderate model scores but strong manipulation cues (like native Kannada electricity scams) are still flagged cautiously.

### 7. Why do rules never decide `"SCAM"` on their own?
Keyword/regex rules can trigger false positives when legitimate advisories or safety alerts mention high-risk phrases (e.g., *"police advisory about digital arrest"*). Therefore, rules alone can at most escalate a message to `SUSPICIOUS` when $h \ge 2$ distinct high-risk tactics appear, never directly to `SCAM` unless the ML model also assigns $p \ge 0.50$ (`pipeline.py`).

### 8. Why did you use BIO tagging instead of just sentence-level multi-label classification for tactics?
Sentence-level tags only tell the user *which* tactic is present, not *where* in the message it occurs. BIO token classification (`O` plus `B-`/`I-` for 8 tactics = 17 tags) extracts exact character spans (`[start, end, label]`) so the UI can highlight manipulative clauses directly inside long SMS or call transcripts.

### 9. Why do you decode BIO tags at the word level (first sub-word) and drop spans under 3 characters?
WordPiece tokenizers split words like `"disconnect"` or code-mixed tokens into sub-words, which initially caused fragmented or split-label spans (`DECISIONS.md` #16). Assigning each whitespace-delimited word the BIO tag of its first sub-word and dropping spans `< 3` characters (`src/scamshield/models/decode.py`) eliminates sub-word fragmentation while keeping Indic vowel signs intact.

### 10. Why do rules take priority over MuRIL in the hybrid span merger (`merge_spans`)?
On the validation set (`val`), the multilingual rule lexicon achieved `0.8071` partial-overlap span F1 (`metrics_baseline.json`) versus MuRIL's `0.6098` (`train_log_transformer.json`). On `hand_test`, rules scored `0.7334` vs. MuRIL `0.5083`. Prioritising rule spans and letting MuRIL fill only non-overlapping gaps prevented split multi-tactic fragments and boosted hybrid partial F1 to `0.7352` (`hand_test`) and `0.7688` (`test`).

### 11. Why is exact-match span F1 (`0.23–0.36`) much lower than partial-overlap span F1 (`0.73–0.77`)?
Gold spans in `templates_*.txt` and `seeds_scam.txt` often cover whole clauses (e.g., `"transfer ₹2,00,000 to the RBI safe account"`), whereas regex rules match tighter trigger phrases (`"RBI safe account"`). Partial-overlap F1 measures whether the detector highlights the right manipulative phrase with the right tactic label, which is what matters visually to a user.

### 12. Why did you use synthetic data instead of scraping real SMS/WhatsApp scams?
No public code-mixed Indian scam dataset with character-level tactic spans existed (`data/DATASET_CARD.md`), and collecting real victim messages involves strict privacy, consent, and PII-scrubbing requirements infeasible within the timeline. Using fictional slots (`slots.py`) and team-authored templates eliminated PII leakage risks, while an independent unaugmented `hand_test` set (`318` rows) tested generalisation beyond template phrasing.

### 13. How did you prevent data leakage between train, validation, and test sets?
`assign_splits()` in `src/scamshield/data/build_dataset.py` splits **whole template families** (`51 train / 15 val / 15 test`), never individual slot-filled sentences, so no scenario family in `test` or `val` ever appears in `train`. Additionally, `validate.py` verifies zero family overlap and zero identical texts across all splits (`train`, `val`, `test`, `hand_test`).

### 14. Why is the split ratio ~57/18/18 instead of 70/15/15?
Because each scam category only has 4–10 template families, `max(1, round(0.15 * n))` guarantees at least 1 family per category in `val` and at least 1 in `test`. For a 4-family category, assigning 1 to `val` and 1 to `test` leaves 2 (50%) for `train`, yielding `2,268 / 700 / 696` across the 3,664 template examples (`data/DATASET_CARD.md`).

### 15. Why is category Macro-F1 low (`0.4691` on `test`, `0.5223` ensemble on `hand_test`)?
Two structural reasons: (1) on `test`, holding out whole scenario families leaves very few training families per category (4 classes had only 2–3 training families, causing `0.000` F1 on unseen scenarios like `utility_disconnection` and `courier_customs`); (2) categories naturally overlap in wording—courier scams are often the entry point of digital-arrest scripts (`FedEx + drugs + police`), and investment scams share `"install app + deposit"` steps with task-job scams (`reports/error_notes.json`).

### 16. What is hierarchical category decoding and why was it needed?
A flat 10-class `category_head` frequently predicts `legitimate` (the largest class, 864/2,268 training rows) on unfamiliar scam wording (`val` flat category F1 was `0.1813` vs. `0.2058` hierarchical in `metrics_baseline.json`). At inference (`decode.py`), `hierarchical_category()` forces `"legitimate"` when safe, and selects the highest-scoring *scam* category whenever the verdict is flagged.

### 17. How do you handle hard negatives like genuine bank OTP SMS or police advisories?
Three mechanisms work together: (1) 34 legitimate "hard-negative" template families (`templates_legit.txt`) and 154 hand-written legit seeds containing bank, OTP, courier, BESCOM, and police-advisory vocabulary; (2) a $\pm 40$-character negation guard (`_negated()` in `rules.py`) that skips payment/OTP/link matches near `"never"`, `"do not"`, `"kabhi nahi"`, `"ಬೇಡ"`; and (3) excluding `AUTHORITY_IMPERSONATION` from `HIGH_RISK` tactics in `fuse()`.

### 18. What happens when the user enters weak evidence, empty text, or emoji-only strings?
`ScamShield.analyze()` checks `not text or not re.search(r"\w", text)` and immediately returns `SAFE` (`0.0`) with a note (`"Empty input."` or `"No words found (emoji/symbols only)."`). When a message has weak/borderline evidence ($p \in [0.30, 0.79]$ or $h \ge 2$), `fuse()` routes it to `SUSPICIOUS` rather than `SAFE`. Even for `SAFE`, `ADVICE_EN` and `ADVICE_KN` are still appended (`DECISIONS.md` #11).

### 19. What are the main false positives and false negatives observed in error analysis?
In `reports/RESULTS.md` §4 (`error_notes.json`):
- **False negatives:** Threat-only first-contact scams with no payment/link/secrecy request (`h0011` -> `SAFE`), or customs-duty scams using legitimate-sounding vocabulary (`h0037` -> `SAFE`), plus unseen paraphrases (`"Supreme Court notice"` -> rescued to `SUSPICIOUS` by fusion).
- **False positives:** ALL-CAPS family messages mentioning `"POLICE CAME TO OUR HOUSE"` (`t02123` -> `SUSPICIOUS`) because uppercase noise occurred heavily in scam training text.

### 20. Why did you use template-based explanations instead of an LLM (like GPT or Gemma)?
Generative LLMs add heavy CPU latency/memory overhead and can hallucinate legal claims or wrong helpline numbers. Deterministic English and Kannada templates (`src/scamshield/explain/generator.py`) run in `< 1 ms`, are 100% auditable, scale wording carefully (`"very likely"` vs. `"warning signs"`), and guarantee that *"Digital arrest does not exist in Indian law... Report at 1930 or cybercrime.gov.in"* always appears.

### 21. What is the difference between your tactic spans and LIME / Occlusion word importance?
Tactic spans are **supervised/lexicon concept highlights** mapping phrases to 8 human-meaningful manipulation categories (`AUTHORITY_IMPERSONATION`, `PAYMENT_DEMAND`, etc.). Occlusion and LIME (`src/scamshield/explain/attribution.py`) are **post-hoc black-box feature attributions** measuring which individual whitespace words push the actual 50/50 ensemble probability up or down.

### 22. Why does the entity risk checker (`entities.py`) not change the verdict or probability?
`entities.py` was added in v2 as a display-only layer (`DECISIONS.md` #23) so that all reported benchmark numbers in `reports/RESULTS.md` remain strictly valid for the ML + fusion pipeline, while still surfacing high-risk URLs (look-alike domains like `amaz0n`, `.apk`, shorteners, Levenshtein $\le 2$ typosquatting), foreign numbers, and UPI IDs in the UI.

### 23. How does the Live Call feature (`#/live`) work without sending audio to the cloud?
In `app/static/live.js` and `mic-worklet.js`, the browser captures 16 kHz mono audio locally, applies an energy-based Voice Activity Detector (cutting at $\ge 600$ ms silence or max $7$ s), and streams `float32` PCM frames over a local WebSocket (`/ws/live`) to FastAPI (`live.py`). `faster-whisper` transcribes each chunk on the laptop CPU using the last 200 characters as prompt context, and re-runs `ScamShield.analyze()` on the cumulative transcript.

### 24. Why did `src/scamshield/models/` have to be reconstructed locally?
The repository's `.gitignore` had an unanchored `models/` pattern instead of `/models/`, which caused Git to ignore `src/scamshield/models/` as well as the root `models/` weights directory. While the trained weights (`baseline.joblib` and `joint_heads_and_encoder.pt`) were distributed via GitHub release `models-v1`, the Python source files under `src/scamshield/models/` were missing from GitHub; `decode.py` and `joint.py` were reconstructed from the checkpoint schema and `pipeline.py` interfaces, while the training scripts (`baseline.py`, `train_transformer.py`) remain absent.

### 25. Why were cased tokens sensitive to ALL-CAPS noise?
`google/muril-base-cased` preserves character casing (`do_lower_case=False`). When `noise.py` converts an entire message to `ALL_CAPS`, familiar lowercase/mixed-case words split into unfamiliar uppercase WordPiece sub-tokens, reducing MuRIL's confidence (`t00093`) or falsely elevating risk (`t02123`).

### 26. How fast is ScamShield at runtime, and why is cold startup ~50 seconds?
Single-message CPU inference averages **64.72 ms** (`TF-IDF+LR`: `2.93 ms`, `Rules`: `0.20 ms`, `MuRIL`: `59.96 ms`; `metrics_eval.json`). Cold server startup takes ~50 s on CPU because loading the 950 MB `joint_heads_and_encoder.pt` checkpoint into memory happens once during FastAPI `lifespan` startup.

### 27. What happens if the transformer fails to load or audio dependencies are missing?
`ScamShield` gracefully degrades (`pipeline.py`): if `models/transformer/` is missing or fails to load, it falls back to `baseline:tfidf-logreg+rules` (or `rules-only`). Similarly, `audio_enabled()` returns `False` if `faster-whisper` is absent or `SCAMSHIELD_AUDIO=0`, disabling only audio endpoints while keeping text and XAI analysis fully operational.

### 28. What are the single highest-priority improvements needed before real-world deployment?
First, restore `baseline.py` and `train_transformer.py` and fix `.gitignore` (`/models/`). Second, collect a consent-based, anonymised real Indian scam/legitimate dataset with multi-reviewer annotation (especially native Devanagari and Kannada scripts). Third, benchmark `faster-whisper` against IndicWhisper using real Hindi/Kannada call audio WER, and conduct native-speaker human evaluations of the Kannada explanations.
