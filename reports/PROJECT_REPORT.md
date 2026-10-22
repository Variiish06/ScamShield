# Explainable Detection of Digital-Arrest and Financial Scam Messages in Code-Mixed Indian Languages

*Draft project report, NLP Experiential Learning, RVCE Bengaluru (3rd-year CSE). Team: \<names, USNs\>. Guide: \<name\>.*

## Abstract

"Digital arrest" scams, in which fraudsters impersonate CBI, police, customs or RBI officials, hold victims on video
calls and extort "verification" payments, together with related SMS/WhatsApp frauds (fake KYC, electricity
disconnection, task jobs, trading groups, lotteries, sextortion), cause large financial losses in India. These messages
are frequently code-mixed (English with romanized or native-script Hindi and Kannada). We present **ScamShield**, an
offline, CPU-only system that classifies a message or call transcript as SCAM / SUSPICIOUS / SAFE, assigns one of ten
categories, highlights the text spans that carry eight manipulation tactics, and explains the decision in English and
Kannada. Because no public dataset exists, we built a **synthetic, semi-automatically labelled** corpus of ~3,660
template-generated examples (48 scam and 34 legitimate "hard-negative" scenario families in five language variants) plus
a separate set of 318 hand-written messages. We compare a TF-IDF + logistic regression baseline and a regex tactic
lexicon with a jointly fine-tuned MuRIL model (verdict, category and BIO tactic-tagging heads). On unseen template
families MuRIL improves verdict macro-F1 (0.906 vs 0.872) and category macro-F1 (0.433 vs 0.352). On hand-written messages it
under-performs the baseline (verdict macro-F1 0.728 vs 0.912), which shows over-fitting to template style. A fixed 50/50 ensemble with a
rule-based fusion step flags 95.0% of hand-written messages correctly (91.5% scam recall, i.e. 150/164, with 2 false alarms out of
154 legitimate messages). Partial-overlap tactic-span F1 reaches 0.735 for the hybrid (rules + MuRIL) and 0.733 for rules alone on hand-written
text. We discuss the limits of synthetic data honestly.

## 1. Introduction

A typical digital-arrest script runs: *"Your FedEx parcel contained drugs; your Aadhaar is linked to money laundering;
you are under digital arrest, do not disconnect and do not tell anyone; transfer your savings to the RBI safe account
for verification."* Government advisories stress that *digital arrest does not exist in Indian law*, and that
victims should never pay during a call and should report at the 1930 helpline or cybercrime.gov.in. Elderly and less
tech-savvy users are disproportionately targeted.

Automatic detection is difficult for three reasons. (i) **Code-mixing**: "nimma parcel alli drugs sikkide",
"aapka Aadhaar case me hai", plus Devanagari and Kannada script, inconsistent romanization and SMS noise. (ii) **Hard
negatives**: genuine OTP SMS, courier updates, bill reminders, family chats about police visits and even police advisories
*about* digital arrest share the scams' vocabulary. (iii) **Trust**: a bare "spam" label is not persuasive. Users,
especially elderly ones, need to see *which* words are manipulative and *why*, in their language.

Contributions: (1) a reproducible synthetic dataset generator with exact character-level tactic spans, family-level
splits and a hand-written test set; (2) baselines and a joint MuRIL model for verdict, category and tactic spans;
(3) a transparent fusion rule and template-based bilingual (English/Kannada) explanations; (4) an offline web app with
audio input (Whisper) and a WhatsApp bot stub; (5) an honest evaluation including per-language results and error analysis.

## 2. Related work

**Spam and smishing detection.** SMS spam filtering has long been studied with bag-of-words / TF-IDF features and linear
or Naive Bayes classifiers on corpora such as the SMS Spam Collection [1]; these remain strong baselines. Most public
corpora are English and label only spam/ham, without categories or rationales. Work on scam psychology identifies
recurring persuasion principles such as authority, urgency/scarcity, and distraction or isolation [2, 3], which motivate
our tactic taxonomy.

**Code-mixed NLP.** Hindi-English code-mixing on social media was characterised early on by Bali et al. [4]; benchmarks
such as GLUECoS [5] showed that multilingual transformers struggle with code-switched and romanized text. For Kannada,
KanCMD [6] provides code-mixed sentiment and offensive-language data. We found no public dataset of code-mixed
*scam* messages with span annotations.

**Indian-language transformers.** MuRIL [7] is a BERT model pre-trained on 17 Indian languages including
*transliterated* (romanized) text, which makes it a natural fit for Hinglish/Kanglish. IndicBERT [8, 9] and XLM-R [10]
are alternatives; mBERT and XLM-R are common multilingual baselines. We use MuRIL with BIO token classification [11, 12].

**Explainable NLP.** Post-hoc attribution methods such as LIME [13] and SHAP [14] explain classifiers but give noisy,
hard-to-read token scores. Rationale-supervised approaches [15] instead train models to extract human-meaningful
evidence spans. Our tactic spans follow this idea: the "explanation" is a supervised extraction task with named
categories that a lay user can understand.

**Speech.** Whisper [16] provides robust multilingual ASR including Hindi and Kannada; faster-whisper (CTranslate2,
int8) makes it practical on a CPU.

## 3. Dataset

Details and statistics: `data/DATASET_CARD.md`. Summary:

* **Template families.** Each family is one realistic scenario (e.g. *FedEx parcel with drugs*, *RBI safe account*,
  *KYC expiry link*, *Telegram like-video task*, *genuine OTP*, *police passport verification chat*), written by hand
  in English, Hinglish and Kanglish, and for some families also in Devanagari and Kannada script. Tactic phrases are
  marked inline (`[[P|transfer {amt} to the RBI safe account {acct}]]`), so spans are produced automatically.
* **Slot filling and noise.** Names, agencies, amounts (₹, Indian digit grouping), case numbers, UPI ids, links,
  phone numbers etc. are sampled with a fixed seed. 45% of examples get noise (typos, ALL CAPS, SMS shortening, dropped
  punctuation, emojis), applied per segment so offsets remain exact.
* **Splits.** Whole families are assigned to train/val/test, stratified by category, so the template test measures
  generalisation to *unseen scenarios* (2,268 / 700 / 696 examples; 57/18/18 rather than 70/15/15 because there are only
  4–10 families per scam category). A **hand-written test set** of 318 independently written messages (164 scam,
  154 legitimate) is never augmented.
* **Validation.** A validator checks every span's offsets against its stored substring, label consistency, duplicate
  ids, family leakage and identical texts across splits (0 problems).

**Honesty note.** The data is synthetic and semi-automatically labelled. It was written by the project team with an AI
coding assistant, based on publicly described scam patterns. Its diversity is far below real traffic.

## 4. Methodology

**Baselines.** (a) TF-IDF over character 2–5-grams (char_wb) and word 1–2-grams, with class-balanced logistic regression,
trained separately for verdict and category. (b) A rule-based tactic detector: per-tactic regular expressions in English,
romanized Hindi/Kannada and native scripts (e.g. `kisi ko mat …`, `yarigu helabedi`, `ಹೇಳಬೇಡಿ`), with a negation guard
so that advice such as "never share your OTP" is not flagged as an information request. Overlapping matches are
resolved greedily by length.

**Joint MuRIL model.** One `google/muril-base-cased` encoder with three linear heads: verdict (2 classes) and category
(10) on the [CLS] vector, and a BIO tagger (17 tags) on every token. Character spans are mapped to WordPiece tokens through
the tokenizer's offset mapping; at inference, tags are decoded at word level (each word takes its first sub-word's tag)
to avoid fragmented spans. The loss is the sum of the three cross-entropies. Training: AdamW, encoder lr 5e-5 (heads 20×),
batch 8, max length 128, linear warm-up/decay, 3 epochs on CPU (~17.5 min/epoch), with the best epoch selected on
validation (mean of verdict F1, category F1 and span F1).

**Hierarchical category decoding.** The flat category head over-predicts `legitimate` for unseen scam scenarios, so at
inference the category is the best *scam* category when the verdict is SCAM, otherwise `legitimate`.

**Ensemble and fusion.** The runtime model averages MuRIL and TF-IDF probabilities (fixed 0.5/0.5). Displayed spans are
rule spans plus non-overlapping MuRIL spans (rules first, chosen on validation span F1). With *p* = P(scam) and *h* = number of distinct high-risk tactics (all except
authority impersonation): SCAM if p ≥ 0.8 or (p ≥ 0.5 and h ≥ 2); SUSPICIOUS if p ≥ 0.5 or h ≥ 2 or (p ≥ 0.3 and h ≥ 1);
otherwise SAFE. Thresholds were set by hand, not tuned on test data.

**Explanations.** Template sentences in English and Kannada combine the verdict, probability, category description, up to
three tactic descriptions and a category-specific tip, and always end with the official advice. No LLM is used, so the
output is predictable and auditable.

**System.** FastAPI backend (`/analyze/text`, `/analyze/audio`, `/health`), a mobile-friendly single-page UI, faster-whisper
small (int8) for audio, and a Twilio WhatsApp webhook stub.

## 5. Experiments

Test sets: the template test (unseen families) and the hand-written test. Metrics: accuracy and macro-F1 for verdict and
category, per-class P/R/F1, confusion matrices, span P/R/F1 (exact match and partial overlap with the same label),
per-language breakdowns and CPU latency. All numbers are produced by `python -m scamshield.evaluate`
(`reports/RESULTS.md`).

## 6. Results

**Verdict and category**

| Test set | System | Verdict macro-F1 (model only) | Pipeline flagged acc | Category macro-F1 |
|---|---|---|---|---|
| Template (unseen families, n=696) | TF-IDF + LR | 0.872 | 0.931 | 0.352 |
| | MuRIL joint | 0.906 | 0.987 | 0.433 |
| | Ensemble | 0.906 | 0.997 | 0.469 |
| Hand-written (n=318) | TF-IDF + LR | 0.912 | 0.937 | 0.740 |
| | MuRIL joint | 0.728 | 0.906 | 0.353 |
| | Ensemble | 0.736 | 0.950 | 0.522 |

**Tactic spans (partial-overlap F1).** Template test: rules 0.761, MuRIL 0.677, hybrid 0.769. Hand-written test: rules 0.733,
MuRIL 0.508, hybrid 0.735. Rule spans take priority in the hybrid because rules scored higher on validation
(0.807 vs 0.610). Exact-match F1 is low for all detectors (0.23–0.36), because gold spans are clause-length
while rules match shorter cue phrases and span boundaries are inherently subjective.

**By language (hand-written test, ensemble, pipeline flagged accuracy).** English 0.962, Hinglish 0.963, Kanglish 0.931,
Devanagari 0.941 (n=17), Kannada script 0.882 (n=17). Model-only verdict accuracy is much lower for Hinglish (0.650) and
Kanglish (0.639), which shows how much the rule-based fusion contributes on romanized code-mixed text.

**Latency.** Full pipeline ≈ 65 ms per message on CPU (MuRIL ≈ 66 ms, TF-IDF ≈ 3 ms, rules < 1 ms). Whisper small transcribed the 11–21 s English sample clips in 7–21 s on CPU
(measured while model training was running in parallel, so this is pessimistic).

**Discussion.** (1) Splitting by family is essential: category scores on unseen scenarios are far below what a random
split would give, because a category with 4 families keeps only 2 for training. (2) MuRIL generalises better to new
*scenarios* in the template style but, after only 3 CPU epochs on ~2.3k synthetic examples, over-fits that *style*:
it is very conservative on hand-written romanized text (0 false positives, 82/164 scams missed on its own). The
character n-gram baseline is surprisingly robust to romanization variation. (3) The hand-written rule lexicon is the
best span detector on hand-written text, but it was written by the same people who wrote the test messages, so this is
optimistic. (4) The ensemble was selected *after* observing the hand-written results, so its hand-written numbers are not a clean
held-out estimate. On validation, MuRIL alone scored marginally higher.

## 7. Error analysis

Fifteen errors of the runtime system are analysed in `reports/RESULTS.md` §4. Main patterns:
* **Paraphrase gap**: hand-written digital-arrest messages using wording absent from templates ("human trafficking",
  "Supreme Court notice", "video hearing") get low P(scam); the fusion rule usually rescues them to SUSPICIOUS.
* **Threat-only first contact**: messages that only threaten (no payment, link or secrecy) can end up SAFE.
* **Brand priors**: brands that appear in many legitimate templates (BESCOM, customs duty notices) pull scores toward SAFE.
* **Category overlap**: courier vs digital arrest (courier scams are the entry point of digital-arrest scripts), task-job
  vs investment ("deposit to unlock"), and FASTag scams that are ambiguous between utility and wallet fraud.
* **Noise**: ALL-CAPS variants change MuRIL's cased tokenisation and cause both misses and a false alarm.

## 8. Ethics

* No real victim data or personal information is used; all names, numbers, UPI ids and links are fictional, and the
  links are deliberately non-working look-alikes.
* Scam templates could in principle be reused by fraudsters; they mirror patterns already public in news and government
  advisories and give no operational uplift.
* False negatives can create false reassurance. The UI therefore always shows the official advice, labels the tool as a
  research prototype, and uses a SUSPICIOUS tier rather than forcing a binary decision.
* Future real-data collection must be consent-based, anonymised and approved by an ethics process.

## 9. Conclusion

ScamShield shows that an explainable, bilingual scam detector for code-mixed Indian messages can run offline on a laptop
CPU. The most useful result is a negative one: a strong multilingual transformer fine-tuned on synthetic templates
can look excellent on template-style test data and still fail on independently written messages. Hybrid designs
(character n-grams, a curated multilingual lexicon, and the transformer) plus honest held-out evaluation matter more than
model size. Next steps are consent-based real data, more languages via IndicTrans2, longer GPU training with
style-diverse augmentation, and deployment as a WhatsApp bot or browser extension.

## References

1. T. A. Almeida, J. M. Gómez Hidalgo, A. Yamakami. Contributions to the study of SMS spam filtering: new collection and results. *ACM DocEng*, 2011.
2. F. Stajano, P. Wilson. Understanding scam victims: seven principles for systems security. *Communications of the ACM* 54(3), 2011.
3. R. B. Cialdini. *Influence: The Psychology of Persuasion*. Harper Business, 1984 (rev. 2006).
4. K. Bali, J. Sharma, M. Choudhury, Y. Vyas. "I am borrowing ya mixing?" An analysis of English-Hindi code mixing in Facebook. *First Workshop on Computational Approaches to Code Switching*, 2014.
5. S. Khanuja, S. Dandapat, A. Srinivasan, S. Sitaram, M. Choudhury. GLUECoS: An evaluation benchmark for code-switched NLP. *ACL*, 2020.
6. A. Hande, R. Priyadharshini, B. R. Chakravarthi. KanCMD: Kannada CodeMixed dataset for sentiment analysis and offensive language detection. *PEOPLES Workshop*, 2020.
7. S. Khanuja et al. MuRIL: Multilingual representations for Indian languages. arXiv:2103.10730, 2021.
8. D. Kakwani et al. IndicNLPSuite: Monolingual corpora, evaluation benchmarks and pre-trained multilingual language models for Indian languages. *Findings of EMNLP*, 2020.
9. S. Doddapaneni et al. Towards leaving no Indic language behind: Building monolingual corpora, benchmark and models for Indic languages. *ACL*, 2023.
10. A. Conneau et al. Unsupervised cross-lingual representation learning at scale. *ACL*, 2020.
11. L. Ramshaw, M. Marcus. Text chunking using transformation-based learning. *Workshop on Very Large Corpora*, 1995.
12. J. Devlin, M.-W. Chang, K. Lee, K. Toutanova. BERT: Pre-training of deep bidirectional transformers for language understanding. *NAACL*, 2019.
13. M. T. Ribeiro, S. Singh, C. Guestrin. "Why should I trust you?": Explaining the predictions of any classifier. *KDD*, 2016.
14. S. M. Lundberg, S.-I. Lee. A unified approach to interpreting model predictions. *NeurIPS*, 2017.
15. J. DeYoung et al. ERASER: A benchmark to evaluate rationalized NLP models. *ACL*, 2020.
16. A. Radford et al. Robust speech recognition via large-scale weak supervision. *ICML*, 2023.

*(Please verify each reference against the original paper before submission.)*
