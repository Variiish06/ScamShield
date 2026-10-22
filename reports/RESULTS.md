# ScamShield — Results

All numbers below are produced by `python -m scamshield.evaluate` (also `make eval`) on this machine (CPU only). The dataset is **synthetic**; see `data/DATASET_CARD.md` for limitations.

* **Template test**: examples generated from template *families never seen in training* (whole scenarios held out).
* **Hand-written test**: 318 independently hand-written messages, never augmented.
* *Model-only* verdict uses P(scam) >= 0.5. *Pipeline (flagged)* uses the fusion rule (model probability + tactic count) and counts SUSPICIOUS and SCAM as flagged.
* Category uses hierarchical decoding (best scam category when the verdict is SCAM).

## 1. Verdict and category

| Test set | System | Verdict acc | Verdict macro-F1 | Pipeline flagged acc | Pipeline flagged macro-F1 | Category acc | Category macro-F1 |
|---|---|---|---|---|---|---|---|
| Template test (unseen families) (n=696) | TF-IDF+LR | 0.907 | 0.872 | 0.931 | 0.899 | 0.503 | 0.352 |
| Hand-written test (n=318) | TF-IDF+LR | 0.912 | 0.912 | 0.937 | 0.937 | 0.799 | 0.740 |

Pipeline 3-way verdict counts (SAFE / SUSPICIOUS / SCAM):

* Template test (unseen families) — TF-IDF+LR: 128 / 82 / 486
* Hand-written test — TF-IDF+LR: 136 / 53 / 129

### Per-class category F1

**Template test (unseen families)**

| Category | support | TF-IDF+LR P / R / F1 |
|---|---|---|
| digital_arrest | 104 | 0.325 / 0.981 / 0.488 |
| kyc_bank_fraud | 52 | 0.448 / 0.577 / 0.504 |
| utility_disconnection | 52 | 0.000 / 0.000 / 0.000 |
| job_task_scam | 52 | 0.945 / 1.000 / 0.972 |
| investment_trading | 52 | 0.000 / 0.000 / 0.000 |
| lottery_prize | 52 | 1.000 / 0.596 / 0.747 |
| sextortion_blackmail | 52 | 0.000 / 0.000 / 0.000 |
| courier_customs | 52 | 0.000 / 0.000 / 0.000 |
| other_scam | 52 | 0.000 / 0.000 / 0.000 |
| legitimate | 176 | 0.849 / 0.767 / 0.806 |

**Hand-written test**

| Category | support | TF-IDF+LR P / R / F1 |
|---|---|---|
| digital_arrest | 42 | 0.500 / 0.833 / 0.625 |
| kyc_bank_fraud | 21 | 0.571 / 0.571 / 0.571 |
| utility_disconnection | 12 | 0.556 / 0.417 / 0.476 |
| job_task_scam | 18 | 0.875 / 0.778 / 0.824 |
| investment_trading | 19 | 1.000 / 0.737 / 0.848 |
| lottery_prize | 13 | 1.000 / 0.846 / 0.917 |
| sextortion_blackmail | 12 | 1.000 / 0.667 / 0.800 |
| courier_customs | 13 | 0.909 / 0.769 / 0.833 |
| other_scam | 14 | 1.000 / 0.429 / 0.600 |
| legitimate | 154 | 0.914 / 0.903 / 0.908 |

### Confusion matrices

* Template test (unseen families) — TF-IDF+LR: [verdict](figures/cm_verdict_tf_idf_lr_test.png), [category](figures/cm_category_tf_idf_lr_test.png)
* Hand-written test — TF-IDF+LR: [verdict](figures/cm_verdict_tf_idf_lr_hand_test.png), [category](figures/cm_category_tf_idf_lr_hand_test.png)

![category confusion, hand-written test, TF-IDF+LR](figures/cm_category_tf_idf_lr_hand_test.png)

## 2. Tactic spans

Exact = same start, end and label. Partial = same label and any character overlap.

| Test set | Detector | Exact P | Exact R | Exact F1 | Partial P | Partial R | Partial F1 |
|---|---|---|---|---|---|---|---|
| Template test (unseen families) | Rules (regex lexicon) | 0.250 | 0.245 | 0.247 | 0.792 | 0.732 | 0.761 |
| Hand-written test | Rules (regex lexicon) | 0.223 | 0.234 | 0.228 | 0.741 | 0.725 | 0.733 |

### Per-tactic partial F1 (hand-written test)

| Tactic | support | Rules (regex lexicon) |
|---|---|---|
| AUTHORITY_IMPERSONATION | 116 | 0.708 |
| URGENCY_THREAT | 69 | 0.706 |
| ISOLATION_SECRECY | 34 | 0.941 |
| PAYMENT_DEMAND | 89 | 0.655 |
| PERSONAL_INFO_REQUEST | 53 | 0.940 |
| SUSPICIOUS_LINK_OR_APP | 68 | 0.834 |
| TOO_GOOD_TO_BE_TRUE | 67 | 0.698 |
| FEAR_LEGAL_CONSEQUENCE | 65 | 0.590 |

## 3. Results by language mix

**Template test (unseen families)**

| System | Language mix | n | Verdict acc | Verdict macro-F1 | Category macro-F1 |
|---|---|---|---|---|---|
| TF-IDF+LR | english | 207 | 0.884 | 0.855 | 0.409 |
| TF-IDF+LR | hindi_devanagari | 31 | 1.000 | 1.000 | 0.186 |
| TF-IDF+LR | hinglish | 195 | 0.892 | 0.849 | 0.365 |
| TF-IDF+LR | kanglish | 228 | 0.930 | 0.912 | 0.401 |
| TF-IDF+LR | kannada_script | 35 | 0.886 | 0.470 | 0.083 |

**Hand-written test**

| System | Language mix | n | Verdict acc | Verdict macro-F1 | Category macro-F1 |
|---|---|---|---|---|---|
| TF-IDF+LR | english | 132 | 0.932 | 0.932 | 0.754 |
| TF-IDF+LR | hindi_devanagari | 17 | 0.706 | 0.702 | 0.349 |
| TF-IDF+LR | hinglish | 80 | 0.925 | 0.924 | 0.760 |
| TF-IDF+LR | kanglish | 72 | 0.917 | 0.916 | 0.747 |
| TF-IDF+LR | kannada_script | 17 | 0.882 | 0.882 | 0.406 |

![language breakdown](figures/lang_breakdown_hand_test.png)

## 4. Error analysis

Errors of the primary system (TF-IDF+LR, model-only labels): 64 on the hand-written test, 346 on the template test. 15 examples below (verdict errors first). `fused` is the final pipeline verdict after the fusion rule.

| # | Set | Lang | Text | Gold | Predicted | P(scam) | fused | Reason |
|---|---|---|---|---|---|---|---|---|
| 1 | hand_test | english | This call is recorded. You are accused in a human trafficking investigation. Supreme Court notice no. 4471 has been served. Join the video hearing in 15 minu... | SCAM/digital_arrest | SAFE/legitimate | 0.364 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, fear_legal_consequence, urgency_threat |
| 2 | hand_test | english | Madam, your daughter's name has come up in a sex racket case. I am DCP Vijay Kulkarni. Pay Rs 2 lakh to close it. Do not inform anyone or the media will find... | SCAM/digital_arrest | SAFE/legitimate | 0.482 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, fear_legal_consequence, isolation_secrecy, payment_demand |
| 3 | hand_test | english | Delhi Police Crime Branch: Your phone number was used to send threatening messages to a minister. You face 7 years in prison. Call back within 30 minutes. | SCAM/digital_arrest | SAFE/legitimate | 0.385 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, urgency_threat |
| 4 | hand_test | hinglish | Aap abhi digital arrest me hain. Kamre ka darwaza band rakhiye, family ko mat bataiye. Police aapko dekh rahi hai. | SCAM/digital_arrest | SAFE/legitimate | 0.316 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found fear_legal_consequence, isolation_secrecy |
| 5 | hand_test | kanglish | Neevu eega digital arrest alli iddiri. Kone bittu horage hogabedi, mane avarige helabedi. Police nimmannu nodtide. | SCAM/digital_arrest | SAFE/legitimate | 0.275 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found fear_legal_consequence, isolation_secrecy |
| 6 | hand_test | english | Hello sir, I am the manager of your bank. We detected a suspicious transaction of Rs 48,000. Please read out the OTP so I can cancel it, quickly, there are o... | SCAM/kyc_bank_fraud | SAFE/legitimate | 0.048 | SAFE | scam with few explicit cues the model saw in training; rules still found personal_info_request |
| 7 | hand_test | hinglish | Sir main bank se bol raha hoon, aapke card se fraud transaction ho raha hai. Abhi jo OTP aaya wo bataiye jaldi. | SCAM/kyc_bank_fraud | SAFE/legitimate | 0.354 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found personal_info_request, urgency_threat |
| 8 | hand_test | kanglish | Sir naanu bank manager, nimma card ge fraud transaction aagtide. Eega bandiruva OTP heli, bega. | SCAM/kyc_bank_fraud | SAFE/legitimate | 0.226 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, personal_info_request, urgency_threat |
| 9 | hand_test | hinglish | Cyber Crime se officer: aapke PAN par case darj hai. Tihar jail ja sakte hain. 10 minute me video call par aaiye, kisi ko mat batana. | SCAM/digital_arrest | SAFE/legitimate | 0.472 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, fear_legal_consequence, isolation_secrecy, urgency_threat |
| 10 | hand_test | kanglish | Cyber Crime officer: nimma PAN mele case daakhalaagide. Tihar jail ge hogabahudu. 10 nimishadalli video call ge banni, yarigu helabedi. | SCAM/digital_arrest | SAFE/legitimate | 0.399 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, fear_legal_consequence, isolation_secrecy |
| 11 | test | english | to prove your innocence, trasnfer ₹17,200 to the rbi safe acount 71539915668633 for verification. the amount will be refunded in full after the investigation... | SCAM/digital_arrest | SAFE/legitimate | 0.438 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, too_good_to_be_true; noisy text: typos/lowercase |
| 12 | test | kannada_script | ಅಮ್ಮಾ, ಇಂದು ಪೊಲೀಸ್ ಪಾಸ್‌ಪೋರ್ಟ್ ಪರಿಶೀಲನೆಗೆ ಮನೆಗೆ ಬಂದಿದ್ದರು. ಇದು ಸಾಮಾನ್ಯ ಪ್ರಕ್ರಿಯೆ, ಚಿಂತಿಸಬೇಡಿ. | SAFE/legitimate | SCAM/digital_arrest | 0.588 | SUSPICIOUS | legitimate text contains scam-like cue words (authority_impersonation); native script (small share of training data) |
| 13 | test | english | ❗ Mom, the police came to our house for passport verification today. It was routine, they just checked the documents and left. Don't worry. | SAFE/legitimate | SCAM/digital_arrest | 0.635 | SUSPICIOUS | legitimate text contains scam-like cue words (police/bank/OTP/payment vocabulary); noisy text: emoji |
| 14 | test | kanglish | DTDC AWB 774964990913 block aagide, contents illegal anta flag aagide. ID proof mattu address kalisi +91 7384161612 ge, police complaint tappisikollalu. Ivat... | SCAM/courier_customs | SCAM/digital_arrest | 0.662 | SCAM | category confusion: courier_customs vs digital_arrest share cues (authority_impersonation, fear_legal_consequence, personal_info_request) |
| 15 | test | english | DHL AWB 281206797403 is blocked, contents flagged as illegal. Send ur ID proof and address to +91 8859088046 to avoid police complaint. Reply 2day. | SCAM/courier_customs | SCAM/digital_arrest | 0.825 | SCAM | category confusion: courier_customs vs digital_arrest share cues (authority_impersonation, fear_legal_consequence, personal_info_request); noisy text: sms_short |

## 5. Latency (CPU, single message, 100 hand-written messages)

| Component | mean ms | p50 ms | p95 ms |
|---|---|---|---|
| TF-IDF+LR | 5.4 | 5.1 | 10.7 |
| Rules | 0.3 | 0.3 | 0.5 |
| Full pipeline (baseline:tfidf-logreg+rules) | 6.6 | 5.6 | 13.4 |

Raw metrics: `reports/metrics_eval.json`, `reports/metrics_baseline.json` (includes val and flat-category scores).
