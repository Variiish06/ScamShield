# ScamShield: Complete Beginner-to-Viva Project Guide

*A self-contained, code-grounded guide for presenting and defending **ScamShield: Explainable Multilingual Detection of Code-Mixed Indian Scams**.*  
*Every file path, function name, hyperparameter, dataset count, and evaluation metric below comes directly from the repository files and verified test runs.*

---

## 1. The Project in 60 Seconds

**What it does:** ScamShield is an offline, CPU-runnable web application and API that checks suspicious text messages (SMS or WhatsApp) and call audio/recordings in **English, Hindi, Kannada, and code-mixed Hinglish/Kanglish**. Instead of returning only a binary "Spam / Not Spam" label, it outputs:
1. A three-level **verdict**: `SCAM`, `SUSPICIOUS`, or `SAFE`, plus a scam probability (`0%`–`100%`).
2. A **scam category** (one of 10 classes, such as `digital_arrest`, `kyc_bank_fraud`, or `legitimate`).
3. **Highlighted manipulation tactics**: the exact words pressuring the user (for example, pretending to be police, demanding secrecy, or asking for money).
4. **Offline link, phone, and UPI risk checks** (flagging look-alike domains, shorteners, `.apk` links, or UPI IDs).
5. A plain-language **explanation in English and Kannada** that always ends with the official Indian cyber-fraud advice (`1930` and `cybercrime.gov.in`).

**Who it is for:** Everyday Indian citizens—especially elderly or less tech-savvy users—who receive intimidating calls or messages in mixed Indian languages and need clear evidence *why* a message is dangerous before transferring money.

**One concrete before/after example (verified live via `ScamShield.analyze()` in `src/scamshield/pipeline.py`):**
- **Input message (`src/scamshield/api/examples.py`, Example #1):**  
  `"Main CBI officer Ajay Singh bol raha hoon. Aapke Aadhaar se money laundering ho rahi hai. Skype call par bane rahiye, kisi ko phone mat kijiye. Verification ke liye 3 lakh RBI safe account me transfer karo."`
- **Actual system output (`ensemble:google/muril-base-cased+tfidf-logreg+rules`, latency `178.8 ms`):**
  - **Verdict & Probability:** `SCAM` (`0.9545` → `95%`)
  - **Category:** `digital_arrest`
  - **Highlighted Tactic Spans:** `"officer Ajay Singh"` (`AUTHORITY_IMPERSONATION`), `"money laundering"` (`FEAR_LEGAL_CONSEQUENCE`), `"phone mat kijiye"` (`ISOLATION_SECRECY`), `"Verification"` (`AUTHORITY_IMPERSONATION`), `"RBI safe account"` (`PAYMENT_DEMAND`)
  - **Entity Risk:** `"3 lakh"` (`amount`, `low`)
  - **English Explanation:** *"This message is very likely a digital-arrest scam (scam risk 95%). It threatens arrest, legal action or exposure, demands money or a fee and asks you to keep it secret or stay on the call. Real police or CBI never question or 'arrest' anyone over a video call, and never ask for money. Digital arrest does not exist in Indian law. Never transfer money during a call. Report at 1930 or cybercrime.gov.in."*
  - **Kannada Explanation:** *"ಈ ಸಂದೇಶವು ಬಹುಶಃ ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆ ಆಗಿದೆ (ವಂಚನೆಯ ಅಪಾಯ 95%)..."* (followed by the Kannada translation of the tactics, tip, and `1930` / `cybercrime.gov.in` advice).

---

## 2. The Problem

### Digital-Arrest and Code-Mixed Scams
In a "digital arrest" scam, callers pretend to be officers from the CBI, Narcotics Control Bureau (NCB), Enforcement Directorate (ED), Mumbai or Delhi Police, Customs, or TRAI. They claim a parcel in the victim's name contains drugs or their Aadhaar is tied to money laundering, order them to stay on a Skype/WhatsApp video call without telling family members, and coerce them into transferring savings to an alleged "RBI safe account". Related frauds arrive by SMS or WhatsApp: fake KYC-blocking alerts, electricity disconnection threats, Telegram "like videos" job scams, fake stock-tip groups, KBC lotteries, and sextortion blackmail.

Public figures cited in the project's Phase-I report context highlight the scale of the harm:
- Parliamentary information from PIB / Ministry of Home Affairs reported **1,23,672 incidents** and **₹1,935.51 crore** in losses in 2024 for digital-arrest and related cybercrime categories (explicitly a **combined reported category**, not digital-arrest alone) `[VERIFY: exact Parliamentary question number and PIB URL]`.
- *The News Minute* (13 December 2024) reported that Karnataka residents lost **₹109 crore** to digital-arrest scams in 2024 with only **₹9.45 crore** recovered, and that **480 of 641** Karnataka digital-arrest cases occurred in Bengaluru (about **₹42.4 crore**) `[VERIFY: exact article author and URL]`.
- Official I4C / NCRP advisories stress that **"digital arrest" does not exist in Indian law** and advise citizens to call **1930** or report at **cybercrime.gov.in**.

### Why Simple Keyword Filters Fail
1. **Sequential persuasion, not single words:** Scams work by combining multiple tactics—authority + fear + secrecy + urgency + payment—across sentences.
2. **No explanation:** Blocking or marking a message "Spam" without showing *which* phrases are manipulative does not persuade a panicked victim on a call.

### Why Code-Mixing (`Hinglish`, `Kanglish`) Is Hard
Real Indian messages rarely stay in clean textbook English. People mix English nouns (`Aadhaar`, `parcel`, `video call`, `OTP`) into Hindi or Kannada grammar typed in Latin letters:
- Hinglish: `"Aapka Aadhaar money laundering case me hai, kisi ko mat batana"`
- Kanglish: `"Nimma hesarinalli FedEx parcel alli drugs sikkide, yarigu helabedi"`
- Plus native Devanagari (`सीबीआई`, `ओटीपी`) and Kannada (`ಸಿಬಿಐ`, `ಪಾವತಿಸಿ`) scripts, typos, ALL CAPS, and informal spellings (`nahi` / `nhi` / `nai`, `karo` / `kro`, `maadi` / `madi`).

### Why Hard Negatives Matter
Legitimate messages often contain the exact same scary words as scams:
- **Genuine bank OTP SMS:** Mentions `HDFC Bank`, `Rs 2,340`, and `OTP`, followed by `"Do not share this OTP with anyone"` (advice, not theft).
- **Police awareness advisory:** Explicitly mentions `"Bengaluru Police"` and `"Digital arrest does not exist in Indian law"` while telling people to report at `1930` or `cybercrime.gov.in`.
- **Family messages:** `"Amma, ivattu police mane ge bandidru passport verification ge"` mentions `"police"` at home.

If a detector lacks hard-negative training examples and negation awareness, it flags real OTPs and police warnings as scams.

---

## 3. NLP Concepts Explained From Scratch

### 3.1 Tokenisation and WordPiece
Computers cannot read raw sentences directly; **tokenisation** splits text into smaller pieces (tokens) and turns each piece into an integer ID. **WordPiece** is a sub-word tokeniser used by BERT-style models: common words stay whole (`"police"`), while rare, code-mixed, or misspelled words split into smaller chunks (`"disconnect"` → `"dis"`, `"##connect"`). This keeps the vocabulary size manageable (`197,285` tokens in MuRIL) without losing unknown words.  
*Tiny example:* `"digital arrest"` → `["digital", "arrest"]`; `"maadabedi"` → `["ma", "##ada", "##bed", "##i"]`.  
*Where it is used in this project:* `AutoTokenizer` loaded from `models/transformer/tokenizer.json` and called inside `JointPredictor.predict()` in `src/scamshield/models/joint.py` (with `max_len=128` and `return_offsets_mapping=True`).

### 3.2 TF-IDF and Character N-Grams
**TF-IDF** (Term Frequency–Inverse Document Frequency) turns a message into a vector of numbers measuring how important each word or character sequence is: terms that appear often in one message but rarely across all messages get high weights. **Character n-grams** slide a small window of $n$ characters across words (for example, `char_wb` of length 2 to 5). Even if someone misspells `"nahi"` as `"nhi"` or `"transfer"` as `"trf"`, overlapping character chunks still match.  
*Tiny example:* Character 3-grams of `"karo"` inside word boundaries include `" ka"`, `"kar"`, `"aro"`, `"ro "`.  
*Where it is used in this project:* `models/baseline.joblib` (inspected directly: `FeatureUnion` combining `TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), min_df=2, sublinear_tf=True)` and `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)`), evaluated in `src/scamshield/pipeline.py` (`_baseline`) and `src/scamshield/evaluate.py` (`baseline_preds`).

### 3.3 Logistic Regression
**Logistic Regression** is a linear classifier that multiplies each TF-IDF feature weight by a learned number, adds them up, and passes the sum through an S-shaped sigmoid (or softmax) curve to produce a probability between `0` and `1`. Despite "regression" in the name, it is a classification model. It is fast (~3 ms per message on CPU) and naturally outputs probabilities.  
*Tiny example:* Words like `"safe account"` get positive weights pushing toward `1.0` (`SCAM`), while `"do not share"` gets negative weights pushing toward `0.0` (`SAFE`).  
*Where it is used in this project:* `LogisticRegression(C=5.0, class_weight='balanced', max_iter=3000)` inside `models/baseline.joblib` (`verdict` and `category` pipelines), loaded in `ScamShield.__init__()` in `src/scamshield/pipeline.py`.

### 3.4 Transformers and BERT
A **Transformer** is a neural network built on **self-attention**, meaning every word in a sentence can look at every other word at once to understand context (for example, knowing `"OTP"` next to `"Do not share"` is safe, whereas `"OTP"` next to `"enter now"` is dangerous). **BERT** (Bidirectional Encoder Representations from Transformers) reads text both left-to-right and right-to-left simultaneously. Instead of counting isolated words like TF-IDF, BERT builds a contextual vector for each token.  
*Tiny example:* In `"RBI safe account"`, `"safe"` near `"RBI"` and `"transfer"` gets a different contextual vector than `"safe"` in `"This message looks safe"`.  
*Where it is used in this project:* `JointModel` in `src/scamshield/models/joint.py` wraps a 12-layer BERT architecture (`models/transformer/config.json`, `hidden_size=768`, `12` attention heads).

### 3.5 MuRIL
**MuRIL** (Multilingual Representations for Indian Languages) is Google's BERT model pre-trained on 17 Indian languages—including English, Hindi, and Kannada—alongside **transliterated (romanised)** text like Hinglish and Kanglish. Because standard English BERT barely knows `"nimma"` or `"bataiye"`, MuRIL starts with built-in representations across native and Latin-script Indian text.  
*Tiny example:* MuRIL has seen both `"गिरफ्तार"` (Devanagari) and `"giraftar"` / `"arrest"` during pre-training.  
*Where it is used in this project:* `google/muril-base-cased` is the encoder inside `models/transformer/joint_heads_and_encoder.pt` (`meta.json`), wrapped by `JointModel` and `JointPredictor` in `src/scamshield/models/joint.py`.

### 3.6 Fine-Tuning
Pre-trained models like MuRIL know general Indian language grammar, not scam detection. **Fine-tuning** continues training the pre-trained model for a few passes (**epochs**) on a smaller labelled dataset (`train.jsonl`, `2,268` messages) so its weights adapt to scam verdicts, categories, and tactic spans. Because the starting encoder already knows language, fine-tuning needs far less data than training from scratch—though too few epochs or narrow templates can cause style over-fitting.  
*Tiny example:* Taking a general reader (MuRIL) and giving it 2,268 Indian scam/safe flashcards so it learns what `"digital arrest"` implies.  
*Where it is used in this project:* Fine-tuned for 3 epochs on CPU (`batch_size=8`, `lr=5e-5`), recorded in `reports/train_log_transformer.json` and `DECISIONS.md` (#8, #15). *(Note: the training script itself is missing from GitHub; see Section 13.)*

### 3.7 Multi-Task Learning with Three Heads
Instead of training three separate 950 MB MuRIL models (one for verdict, one for category, one for tactic highlights), **multi-task learning** runs the message through **one shared encoder** and attaches three small linear output layers (**heads**) on top. During training, all three losses are summed so one shared representation serves all three tasks, cutting CPU memory and inference latency (~60 ms instead of ~180 ms).  
*Tiny example:* One kitchen (shared MuRIL encoder) preparing three dishes at once: `SCAM/SAFE` (`verdict_head`), scam type (`category_head`), and word highlights (`token_head`).  
*Where it is used in this project:* `JointModel` (`self.encoder`, `self.verdict_head`, `self.category_head`, `self.token_head`) in `src/scamshield/models/joint.py`.

### 3.8 The `[CLS]` Token
Every BERT/MuRIL input starts with a special dummy token called **`[CLS]`** (Classification). Because self-attention lets `[CLS]` attend to every word in the message, its final `768`-number output vector (`last_hidden_state[:, 0, :]`) acts as a summary vector of the whole message. Message-level classifiers sit on top of `[CLS]`.  
*Tiny example:* Input tokens `["[CLS]", "Main", "CBI", "officer", ..., "[SEP]"]` → `[CLS]` vector feeds `verdict_head` and `category_head`.  
*Where it is used in this project:* `cls_out = seq_out[:, 0, :]` inside `JointModel.forward()` in `src/scamshield/models/joint.py`.

### 3.9 BIO Tagging for Spans
To highlight exact phrases inside a sentence, **BIO tagging** assigns one tag per token: **`B-X`** (*Beginning* of tactic `X`), **`I-X`** (*Inside* continuation of tactic `X`), or **`O`** (*Outside* any tactic). With 8 tactics, there are $1 + (2 \times 8) = 17$ possible BIO tags.  
*Tiny example:* `"transfer"` (`B-PAYMENT_DEMAND`), `"to"` (`I-PAYMENT_DEMAND`), `"RBI"` (`I-PAYMENT_DEMAND`), `"account"` (`I-PAYMENT_DEMAND`), `"now"` (`O`).  
*Where it is used in this project:* `token_head` (`768 -> 17` outputs in `models/transformer/meta.json`) and `decode_bio_word_spans()` in `src/scamshield/models/decode.py`, which maps sub-word BIO tags back to whole words and character `[start, end, label]` spans.

### 3.10 Macro-F1 vs. Accuracy
**Accuracy** is simply the percentage of total predictions that are right. It can mislead when one class is much bigger than others (for instance, predicting `"legitimate"` on everything when 50% of messages are legitimate looks 50% accurate while missing 100% of scams). **Macro-F1** computes the F1 score for *each class separately* and takes their unweighted average, so rare classes (`utility_disconnection`, `kannada_script`) count equally with large classes.  
*Tiny example:* If 90% of messages are `SAFE` and a useless model always says `SAFE`, accuracy is `90%` (`0.90`), while Macro-F1 is only `~0.47` because `SCAM` F1 is `0.0`.  
*Where it is used in this project:* `cls_metrics()` in `src/scamshield/metrics.py` and reported across `reports/metrics_eval.json` and `reports/RESULTS.md`.

### 3.11 Precision, Recall, and F1
- **Precision:** Out of everything the model flagged as `SCAM` (or a tactic span), how much was actually a scam? High precision = few false alarms.
- **Recall:** Out of all actual scams (or gold spans) in the test set, how many did the model catch? High recall = few missed scams.
- **F1:** The harmonic mean of Precision and Recall: $F_1 = \frac{2PR}{P+R}$. It only stays high when *both* precision and recall are good.  
*Tiny example:* On `hand_test`, MuRIL alone (`P(scam) >= 0.5`) had `1.000` precision (`0` false alarms on `154` legit messages) but only `0.500` recall (`82` of `164` scams missed).  
*Where it is used in this project:* `cls_metrics()` and `span_metrics()` in `src/scamshield/metrics.py` (computing both **exact-match** span F1 and **partial-overlap** span F1).

### 3.12 Confusion Matrix
A **confusion matrix** is a grid where each row is the true (**gold**) label and each column is what the model **predicted**. Numbers on the main diagonal are correct predictions; off-diagonal numbers show *exactly* which classes are being confused with which.  
*Tiny example:* In `reports/metrics_eval.json` (`hand_test`, `Ensemble` model-only), the verdict confusion matrix is `[[154, 0], [80, 84]]` — meaning `154` `SAFE` messages were all right, while `80` `SCAM` messages were wrongly predicted `SAFE` before the fusion rule rescued `66` of them.  
*Where it is used in this project:* `confusion_matrix()` in `src/scamshield/metrics.py`, plotted as 12 PNGs in `reports/figures/` by `plot_cm()` in `src/scamshield/evaluate.py`.

### 3.13 Ensemble Averaging
An **ensemble** combines predictions from multiple different models so one model's strengths cover another's blind spots. ScamShield averages the scam probabilities (`0.5 * P_MuRIL + 0.5 * P_TFIDF`) and category probabilities from TF-IDF+LR and MuRIL.  
*Tiny example:* If MuRIL gives `0.16` on a short Hinglish scam (`h0014`) and TF-IDF gives `0.78`, the 50/50 ensemble gives `0.47`, letting the fusion rule rescue it to `SUSPICIOUS`.  
*Where it is used in this project:* `ScamShield._classify()` and `p_scam_batch()` in `src/scamshield/pipeline.py`, and `ensemble_preds()` in `src/scamshield/evaluate.py`.

### 3.14 Probability Thresholds
Models output a continuous probability like `0.44` or `0.83`. A **probability threshold** is the cutoff used to turn that number into a decision (`SCAM`, `SUSPICIOUS`, or `SAFE`). Choosing `0.80` for confident `SCAM` and `0.30` (with tactic evidence) for `SUSPICIOUS` avoids missing borderline scams while preventing weak probabilities from causing false alarms.  
*Tiny example:* `0.95 >= 0.80` → `SCAM`; `0.43` with 2 tactics → `SUSPICIOUS`; `0.01 < 0.30` → `SAFE`.  
*Where it is used in this project:* `T_SCAM = 0.80`, `T_SUSP = 0.50`, `T_LOW = 0.30` in `fuse()` (`src/scamshield/pipeline.py`).

### 3.15 Negation Handling
Keywords alone cannot tell `"share your OTP"` apart from `"never share your OTP"`. **Negation handling** checks a window of nearby words around a pattern match for negation cues (`never`, `do not`, `don't`, `kabhi nahi`, `maadabedi`, `ಬೇಡ`, `नहीं`) and suppresses the trigger when negated.  
*Tiny example:* `"Do not share this OTP with anyone"` contains `"share"` and `"OTP"`, but the negation window sees `"Do not"` and skips `PERSONAL_INFO_REQUEST`.  
*Where it is used in this project:* `NEG` regex and `_negated()` ($\pm 40$-character sentence window) in `src/scamshield/tactics/rules.py` (tested by `test_rules_respect_negation()` in `tests/test_pipeline.py`).

### 3.16 Occlusion and LIME Explanations
Unlike rule highlights, **Occlusion** and **LIME** explain *why the black-box ML ensemble* gave its scam probability:
- **Occlusion:** Deletes one word at a time and checks how much $P(\text{scam})$ drops (`weight = p_full - p_without_word`). Positive weight = word pushes toward `SCAM`.
- **LIME** (Local Interpretable Model-agnostic Explanations): Generates `160` random subsets of words, scores all `160` perturbed texts with the real ensemble, and fits a weighted linear Ridge regression model; its coefficients are the word weights, and $R^2$ measures how faithfully the linear fit mimics the ensemble locally.  
*Tiny example:* Removing `"sbi-yono-pan.cc/update"` drops $P(\text{scam})$ by `+0.246`, showing it is the strongest scam trigger in that SMS.  
*Where it is used in this project:* `explain_words()` in `src/scamshield/explain/attribution.py`, served at `POST /explain/words` (`src/scamshield/api/app.py`).

### 3.17 ASR with Whisper
**ASR** (Automatic Speech Recognition) converts spoken audio into text. **Whisper** is a multilingual speech-to-text transformer. `faster-whisper` runs Whisper using CTranslate2 with `int8` compression so a `small` model works offline on a laptop CPU and auto-detects English, Hindi, or Kannada.  
*Tiny example:* `scam_digital_arrest_en.wav` → `"Hello, I am calling from the CBI cyber crime branch..."` → fed into the normal text pipeline.  
*Where it is used in this project:* `transcribe()` and `transcribe_array()` in `src/scamshield/asr/transcribe.py` (called by `POST /analyze/audio`, `WS /ws/live`, and `POST /whatsapp/webhook`).

### 3.18 Voice Activity Detection (VAD)
When listening to a live call, **Voice Activity Detection (VAD)** separates speech from silence/background noise so audio is sent in meaningful utterances rather than mid-word chunks. ScamShield uses a simple RMS energy threshold in the browser (`mic-worklet.js` + `live.js`) that tracks background noise and flushes an audio chunk after $\ge 600\text{ ms}$ of silence (after $\ge 700\text{ ms}$ of speech, or at $7,000\text{ ms}$ max).  
*Tiny example:* Caller pauses for 0.6 s after `"You are under digital arrest."` → browser sends that sentence immediately instead of waiting for the call to end.  
*Where it is used in this project:* `onFrame()` in `app/static/live.js` (and `vad_filter=True` inside `faster-whisper` in `src/scamshield/asr/transcribe.py`).

### 3.19 WebSocket Streaming
Standard HTTP (`POST`) waits for the whole request to finish before returning one reply. A **WebSocket** (`ws://` or `wss://`) keeps a persistent two-way connection open between the browser and FastAPI so the browser can stream binary audio utterances one by one and receive live transcript segments and updated verdicts after every sentence.  
*Tiny example:* Browser sends `{"type": "start"}` → streams binary `float32` PCM frames → server sends back `{"type": "segment", "verdict": ...}` after each pause → `{"type": "stop"}` → `{"type": "final"}`.  
*Where it is used in this project:* `live()` at `@router.websocket("/ws/live")` in `src/scamshield/api/live.py` and `openSocket()` in `app/static/live.js`.

---

## 4. The Data

Because no public dataset existed for code-mixed Indian digital-arrest and financial scams with tactic spans (`data/DATASET_CARD.md`), the team built a deterministic synthetic + seed corpus (`seed = 42`) in `src/scamshield/data/build_dataset.py`.

```mermaid
flowchart TD
    T["81 Template Families: 47 scam + 34 legit (templates_*.txt)"] --> S["Slot Fill + 45% Span-Preserving Noise (slots.py, noise.py)"]
    S --> SP["assign_splits(): Stratified Family-Level Split"]
    SP --> TR["train.jsonl: 51 families, 2,268 rows"]
    SP --> VA["val.jsonl: 15 families, 700 rows"]
    SP --> TE["test.jsonl: 15 families, 696 rows"]
    SD["318 Hand-Written Seeds (seeds_scam.txt, seeds_legit.txt)"] --> HT["hand_test.jsonl: 318 rows (no slots, no noise)"]
    TR --> V["validate.py -> all.jsonl (3,982 rows, 9,703 spans, 0 leakage)"]
    VA --> V
    TE --> V
    HT --> V
```
*Caption: Dataset generation and family-level splitting pipeline in `src/scamshield/data/build_dataset.py` and `validate.py`.*

### How It Was Built
1. **Template families (`templates_scam_1.txt`, `templates_scam_2.txt`, `templates_legit.txt`):** Each `@fam` block represents one scenario written by hand in 2–5 language variants (`en`, `hi-en`, `kn-en`, `hi`, `kn`). Parsing the files via `load_templates()` gives **47 scam families + 34 legitimate hard-negative families = 81 total families** *(Note: `README.md` says "48 scam", whereas the actual template files contain 47 scam families).*
2. **Inline `[[CODE|phrase]]` markup:** Phrases carrying a tactic are wrapped directly in the template, e.g., `[[P|transfer {amt} to the RBI safe account {acct}]]`. `parse_markup()` and `segments_to_example()` strip the brackets and record exact character `[start, end, TACTIC]` offsets automatically.
3. **Slot filling (`slots.py`):** Generates `52` unique examples per scam family (`N_PER_SCAM_FAMILY = 52`) and `36` per legitimate family (`N_PER_LEGIT_FAMILY = 36`) using fictional Indian names, banks, agencies, Indian-grouped `₹` amounts, case IDs, UPI IDs, and non-working look-alike URLs.
4. **Span-preserving noise (`noise.py`):** Applied to ~45% of template examples (`rng.random() < 0.45`): typos (`20%` Latin), SMS shortening (`15%`, e.g., `karo->kro`, `nahi->nhi`, `maadi->madi`), punctuation removal (`12%`), ALL CAPS (`10%`), lowercase (`8%`), and emojis (`14%`). Because noise runs per `(text, tactic)` segment, character offsets remain exact.
5. **Hand-written test set (`seeds_scam.txt`, `seeds_legit.txt`):** `318` independently written messages (`164` scam, `154` legitimate) with manually marked spans, never slot-filled or noised, forming `hand_test.jsonl`.
6. **Family-level splits (`assign_splits()`):** Whole template families go to a single split (`51 train / 15 val / 15 test`), stratified by category (`k = max(1, round(0.15 * n))`). Because some categories only have 4 families, forcing at least 1 family into `val` and 1 into `test` yields a ~57% / 18% / 18% example split instead of 70/15/15. **Why this prevents leakage:** no scenario wording or family template seen in `test` ever appears in `train`, so `test` measures generalisation to unseen scam scenarios rather than memorized slot names. `validate.py` verifies 0 span errors, 0 duplicate IDs, 0 family leakage, and 0 identical texts across splits.

### Label Schema (`src/scamshield/data/schema.py`)
- **10 Categories (`CATEGORIES`):** `digital_arrest`, `kyc_bank_fraud`, `utility_disconnection`, `job_task_scam`, `investment_trading`, `lottery_prize`, `sextortion_blackmail`, `courier_customs`, `other_scam`, `legitimate`.
- **8 Tactics (`TACTICS`, `CODE_TO_TACTIC`):** `AUTHORITY_IMPERSONATION` (`A`), `URGENCY_THREAT` (`U`), `ISOLATION_SECRECY` (`I`), `PAYMENT_DEMAND` (`P`), `PERSONAL_INFO_REQUEST` (`K`), `SUSPICIOUS_LINK_OR_APP` (`L`), `TOO_GOOD_TO_BE_TRUE` (`G`), `FEAR_LEGAL_CONSEQUENCE` (`F`).

### Real Counts Computed Directly From `data/processed/*.jsonl`

| Split | Families | Total (`n`) | `SCAM` | `SAFE` | Spans | Noisy | `english` | `hinglish` | `kanglish` | `hindi_devanagari` | `kannada_script` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `train.jsonl` | 51 | 2,268 | 1,404 | 864 | 5,274 | 615 | 675 | 703 | 729 | 91 | 70 |
| `val.jsonl` | 15 | 700 | 520 | 180 | 1,828 | 227 | 193 | 221 | 207 | 38 | 41 |
| `test.jsonl` | 15 | 696 | 520 | 176 | 2,040 | 207 | 207 | 195 | 228 | 31 | 35 |
| `hand_test.jsonl` | 318 | 318 | 164 | 154 | 561 | 0 | 132 | 80 | 72 | 17 | 17 |
| **`all.jsonl`** | **399** | **3,982** | **2,608** | **1,374** | **9,703** | **1,049** | **1,207** | **1,199** | **1,236** | **177** | **163** |

*(Tactic totals across `all.jsonl` = `9,703`: `AUTHORITY_IMPERSONATION` 1,865; `PAYMENT_DEMAND` 1,545; `URGENCY_THREAT` 1,534; `SUSPICIOUS_LINK_OR_APP` 1,212; `TOO_GOOD_TO_BE_TRUE` 1,003; `FEAR_LEGAL_CONSEQUENCE` 1,001; `PERSONAL_INFO_REQUEST` 937; `ISOLATION_SECRECY` 606.)*

### One Real Example Record From Each Split
- **`train.jsonl` (`t01470`, `kanglish`, `kyc_bank_fraud`, family `kyc_pan_update`, noise `[]`):**  
  Text: `"PAN update illadiddare nimma Kotak Bank account suspend aagutte. t.me/earnfast_jobs click maadi, PAN, Aadhaar mattu net-banking password haaki. Ivattu kone dina."`  
  Spans: `[[29, 39, "AUTHORITY_IMPERSONATION"], [65, 95, "SUSPICIOUS_LINK_OR_APP"], [97, 142, "PERSONAL_INFO_REQUEST"], [144, 160, "URGENCY_THREAT"]]`
- **`val.jsonl` (`t01284`, `kanglish`, `job_task_scam`, family `job_youtube_like`, noise `["sms_short", "all_caps"]`):**  
  Text: `"MANE ALLI KULITU DINAKKE ₹200 SAMPADISI! YOUTUBE VIDEOS LIKE MADI, TELEGRAM GROUP JOIN AAGI SBI-KYC-UPDATE.IN/LOGIN. START MADALU ₹299 REGISTRATION KODI. 5 SEATS MAATRA ULIDIDE."`  
  Spans: `[[0, 39, "TOO_GOOD_TO_BE_TRUE"], [67, 115, "SUSPICIOUS_LINK_OR_APP"], [117, 152, "PAYMENT_DEMAND"], [154, 176, "URGENCY_THREAT"]]`
- **`test.jsonl` (`t01223`, `hinglish`, `job_task_scam`, family `job_review_task`, noise `[]`):**  
  Text: `"Hi Ramesh, Amazon ka part-time job: products rate karo aur roz ₹200 plus commission pao. WhatsApp par message karo pan-update-gov.in.co/verify. Higher tasks ke liye ₹200 deposit karo."`  
  Spans: `[[59, 87, "TOO_GOOD_TO_BE_TRUE"], [89, 142, "SUSPICIOUS_LINK_OR_APP"], [144, 182, "PAYMENT_DEMAND"]]`
- **`hand_test.jsonl` (`h0014`, `hinglish`, `digital_arrest`, family `seed_14`, source `seed`, noise `[]`):**  
  Text: `"Aap abhi digital arrest me hain. Kamre ka darwaza band rakhiye, family ko mat bataiye. Police aapko dekh rahi hai."`  
  Spans: `[[9, 23, "FEAR_LEGAL_CONSEQUENCE"], [33, 85, "ISOLATION_SECRECY"], [87, 113, "AUTHORITY_IMPERSONATION"]]`

---

## 5. The Models, One by One

### 5.1 TF-IDF + Logistic Regression (`models/baseline.joblib`)
- **Hyperparameters (inspected directly from `models/baseline.joblib`):** Two scikit-learn `Pipeline` objects (`verdict` and `category`), each with `FeatureUnion([("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)), ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b\w+\b"))])` followed by `LogisticRegression(C=5.0, class_weight="balanced", max_iter=3000)`.
- **Input / Output:** Raw message string → `p_scam` (`verdict.predict_proba`) and 10-class `category_probs` (`category.predict_proba`). No spans.
- **Why chosen:** Fast (`2.93 ms` mean CPU latency in `reports/metrics_eval.json`), calibrated probabilities, and character 2–5-grams handle spelling variations in Hinglish/Kanglish.
- **What it gets wrong:** On `test` (unseen template families), category macro-F1 drops to `0.3517` (`0.000` on 5 unseen categories) and `kannada_script` verdict macro-F1 is `0.470` (`reports/metrics_eval.json`). On `hand_test`, it makes `15` false alarms out of `154` legitimate messages (`reports/metrics_eval.json`).

### 5.2 Multilingual Rule Lexicon (`src/scamshield/tactics/rules.py`)
- **Hyperparameters / Rules:** `LEXICON` dictionary of Unicode regexes (`re.I | re.U`) across 8 tactics in English, Hinglish, Kanglish, Devanagari, and Kannada script. `detect_tactics()` extends partial matches to full word boundaries, suppresses `NEGATION_SENSITIVE` tactics (`PAYMENT_DEMAND`, `PERSONAL_INFO_REQUEST`, `SUSPICIOUS_LINK_OR_APP`) if `NEG` matches within $\pm 40$ chars (`_negated()`), and resolves overlaps greedily by longest span then `PRIORITY`.
- **Input / Output:** Text string → list of non-overlapping `Span(start, end, label, text)`.
- **Why chosen:** Deterministic, ultra-fast (`0.20 ms` mean in `reports/metrics_eval.json`), and catches explicit Indian-language manipulation phrases even when the neural model is uncertain.
- **What it gets wrong:** Exact span F1 is low (`0.233–0.257`) because rules match cue phrases rather than full clauses. Also, the same team wrote both `rules.py` and `hand_test`, making rule span scores (`0.7334`) optimistic (`reports/PROJECT_REPORT.md`).

### 5.3 Joint MuRIL Model (`models/transformer/` & `src/scamshield/models/joint.py`)
- **Hyperparameters (from `models/transformer/config.json`, `meta.json`, `reports/train_log_transformer.json`, `DECISIONS.md` #8, #15):** Base checkpoint `google/muril-base-cased` (12 layers, 12 attention heads, `hidden_size=768`, `vocab_size=197,285`), `max_len=128`, `batch_size=8`, `lr=5e-5` (heads 20x higher per `DECISIONS.md`), CPU-trained for `3` epochs (~`17.3–17.5 min/epoch`; Run 1 with `bs=16, lr=3e-5` was abandoned after Epoch 1 gave `0.0` span F1). Three linear heads: `verdict_head(768 -> 2)` on `[CLS]`, `category_head(768 -> 10)` on `[CLS]`, `token_head(768 -> 17)` on token states.
- **Input / Output:** Tokenised text (`max_len=128`) → `p_scam`, `category_probs`, and word-level BIO `spans` (`decode_bio_word_spans()` takes each word's first sub-word tag and drops spans `< 3` chars).
- **Why chosen:** Pre-trained on 17 Indian languages including romanised Hinglish/Kanglish; sharing one encoder halves CPU inference (`59.96 ms` mean in `reports/metrics_eval.json`).
- **What it gets wrong:** Over-fit the template style in 3 CPU epochs: on `hand_test` (`n=318`), it produced `0` false alarms on `154` legitimate texts, **but missed 82/164 scams** (verdict macro-F1 `0.7282` vs. TF-IDF's `0.9118`). Sensitive to ALL-CAPS casing because `muril-base-cased` is cased (`reports/error_notes.json`).

### 5.4 Hierarchical Category Decoding (`hierarchical_category()` in `src/scamshield/models/decode.py`)
- **How it works:** If `is_scam` is `False`, returns `"legitimate"`. Otherwise, ignores `"legitimate"` and returns the scam class with the highest probability among the 9 scam categories.
- **Why chosen:** Flat 10-class prediction over-predicted `"legitimate"` (the largest class in training) on unfamiliar scam wording (`val` flat category macro-F1 improved from `0.1813` to `0.2058` hierarchical in `reports/metrics_baseline.json`; `DECISIONS.md` #6).
- **What it gets wrong:** Still confuses overlapping scenarios (e.g., courier scams with drugs → `digital_arrest`; deposit-based investment scams → `job_task_scam`).

### 5.5 Rules-First Span Merge (`merge_spans()` in `src/scamshield/pipeline.py`)
- **How it works:** Takes `rule_spans` first, then adds `model_spans` from MuRIL only where they do not overlap any rule span, sorted by character offset.
- **Why chosen:** Rules outperformed MuRIL on validation partial-overlap span F1 (`0.8071` in `metrics_baseline.json` vs. `0.6098` in `train_log_transformer.json`) and avoided split phrases like `"kisi" ISOLATION + "ko mat batana" FEAR` (`DECISIONS.md` #19).

---

## 6. The Fusion Rule (`fuse(p, h)`)

Inside `src/scamshield/pipeline.py` (lines 31–43):
```python
HIGH_RISK = {"URGENCY_THREAT", "ISOLATION_SECRECY", "PAYMENT_DEMAND", "PERSONAL_INFO_REQUEST",
             "SUSPICIOUS_LINK_OR_APP", "TOO_GOOD_TO_BE_TRUE", "FEAR_LEGAL_CONSEQUENCE"}
T_SCAM, T_SUSP, T_LOW = 0.80, 0.50, 0.30

def fuse(p_scam: float, tactics: List[str]) -> str:
    h = len(set(tactics) & HIGH_RISK)
    if p_scam >= T_SCAM or (p_scam >= T_SUSP and h >= 2):
        return "SCAM"
    if p_scam >= T_SUSP or h >= 2 or (p_scam >= T_LOW and h >= 1):
        return "SUSPICIOUS"
    return "SAFE"
```

```mermaid
flowchart TD
    IN["Inputs: p = P_ensemble(scam), h = count of distinct HIGH_RISK tactics"] --> C1{"p >= 0.80 OR (p >= 0.50 AND h >= 2)?"}
    C1 -- Yes --> S1["SCAM"]
    C1 -- No --> C2{"p >= 0.50 OR h >= 2 OR (p >= 0.30 AND h >= 1)?"}
    C2 -- Yes --> S2["SUSPICIOUS (Needs Review)"]
    C2 -- No --> S3["SAFE"]
```
*Caption: Decision flow of `fuse(p_scam, tactics)` in `src/scamshield/pipeline.py`.*

**Line-by-line explanation:**
- Line 6 (`h = len(set(tactics) & HIGH_RISK)`): Counts how many *distinct* high-risk tactics were detected, intentionally **excluding `AUTHORITY_IMPERSONATION`** (because real banks, couriers, and police advisories name authorities legitimately).
- Lines 7–8: Return `SCAM` only if the ML ensemble is strongly confident ($p \ge 0.80$) **or** moderately confident ($p \ge 0.50$) *and* backed by at least 2 distinct high-risk tactics.
- Lines 9–10: Return `SUSPICIOUS` ("Needs Review") if the model is borderline ($p \ge 0.50$), **or** rules see $\ge 2$ high-risk tactics regardless of $p$, **or** $p \ge 0.30$ with $\ge 1$ high-risk tactic.
- Line 11: Otherwise return `SAFE`.

**Why `SUSPICIOUS` exists:** Forcing a binary `SCAM`/`SAFE` choice causes dangerous false reassurance when a message uses rare Kannada script or unfamiliar wording (like `examples.py #4`, where model $p = 0.2353$ but $h = 2$, so fusion raises it to `SUSPICIOUS`).  
**Why rules never decide `SCAM` alone:** Even if $h \ge 2$ triggers, `fuse()` caps a pure rule-only escalation at `SUSPICIOUS` unless the ML model also assigns $p \ge 0.50$. This prevents regex false positives on educational advisories from triggering false `SCAM` alarms.

### Five Worked Numeric Examples (Verified by Running `fuse()`)

| Case | `p_scam` | `tactics` | `h` (distinct `HIGH_RISK`) | Branch Triggered | Output |
|---|---|---|---|---|---|
| 1. High probability + tactics | `0.95` | `['AUTHORITY_IMPERSONATION', 'FEAR_LEGAL_CONSEQUENCE', 'ISOLATION_SECRECY', 'PAYMENT_DEMAND']` | `3` | `p >= 0.80` | `SCAM` |
| 2. Moderate probability + 2 tactics | `0.62` | `['PAYMENT_DEMAND', 'URGENCY_THREAT']` | `2` | `p >= 0.50 and h >= 2` | `SCAM` |
| 3. Moderate probability, authority only | `0.55` | `['AUTHORITY_IMPERSONATION']` | `0` | `p >= 0.50` (not `SCAM` since `h < 2`) | `SUSPICIOUS` |
| 4. Low-moderate probability + 1 tactic | `0.35` | `['PAYMENT_DEMAND']` | `1` | `p >= 0.30 and h >= 1` | `SUSPICIOUS` |
| 5. Low probability, authority only | `0.21` | `['AUTHORITY_IMPERSONATION']` | `0` | Else | `SAFE` |

---

## 7. The Explanation Layer

1. **Bilingual Template Explainer (`explain()` in `src/scamshield/explain/generator.py`):** Builds 2–4 deterministic sentences in both English (`explanation_en`) and Kannada (`explanation_kn`). Certainty phrasing adapts to the verdict (`"very likely"` only when `verdict == "SCAM"` and $p \ge 0.80$; `"likely ... shows several scam warning signs"` when fusion escalated a moderate score; `"shows warning signs"` for `SUSPICIOUS`). It inserts up to 3 prioritised tactics (`TACTIC_ORDER`), a category-specific safety tip (`CATEGORY_TIP`), and always appends `ADVICE_EN` and `ADVICE_KN` (`1930` / `cybercrime.gov.in`).
   - **Why no LLM:** LLMs are slow on CPU and can hallucinate legal claims or alter helpline numbers. Templates run in $< 1\text{ ms}$ and are 100% auditable (`DECISIONS.md` #11, #20).
2. **Offline Entity Risk Checker (`extract_entities()` in `src/scamshield/risk/entities.py`):** Regex + string checks (no internet lookups) extract URLs, UPI IDs (35 handles), phone numbers, emails, and amounts. URLs are rated `official` (42 allow-listed Indian bank/gov domains), `high` (14 shorteners, raw IPv4, `.apk`, brand names after homoglyph decoding `0->o, 1->l, 3->e, 4->a, 5->s, 7->t, 8->b, rn->m`, or Levenshtein distance $\le 2$ typosquatting), `medium` (26 risky TLDs, `http://`, multi-hyphen/numeric domains), or `low`. Helplines (`1930`, `112`, `100`, `14422`, `1800111109`) are `official`; foreign numbers (`+`/non-`91`) and UPI IDs are `medium`. **Display-only:** does not change `verdict` (`DECISIONS.md` #23).
3. **Occlusion & LIME Word Importance (`explain_words()` in `src/scamshield/explain/attribution.py`):** Splits text into whitespace units (capped at `MAX_UNITS = 60`), queries `ScamShield.p_scam_batch()` directly on the 50/50 ensemble, and returns per-word weights (`occlusion`: $n+1$ calls; `lime`: `LIME_SAMPLES = 160`, cosine kernel width `0.25`, `Ridge(alpha=1.0)` with faithfulness $R^2$).

---

## 8. End-to-End Walkthrough (Real Pipeline Execution)

### Walkthrough A: Hinglish Digital-Arrest Scam (`examples.py #1`)
Input: `"Main CBI officer Ajay Singh bol raha hoon. Aapke Aadhaar se money laundering ho rahi hai. Skype call par bane rahiye, kisi ko phone mat kijiye. Verification ke liye 3 lakh RBI safe account me transfer karo."`

| Stage | Function / File | Real Observed Output |
|---|---|---|
| 1. Input guard & normalise | `ScamShield.analyze()` (`pipeline.py`) | Strip whitespace; length `206 <= 2000`; word chars present → proceed (`notes: []`). |
| 2. TF-IDF + LR baseline | `_baseline()` (`models/baseline.joblib`) | `p_scam = 0.9221`; top category `digital_arrest` (`0.7282`). |
| 3. Joint MuRIL | `JointPredictor.predict()` (`joint.py`) | `p_scam = 0.9868`; top category `digital_arrest` (`0.9338`); 5 spans (`CBI officer Ajay Singh`, `se money laundering ho rahi hai.`, `kisi ko phone mat kijiye.`, `Verification`, `3 lakh RBI safe account me transfer karo.`). |
| 4. Multilingual rules | `detect_tactics()` (`rules.py`) | 4 spans: `officer Ajay Singh` (`AUTHORITY`), `money laundering` (`FEAR`), `phone mat kijiye` (`ISOLATION`), `RBI safe account` (`PAYMENT`). |
| 5. Ensemble & Span Merge | `_classify()`, `merge_spans()` (`pipeline.py`) | `p_scam = (0.9221 + 0.9868) / 2 = 0.9545`. Rules-first merge keeps the 4 rule spans + adds MuRIL's non-overlapping `'Verification'` (`AUTHORITY`). |
| 6. Fusion rule | `fuse()` (`pipeline.py`) | `tactics = ['AUTHORITY_IMPERSONATION', 'FEAR_LEGAL_CONSEQUENCE', 'ISOLATION_SECRECY', 'PAYMENT_DEMAND']`, `h = 3`. Since `0.9545 >= 0.80` → **`SCAM`**. |
| 7. Hierarchical category | `hierarchical_category()` (`decode.py`) | Top ensemble probs: `digital_arrest` (`0.8310`), `legitimate` (`0.0612`), `kyc_bank_fraud` (`0.0244`). Since `verdict != "SAFE"` → **`digital_arrest`**. |
| 8. Entity risk check | `extract_entities()` (`entities.py`) | `[{'type': 'amount', 'text': '3 lakh', 'risk': 'low'}]`, `worst: 'low'`. |
| 9. Bilingual explanation | `explain()` (`generator.py`) | `"This message is very likely a digital-arrest scam (scam risk 95%)..."` + EN & KN 1930 advice. |
| 10. API response & XAI | `POST /analyze/text`, `POST /explain/words` | JSON returned in `178.8 ms`. Optional occlusion (`38` calls, `3,727.0 ms`) ranked `'Verification'` (`+0.0193`), `'karo.'` (`+0.0167`), `'money'` (`+0.0129`) highest. |

### Walkthrough B: Hard-Negative Genuine Bank OTP (`examples.py #6`)
Input: `"482913 is your OTP for transaction of Rs 2,340 at Amazon. Valid for 10 minutes. Do not share this OTP with anyone. - HDFC Bank"`

| Stage | Real Observed Output |
|---|---|
| TF-IDF + LR & MuRIL | Baseline `p_scam = 0.0271` (`legitimate` `0.9298`); MuRIL `p_scam = 0.0018` (`legitimate` `0.9854`, `0` spans). |
| Rule lexicon + negation guard | `_negated()` **skips** `"Do not share this OTP with anyone"`. Only `'Amazon'` and `'HDFC Bank'` match as `AUTHORITY_IMPERSONATION`. |
| Ensemble & `fuse()` | `p_scam = 0.0144`; `h = 0` (`AUTHORITY_IMPERSONATION` excluded from `HIGH_RISK`) → **`SAFE`**. |
| Post-fusion cleanup (`pipeline.py`) | Since `verdict == "SAFE"`, `spans` and `tactics` are cleared to `[]` so bank names are not highlighted as scams. `risk` marks `'Rs 2,340'` (`amount`, `low`). Latency: `140.8 ms`. |

---

## 9. The Code Tour

### Folder Tree & Recommended Reading Order
Start reading in this order: (1) `src/scamshield/data/schema.py` → (2) `src/scamshield/tactics/rules.py` → (3) `src/scamshield/pipeline.py` → (4) `src/scamshield/models/joint.py` & `decode.py` → (5) `src/scamshield/explain/generator.py` & `attribution.py` → (6) `src/scamshield/risk/entities.py` → (7) `src/scamshield/api/app.py` & `live.py` → (8) `app/static/app.js` & `live.js`.

```text
ScamShield/
├── README.md, DECISIONS.md, PROGRESS.md   # Architecture, 24 design decisions, milestone logs
├── requirements.txt, run.ps1, run.sh      # Pinned 20 packages + Windows/POSIX task runners
├── app/static/
│   ├── index.html, style.css, fonts/      # Offline 5-view SPA, 3 themes (Light/Dark/Projector), bundled WOFF2 fonts
│   ├── app.js                             # Vanilla JS router, text/audio analysis, XAI bars, Results loader
│   └── live.js, mic-worklet.js            # 16 kHz AudioWorklet, energy VAD, /ws/live WebSocket client
├── data/
│   ├── DATASET_CARD.md                    # Dataset statistics & limitations
│   ├── processed/*.jsonl                  # train (2,268), val (700), test (696), hand_test (318), all (3,982)
│   └── samples/audio/*.wav                # 3 pyttsx3 TTS clips (10.98 s, 12.40 s, 20.69 s)
├── models/                                # Downloaded from GitHub release models-v1
│   ├── baseline.joblib                    # Pickled TF-IDF + LogisticRegression (verdict & category)
│   └── transformer/                       # MuRIL config.json, meta.json, tokenizer, joint_heads_and_encoder.pt
├── reports/
│   ├── RESULTS.md, metrics_eval.json      # Full evaluation metrics, latency, 15 error analyses
│   ├── metrics_baseline.json, train_log_transformer.json, error_notes.json, figures/*.png
├── src/scamshield/
│   ├── pipeline.py                        # ScamShield class, ensemble averaging, fuse(), merge_spans(), analyze()
│   ├── evaluate.py, metrics.py            # Offline benchmark runner + accuracy/macro-F1/span P/R/F1
│   ├── download_models.py                 # Downloads models-v1 zip from GitHub Releases
│   ├── api/ (app.py, live.py, whatsapp.py, schemas.py, examples.py, serve.py)
│   ├── asr/transcribe.py                  # faster-whisper small int8 file & array transcription
│   ├── data/ (schema.py, build_dataset.py, slots.py, noise.py, validate.py, make_card.py, templates_*.txt, seeds_*.txt)
│   ├── explain/ (generator.py, attribution.py)
│   ├── models/ (decode.py, joint.py)      # Reconstructed locally (see Section 13)
│   ├── risk/entities.py                   # Offline URL, phone, UPI, email, amount checker
│   └── tactics/rules.py                   # Multilingual regex lexicon + negation guard
└── tests/ (conftest.py, test_data.py, test_pipeline.py, test_api.py, test_features.py)  # 45 tests
```

### FastAPI Endpoints (`src/scamshield/api/app.py`, `live.py`, `whatsapp.py`)
- `GET /health` → `{"status": "ok", "model_used": "...", "audio_enabled": bool}`
- `GET /examples` → returns the 8 demo messages from `examples.py`
- `GET /samples` → lists `.wav` files in `data/samples/audio/`
- `GET /metrics` → returns `reports/metrics_eval.json` (minus `errors`)
- `POST /analyze/text` → runs `get_pipeline().analyze(req.text)`
- `POST /explain/words` → runs `explain_words()` (`occlusion` or `lime`)
- `POST /analyze/audio` → transcribes uploaded audio (max 25 MB) via `transcribe()`, then runs `analyze()`
- `POST /whatsapp/webhook` → Twilio webhook accepting text/voice note and returning TwiML XML
- `WS /ws/live` → bidirectional live-call streaming endpoint

### Frontend Views (`app/static/index.html`, `app.js`, `live.js`)
- `#/check` (**Message**): 8-example dropdown, 2,000-char box, verdict card, highlighted spans + margin notes, EN/ಕನ್ನಡ tabs, entity table, Occlusion/LIME buttons.
- `#/live` (**Live call**): mic or recorded-sample replay, live transcript timeline, hang-up red alarm on `SCAM`, proportional verdict strip.
- `#/upload` (**Recording**): drag-and-drop audio upload (`POST /analyze/audio`).
- `#/how` (**How it works**) & `#/results` (**Results**): pipeline explanation and live `/metrics` dashboard with confusion matrix images.

### Live-Call WebSocket Flow (`app/static/live.js`, `mic-worklet.js`, `src/scamshield/api/live.py`)

```mermaid
sequenceDiagram
    participant B as Browser (live.js + AudioWorklet)
    participant S as FastAPI (/ws/live)
    participant W as faster-whisper + ScamShield
    B->>S: JSON {"type": "start", "language": "auto"}
    S->>W: Load Whisper model (first time only)
    S-->>B: JSON {"type": "ready"}
    loop Each speech utterance (>700 ms speech, >=600 ms silence, <=7 s)
        B->>S: Binary float32 PCM (16 kHz mono)
        S->>W: transcribe_array(audio, prompt=last_200_chars)
        W-->>S: transcript text + language
        S->>W: pipeline.analyze(cumulative_transcript)
        S-->>B: JSON {"type": "segment", text, transcript, result}
    end
    B->>S: JSON {"type": "stop"}
    S-->>B: JSON {"type": "final", transcript, result}
```
*Caption: Real-time browser-to-server streaming protocol for `/ws/live` (`app/static/live.js` and `src/scamshield/api/live.py`).*

---

## 10. How to Run It

All commands run from `ScamShield/` (`run.ps1` on Windows, `run.sh` / `Makefile` on macOS/Linux):
- **Fresh install + model download:** `.\run.ps1 setup` (creates `.venv`, installs CPU `torch==2.14.1` and `requirements.txt`, including `faster-whisper==1.2.1` and `av==15.1.0` needed for `/analyze/audio` and `/ws/live`) → `.\run.ps1 models` (downloads `ScamShield-models.zip` into `models/`).
- **Start web server:** `.\run.ps1 app` (opens `http://localhost:8000`; cold startup ~50 s on CPU; set `SCAMSHIELD_NO_BROWSER=1` to suppress browser launch or `SCAMSHIELD_AUDIO=0` to disable Whisper).
- **Run tests:** `.\run.ps1 test` (runs `pytest -q tests`). Verified inside `.venv`: **`45 passed in 48.14s`**.
- **Regenerate dataset:** `.\run.ps1 data` (`build_dataset` + `validate`).
- **Run evaluation:** `.\run.ps1 eval` (`python -m scamshield.evaluate`, rewrites `reports/RESULTS.md`, `metrics_eval.json`, and `reports/figures/*.png`).
- **Retraining note:** `.\run.ps1 train` calls `scamshield.models.baseline` and `scamshield.models.train_transformer`, which are missing from upstream git (`.gitignore` issue).

---

## 11. Results, Explained Simply

All numbers below come directly from `reports/metrics_eval.json`, `reports/metrics_baseline.json`, and `reports/train_log_transformer.json`.

### Table A: Verdict, Pipeline Flagged, and Category Scores (`reports/metrics_eval.json`)

| Test Set | System | Model-Only Verdict Acc | Model-Only Verdict Macro-F1 | Pipeline Flagged Acc (+ Fusion) | Pipeline Flagged Macro-F1 | Hierarchical Category Acc / Macro-F1 |
|---|---|---|---|---|---|---|
| `test` ($n=696$) | TF-IDF + LR | 0.9066 | 0.8722 | 0.9310 | 0.8990 | 0.5029 / 0.3517 |
| `test` ($n=696$) | MuRIL (joint) | **0.9224** | **0.9056** | 0.9871 | 0.9830 | 0.5244 / 0.4331 |
| `test` ($n=696$) | **Ensemble (50/50)** | **0.9224** | **0.9056** | **0.9971** | **0.9962** | **0.5761 / 0.4691** |
| `hand_test` ($n=318$) | TF-IDF + LR | **0.9119** | **0.9118** | 0.9371 | 0.9366 | **0.7987 / 0.7403** |
| `hand_test` ($n=318$) | MuRIL (joint) | 0.7421 | 0.7282 | 0.9057 | 0.9054 | 0.6447 / 0.3530 |
| `hand_test` ($n=318$) | **Ensemble (50/50)** | 0.7484 | 0.7356 | **0.9497** | **0.9497** | 0.6950 / 0.5223 |

*(Note: Standalone `rules-only` verdict accuracy: **Not evaluated** in `metrics_eval.json`. Audio ASR WER and formal human evaluation of explanations: **Not evaluated**.)*

### Table B: Tactic Spans, Per-Language (`hand_test`, Ensemble), and CPU Latency (`reports/metrics_eval.json`)

| Tactic Span Detector | `test` Exact F1 / Partial F1 | `hand_test` Exact F1 / Partial F1 |
|---|---|---|
| Rules (regex lexicon) | 0.2573 / 0.7609 | 0.2332 / 0.7334 |
| MuRIL token classifier | **0.3613** / 0.6772 | **0.2651** / 0.5083 |
| **Hybrid (rules + MuRIL)** | 0.2726 / **0.7688** | 0.2389 / **0.7352** |

| `hand_test` Language ($n$) | Ensemble Verdict Acc / Macro-F1 | Ensemble Flagged Acc | Ensemble Category Macro-F1 |
|---|---|---|---|
| `english` (132) | 0.864 / 0.860 | 0.962 | 0.656 |
| `hinglish` (80) | 0.650 / 0.635 | 0.963 | 0.431 |
| `kanglish` (72) | 0.639 / 0.609 | 0.931 | 0.376 |
| `hindi_devanagari` (17) | 0.882 / 0.871 | 0.941 | 0.374 |
| `kannada_script` (17) | 0.647 / 0.510 | 0.882 | 0.212 |

**CPU Latency (`n=100` `hand_test` messages, `metrics_eval.json`):** Rules `0.20 ms` (`p95: 0.28`), TF-IDF+LR `2.93 ms` (`p95: 4.14`), MuRIL `59.96 ms` (`p95: 101.73`), Full Ensemble Pipeline `64.72 ms` (`p95: 102.69`). Training log (`train_log_transformer.json`): Epoch 1 loss `4.132`, Epoch 2 `1.927`, Epoch 3 `0.994` (`val_score` improved `0.3859 -> 0.5014 -> 0.6050`).

### The Three Key Empirical Stories
1. **Story (a) — MuRIL beat TF-IDF on unseen template scenarios (`test`):** On `test` (`n=696`), MuRIL outperformed TF-IDF in verdict macro-F1 (`0.9056` vs. `0.8722`) and category macro-F1 (`0.4331` vs. `0.3517`), showing better generalisation across unseen topics written in the template style.
2. **Story (b) — TF-IDF beat MuRIL on hand-written messages (`hand_test`):** On independently written messages (`n=318`), TF-IDF achieved `0.9118` verdict macro-F1 (`0.7403` category) while MuRIL fell to `0.7282` (`0.3530` category), missing `82/164` scams alone (`0` false alarms). Three CPU epochs on template data caused MuRIL to over-fit template style, while character n-grams remained robust to phrasing variation.
3. **Story (c) — Ensemble + Fusion recovered most of the gap (with a transparency caveat):** Averaging probabilities 50/50 and adding `fuse()` raised `hand_test` flagged accuracy to **`94.97%`** (`150/164` scams caught, `2/154` legitimate false alarms). However, because the 50/50 ensemble was chosen **after** inspecting `hand_test` (MuRIL scored marginally higher on `val`), `hand_test` ensemble numbers are not a clean held-out estimate (`RESULTS.md`).

**Error Analysis Patterns (`reports/error_notes.json`, 97 ensemble errors on `hand_test`, 295 on `test`):** (1) unseen formal phrasing (`"Supreme Court notice"`) lowered $P(\text{scam})$ until fusion rescued them to `SUSPICIOUS`; (2) threat-only first contacts without payment/link/secrecy (`h0011`) slipped through as `SAFE`; (3) genuine brands (`BESCOM`, `customs duty`) pulled scores toward `SAFE`; (4) scenario overlap confused `courier_customs` with `digital_arrest` and `investment_trading` with `job_task_scam`; (5) `ALL_CAPS` noise broke cased MuRIL WordPiece tokens, causing both misses (`t00093`) and 1 false alarm (`t02123`).

---

## 12. Proposal vs. Delivered

- **Built as planned:** 10 categories + 8 tactics, leak-free family splits, TF-IDF+LR, multilingual rule lexicon with negation guard, 3-head joint MuRIL encoder, `SCAM`/`SUSPICIOUS`/`SAFE` triage, bilingual EN/KN UI & explanations, CPU-only execution, per-language evaluation.
- **Dropped or replaced:** Linear SVM baseline (**dropped**; LR gave calibrated probabilities), IndicBERT (**dropped**; CPU budget spent on MuRIL), IndicWhisper (**replaced** by `faster-whisper` `small` int8), React (**replaced** by zero-build Vanilla JS), SQLite (**dropped**; stateless privacy-preserving backend), real consented messages & two-reviewer annotation (**dropped**; 100% synthetic/seed corpus), audio WER & human explanation evaluation (**Not evaluated**).
- **Built beyond the proposal (v2):** Real-time speaker-mic **Live Call** WebSocket + VAD (`#/live`), post-hoc **Occlusion & LIME** word attribution (`/explain/words`), offline **URL/phone/UPI/amount risk checker** (`entities.py`), **Twilio WhatsApp webhook** (`/whatsapp/webhook`), and a **3-theme offline UI** with bundled fonts and `/metrics` dashboard.

---

## 13. Limitations and Honest Answers

| Weakness | Why It Exists | What We Would Do Next |
|---|---|---|
| Synthetic & AI-assisted templates | No public code-mixed Indian scam span dataset existed; collecting real messages raised PII/consent hurdles. | Collect consent-based, anonymised real SMS/WhatsApp/call transcripts with two-reviewer IAA. |
| Optimistic rule spans on `hand_test` | Same authors wrote `seeds_scam.txt` and `rules.py`. | Have independent annotators label held-out real messages. |
| MuRIL over-fit template style | Trained only 3 CPU epochs (~52 min) on 2,268 template rows; `google/muril-base-cased` is cased. | Train longer on GPU with paraphrastic & case-robust augmentation; benchmark IndicBERT/XLM-R. |
| Post-hoc ensemble selection | 50/50 ensemble was chosen after seeing `hand_test` (`val` slightly favoured MuRIL alone). | Lock model selection strictly on a diverse non-template validation set. |
| Low category macro-F1 | Small number of families per category (`4–10`), plus real scenario overlap (`courier` vs `digital_arrest`). | Merge overlapping entry-point labels or collect more distinct scenario families per category. |
| Small native-script share | Only `4.4%` Devanagari (`177`) and `4.1%` Kannada (`163`) in `all.jsonl`. | Expand native-script templates and test IndicTrans2/back-translation augmentation. |
| Missing training scripts in git | `.gitignore` had unanchored `models/`, hiding `src/scamshield/models/` from GitHub. | Fix `.gitignore` to `/models/` and restore `baseline.py` and `train_transformer.py` (inference `decode.py`/`joint.py` were reconstructed locally). |
| ASR WER & human eval unmeasured | Only 3 `pyttsx3` TTS WAVs exist (`10.98–20.69 s`); no native-speaker user study run. | Measure WER on real Hindi/Kannada call audio (`faster-whisper` vs IndicWhisper) and run user comprehension tests. |

---

## 14. Viva Preparation

### 30 Likely Viva Questions (First Person Plural)
1. **Why did you pick MuRIL over standard BERT or XLM-R?** Because MuRIL (`google/muril-base-cased`) was pre-trained on 17 Indian languages including romanised/transliterated text, which matches our Hinglish and Kanglish inputs.
2. **Why did MuRIL lose to TF-IDF on `hand_test`?** After 3 CPU epochs on synthetic templates, MuRIL over-fitted the template phrasing and missed 82/164 hand-written scams, whereas character 2–5-grams generalised across informal spellings.
3. **Why is the ensemble fixed at 50/50 instead of learned weights?** We fixed `0.5/0.5` by hand (`DECISIONS.md` #14) so we would not tune hyperparameters on `hand_test`, though choosing the ensemble after seeing `hand_test` is a limitation we state openly.
4. **Why did you use synthetic data instead of scraping real scams?** No public span-annotated code-mixed Indian scam dataset existed, and real victim messages carry severe privacy risks; synthetic slots let us test cleanly with zero PII.
5. **How did you prevent data leakage?** `assign_splits()` splits whole template families (`51 train / 15 val / 15 test`), and `validate.py` verifies zero family overlap and zero identical texts across all splits.
6. **Why is your split 57/18/18 instead of 70/15/15?** Some categories have only 4 template families, and putting at least 1 family each into `val` and `test` leaves 2/4 (`50%`) for `train`, shifting the overall ratio to ~57/18/18.
7. **Why is category macro-F1 low (`0.469` on `test`, `0.522` ensemble on `hand_test`)?** Holding out whole families leaves few training scenarios per category, and real scams overlap—courier scams lead into digital arrest, and investment scams mimic task-job deposits.
8. **Why did you skip Linear SVM and IndicBERT?** Logistic Regression already gave calibrated probabilities for our fusion thresholds, and MuRIL alone took ~52 minutes for 3 CPU epochs, leaving no CPU budget to fine-tune IndicBERT.
9. **Why `faster-whisper` instead of IndicWhisper?** `faster-whisper` (`small`, int8) installs cleanly across OSes, runs offline on CPU with auto language ID, and supports prompt-conditioned streaming chunks; benchmarking IndicWhisper WER is future work.
10. **What does `SUSPICIOUS` mean?** It is a "Needs Review" triage tier produced only at inference by `fuse()` when model probability or tactic evidence is moderate, preventing false reassurance without triggering false `SCAM` alarms.
11. **Why do rules never decide `SCAM` on their own?** Rules can fire on awareness advisories or news; capping rule-only escalation at `SUSPICIOUS` prevents hard-negative false alarms.
12. **Why exclude `AUTHORITY_IMPERSONATION` from `HIGH_RISK` tactics?** Real banks (`HDFC`), couriers (`FedEx`), and police advisories legitimately name authorities, so naming an authority is not high-risk on its own.
13. **How does your negation guard work?** `_negated()` checks a $\pm 40$-character sentence window around payment/OTP/link matches for cues like `"never"`, `"do not"`, `"kabhi nahi"`, or `"ಬೇಡ"`, skipping `"Do not share this OTP"`.
14. **Why BIO tagging instead of just listing tactic names?** BIO token tagging locates exact character spans (`[start, end, label]`) so the UI can highlight the manipulative clauses directly inside the message.
15. **Why decode BIO tags at the word level?** Sub-word WordPiece decoding split single words across two labels; taking each word's first sub-word tag and dropping spans `< 3` chars keeps highlights clean (`DECISIONS.md` #16).
16. **Why do rules come first in `merge_spans()`?** Rules beat MuRIL on `val` partial span F1 (`0.807` vs. `0.610`), so MuRIL fills only non-overlapping gaps.
17. **Why is exact span F1 (`0.23–0.36`) much lower than partial F1 (`0.73–0.77`)?** Gold spans mark full clauses while rules match shorter trigger phrases; partial overlap reflects whether the right manipulative phrase is highlighted.
18. **What is hierarchical category decoding and why use it?** When the message is safe we output `"legitimate"`; when flagged we pick the top *scam* class, fixing the flat head's bias toward predicting `"legitimate"` on unfamiliar scams.
19. **Why use templates for explanations instead of an LLM?** Templates add `< 1 ms` latency, never hallucinate legal advice, and guarantee `1930 / cybercrime.gov.in` always appears.
20. **How do Occlusion and LIME differ from tactic spans?** Tactic spans are supervised/lexicon persuasion labels; Occlusion and LIME measure which individual words move the black-box 50/50 ensemble probability.
21. **Does the URL/UPI risk checker change the verdict?** No, it is display-only (`DECISIONS.md` #23) so our `metrics_eval.json` benchmark numbers remain strictly valid for the ML+fusion pipeline.
22. **How does Live Call work offline?** `mic-worklet.js` captures 16 kHz audio, `live.js` cuts utterances on 600 ms pauses and streams float32 PCM over `/ws/live`, and `faster-whisper` transcribes each chunk with the last 200 chars as context.
23. **Why did you choose Vanilla JS over React?** Zero build tools, zero CDN dependencies, tiny offline bundle, and bundled Atkinson Hyperlegible fonts for accessibility.
24. **Why is there no database (SQLite)?** Keeping analysis stateless avoids storing potentially sensitive user messages on disk.
25. **Why did `src/scamshield/models/` have to be reconstructed?** `.gitignore` used `models/` instead of `/models/`, omitting `src/scamshield/models/` from GitHub; we reconstructed `decode.py` and `joint.py` from the checkpoint and pipeline interfaces, and flagged the missing training scripts.
26. **Why did `ALL_CAPS` messages cause errors?** `muril-base-cased` is case-sensitive, so uppercase text fragments familiar words into unusual sub-tokens (`t00093`, `t02123`).
27. **What happens on empty or emoji-only inputs?** `analyze()` returns `SAFE` (`0.0`) immediately with a note and safety advice without calling any ML model.
28. **How fast is inference vs. startup?** Cold startup loads the 950 MB MuRIL checkpoint (~50 s), after which CPU inference averages `64.72 ms` per message (`metrics_eval.json`).
29. **What happens if Whisper or MuRIL is unavailable?** The pipeline degrades to `baseline:tfidf-logreg+rules` (or `rules-only`), and `audio_enabled()` cleanly disables audio endpoints.
30. **What is your next priority if continuing this project?** Restore the training scripts to git, collect consented real data with multi-annotator IAA, train longer on GPU, and benchmark IndicWhisper WER.

### 5 "Trap" Questions (and Safe Answers)
1. **Trap:** *"So your system achieves 95% accuracy on real-world Indian scams?"*  
   **Safe answer:** No—`94.97%` is on our 318-message synthetic/hand-written test set, and the 50/50 ensemble was chosen after seeing that set, so it is an optimistic upper bound rather than real-world accuracy.
2. **Trap:** *"When ScamShield says `SAFE`, is the user guaranteed to be safe?"*  
   **Safe answer:** No—ScamShield is a decision-support triage tool, never proof of safety (`h0011` was missed as `SAFE`), which is why even `SAFE` outputs warn users never to share OTPs or PINs and display `1930 / cybercrime.gov.in`.
3. **Trap:** *"Isn't ScamShield the first explainable multilingual scam detector?"*  
   **Safe answer:** We do not claim priority as the first multilingual or explainable detector; our contribution is combining code-mixed Indian coverage, joint 3-head MuRIL + rule fusion, and bilingual guidance in an offline CPU package.
4. **Trap:** *"Did you evaluate your Whisper audio transcription accuracy (WER) and Kannada explanations with users?"*  
   **Safe answer:** No—neither ASR WER nor formal human evaluation of explanations was conducted; both are explicitly marked "Not evaluated" under Limitations and Future Work.
5. **Trap:** *"Can someone retrain your exact models from GitHub right now?"*  
   **Safe answer:** Not yet from GitHub alone—`.gitignore` accidentally excluded `src/scamshield/models/`. Inference (`decode.py`, `joint.py`) is reconstructed and verified against the `models-v1` weights, while `baseline.py` and `train_transformer.py` remain missing from upstream git.

---

## 15. Glossary
- **ASR:** Automatic Speech Recognition (converting spoken audio to text).
- **BIO Tagging:** Beginning–Inside–Outside token labelling format for extracting contiguous text spans.
- **Code-Mixing:** Blending vocabulary and grammar from two or more languages in one message (e.g., Hinglish, Kanglish).
- **Confusion Matrix:** Grid comparing true (gold) labels against predicted labels per class.
- **`[CLS]` Token:** Special start token in BERT/MuRIL whose output vector summarises the whole sequence.
- **Ensemble:** Combining predictions from multiple models (here, 50/50 MuRIL + TF-IDF+LR).
- **Epoch:** One complete pass over the training dataset (`2,268` examples).
- **Fine-Tuning:** Adapting a pre-trained language model to a specific downstream task.
- **Fusion Rule:** `fuse(p, h)` combining model scam probability `p` and high-risk tactic count `h` into `SCAM`/`SUSPICIOUS`/`SAFE`.
- **Hard Negative:** Legitimate message sharing keywords with scams (e.g., OTP alerts, police advisories).
- **Hierarchical Decoding:** Predicting `"legitimate"` when safe and picking the top scam class only when flagged.
- **Homoglyph:** Substituting look-alike characters in URLs (such as `amaz0n` for `amazon`).
- **LIME:** Model-agnostic explainer fitting a local weighted linear model on randomly masked word subsets.
- **Macro-F1:** Unweighted mean of per-class F1 scores, treating rare and common classes equally.
- **MuRIL:** Google's BERT pre-trained on 17 Indian languages including transliterated text.
- **Occlusion:** Explaining word importance by removing one word at a time and measuring probability drop.
- **Partial-Overlap Span F1:** Span metric crediting a prediction if it has the right tactic label and overlaps the gold span.
- **TF-IDF:** Term Frequency–Inverse Document Frequency weighting of word and character n-grams.
- **VAD:** Voice Activity Detection (detecting speech vs. silence to segment live audio).
- **WebSocket:** Persistent full-duplex browser–server channel used by `/ws/live`.

---

## 16. One-Page Cheat Sheet

- **Key Numbers (verified):**
  - Dataset (`data/processed/all.jsonl`): **3,982** total (`2,268` train / `700` val / `696` test / `318` hand_test), **81** template families (`47` scam + `34` legit), **5** languages, **10** categories, **8** tactics (**9,703** spans).
  - `test` (`n=696`, `metrics_eval.json`): Verdict macro-F1 MuRIL `0.906` vs. TF-IDF `0.872`; Ensemble flagged acc `99.7%`; Category F1 `0.469`; Hybrid span partial F1 `0.769`.
  - `hand_test` (`n=318`, `metrics_eval.json`): Model-only Verdict F1 TF-IDF `0.912` vs. MuRIL `0.728`; Ensemble + fusion flagged acc **`95.0%`** (`150/164` scams, `2/154` false alarms); Category F1 TF-IDF `0.740` / Ensemble `0.522`; Hybrid span partial F1 `0.735`.
  - CPU Latency (`metrics_eval.json`): Ensemble **`64.7 ms`** mean (`p95: 102.7 ms`); TF-IDF `2.9 ms`; MuRIL `60.0 ms`.
  - Tests (`pytest`): **`45 passed in 48.14s`** (in `.venv`).
- **Key File Paths:**
  - `src/scamshield/pipeline.py` (`ScamShield`, `fuse`, `merge_spans`)
  - `src/scamshield/models/joint.py` & `decode.py` (`JointModel`, `JointPredictor`, `hierarchical_category`)
  - `src/scamshield/tactics/rules.py` (`LEXICON`, `_negated`, `detect_tactics`)
  - `src/scamshield/explain/generator.py` & `attribution.py` (`explain`, `explain_words`)
  - `src/scamshield/risk/entities.py` (`extract_entities`)
  - `src/scamshield/api/app.py` & `live.py` (REST + `/ws/live`)
  - `src/scamshield/data/build_dataset.py` & `validate.py`
- **The 5 Sentences If I Forget Everything:**
  1. *"ScamShield detects code-mixed Indian scams offline on a CPU and explains which manipulation tactics are being used in English and Kannada."*
  2. *"We built a leak-free 3,982-message dataset split by template family plus 318 hand-written messages across 10 categories and 8 persuasion tactics."*
  3. *"We combine a character-ngram TF-IDF baseline, a 3-head joint MuRIL transformer, and a negation-guarded regex lexicon through a transparent fusion rule."*
  4. *"Our honest finding is that MuRIL beat TF-IDF on unseen template scenarios, TF-IDF beat MuRIL on hand-written messages, and combining them with fusion reached 95.0% flagged accuracy."*
  5. *"ScamShield is decision support only—it never replaces human judgment and always directs users to call 1930 or report at cybercrime.gov.in."*

---

## Verification Log

Commands executed during the preparation of this document (read-only; no repository code, data, model, or metrics files were modified):

1. **`.venv` Full Test Suite:**
   - Command: `.\.venv\Scripts\python.exe -m pytest -q -W ignore tests` (with `PYTHONPATH=src`)
   - Real output: `45 passed in 48.14s`
2. **Real Pipeline Trace, `fuse()` Checks, & Dataset Sample Extraction:**
   - Command: `.\ScamShield\.venv\Scripts\python.exe trace_explanation.py`
   - Verified `train`/`val`/`test`/`hand_test` JSONL records, all 5 `fuse()` test cases (`0.95/3 -> SCAM`, `0.62/2 -> SCAM`, `0.55/0 -> SUSPICIOUS`, `0.35/1 -> SUSPICIOUS`, `0.21/0 -> SAFE`), and complete end-to-end intermediate values for `SCAM_DIGITAL_ARREST` (`ensemble_p_scam = 0.9545`, `digital_arrest`, `178.8 ms`, occlusion `38` calls in `3,727.0 ms`) and `LEGIT_BANK_OTP` (`ensemble_p_scam = 0.0144`, `SAFE`, `legitimate`, `spans = []`, `140.8 ms`).

### Statements Marked `[VERIFY]`
- `[VERIFY: exact Parliamentary question number and PIB URL]` — PIB / MHA 2024 figures (`1,23,672` incidents; `₹1,935.51 crore` combined category) taken from the user's Phase-I reference summary.
- `[VERIFY: exact article author and URL]` — *The News Minute* (13 Dec 2024) Karnataka digital-arrest figures (`₹109 crore`, `₹9.45 crore` recovered, `480/641` Bengaluru cases `~₹42.4 crore`) taken from the Phase-I reference summary.
- *(Additional unmeasured items explicitly labelled **"Not evaluated"** in Section 11: standalone `rules-only` verdict accuracy, Whisper ASR Word Error Rate (WER), and formal native-speaker human evaluation of explanations; Whisper CPU timings `7–21 s` / `3.5–6 s` appear only as prose in `PROGRESS.md` / `DECISIONS.md` without a saved ASR log.)*
