# ScamShield — Results

All numbers below are produced by `python -m scamshield.evaluate` (also `make eval`) on this machine (CPU only). The dataset is **synthetic**; see `data/DATASET_CARD.md` for limitations.

* **Template test**: examples generated from template *families never seen in training* (whole scenarios held out).
* **Hand-written test**: 318 independently hand-written messages, never augmented.
* *Model-only* verdict uses P(scam) >= 0.5. *Pipeline (flagged)* uses the fusion rule (model probability + tactic count) and counts SUSPICIOUS and SCAM as flagged.
* Category uses hierarchical decoding (best scam category when the verdict is SCAM).
* **Selection transparency:** the runtime default (50/50 ensemble of MuRIL and TF-IDF) was chosen *after* seeing that MuRIL alone under-performs on the hand-written test; on the (template-based) validation set MuRIL alone scored slightly higher. The ensemble's hand-written-test numbers are therefore not a clean held-out estimate. No weights or thresholds were tuned on test data.

## 1. Verdict and category

| Test set | System | Verdict acc | Verdict macro-F1 | Pipeline flagged acc | Pipeline flagged macro-F1 | Category acc | Category macro-F1 |
|---|---|---|---|---|---|---|---|
| Template test (unseen families) (n=700) | TF-IDF+LR | 0.971 | 0.962 | 0.976 | 0.967 | 0.533 | 0.313 |
| Template test (unseen families) (n=700) | muril-base-cased (joint) | 0.989 | 0.985 | 0.997 | 0.996 | 0.779 | 0.683 |
| Template test (unseen families) (n=700) | Ensemble (MuRIL+TF-IDF) | 0.990 | 0.987 | 0.999 | 0.998 | 0.733 | 0.601 |
| Hand-written test (n=318) | TF-IDF+LR | 0.912 | 0.912 | 0.934 | 0.933 | 0.805 | 0.737 |
| Hand-written test (n=318) | muril-base-cased (joint) | 0.843 | 0.841 | 0.943 | 0.943 | 0.736 | 0.554 |
| Hand-written test (n=318) | Ensemble (MuRIL+TF-IDF) | 0.849 | 0.848 | 0.956 | 0.956 | 0.796 | 0.707 |

Pipeline 3-way verdict counts (SAFE / SUSPICIOUS / SCAM):

* Template test (unseen families) — TF-IDF+LR: 163 / 33 / 504
* Template test (unseen families) — muril-base-cased (joint): 178 / 8 / 514
* Template test (unseen families) — Ensemble (MuRIL+TF-IDF): 179 / 8 / 513
* Hand-written test — TF-IDF+LR: 137 / 43 / 138
* Hand-written test — muril-base-cased (joint): 166 / 33 / 119
* Hand-written test — Ensemble (MuRIL+TF-IDF): 154 / 46 / 118

### Per-class category F1

**Template test (unseen families)**

| Category | support | TF-IDF+LR P / R / F1 | muril-base-cased (joint) P / R / F1 | Ensemble (MuRIL+TF-IDF) P / R / F1 |
|---|---|---|---|---|
| digital_arrest | 104 | 0.373 / 0.971 / 0.539 | 0.495 / 0.971 / 0.656 | 0.474 / 0.971 / 0.637 |
| kyc_bank_fraud | 52 | 0.354 / 1.000 / 0.523 | 0.981 / 1.000 / 0.990 | 0.712 / 1.000 / 0.832 |
| utility_disconnection | 52 | 0.000 / 0.000 / 0.000 | 1.000 / 1.000 / 1.000 | 0.786 / 0.635 / 0.702 |
| job_task_scam | 52 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 | 1.000 / 1.000 / 1.000 |
| investment_trading | 52 | 0.000 / 0.000 / 0.000 | 1.000 / 0.962 / 0.980 | 0.893 / 0.962 / 0.926 |
| lottery_prize | 52 | 0.000 / 0.000 / 0.000 | 0.981 / 1.000 / 0.990 | 1.000 / 0.865 / 0.928 |
| sextortion_blackmail | 52 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |
| courier_customs | 52 | 0.185 / 0.096 / 0.127 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |
| other_scam | 52 | 0.000 / 0.000 / 0.000 | 1.000 / 0.135 / 0.237 | 0.000 / 0.000 / 0.000 |
| legitimate | 180 | 0.982 / 0.906 / 0.942 | 0.962 / 0.994 / 0.978 | 0.963 / 1.000 / 0.981 |

**Hand-written test**

| Category | support | TF-IDF+LR P / R / F1 | muril-base-cased (joint) P / R / F1 | Ensemble (MuRIL+TF-IDF) P / R / F1 |
|---|---|---|---|---|
| digital_arrest | 42 | 0.559 / 0.905 / 0.691 | 0.771 / 0.643 / 0.701 | 0.784 / 0.690 / 0.734 |
| kyc_bank_fraud | 21 | 0.562 / 0.857 / 0.679 | 0.615 / 0.762 / 0.681 | 0.857 / 0.857 / 0.857 |
| utility_disconnection | 12 | 1.000 / 0.500 / 0.667 | 0.333 / 0.167 / 0.222 | 0.714 / 0.417 / 0.526 |
| job_task_scam | 18 | 0.667 / 0.778 / 0.718 | 0.846 / 0.611 / 0.710 | 0.857 / 0.667 / 0.750 |
| investment_trading | 19 | 1.000 / 0.737 / 0.848 | 0.889 / 0.421 / 0.571 | 1.000 / 0.474 / 0.643 |
| lottery_prize | 13 | 1.000 / 0.538 / 0.700 | 0.571 / 0.308 / 0.400 | 0.778 / 0.538 / 0.636 |
| sextortion_blackmail | 12 | 1.000 / 0.667 / 0.800 | 0.714 / 0.417 / 0.526 | 0.778 / 0.583 / 0.667 |
| courier_customs | 13 | 1.000 / 0.615 / 0.762 | 0.500 / 0.538 / 0.519 | 0.889 / 0.615 / 0.727 |
| other_scam | 14 | 1.000 / 0.429 / 0.600 | 1.000 / 0.214 / 0.353 | 1.000 / 0.500 / 0.667 |
| legitimate | 154 | 0.926 / 0.890 / 0.907 | 0.763 / 0.981 / 0.858 | 0.770 / 0.981 / 0.863 |

### Confusion matrices

* Template test (unseen families) — TF-IDF+LR: [verdict](figures/cm_verdict_tf_idf_lr_test.png), [category](figures/cm_category_tf_idf_lr_test.png)
* Template test (unseen families) — muril-base-cased (joint): [verdict](figures/cm_verdict_muril_base_cased_test.png), [category](figures/cm_category_muril_base_cased_test.png)
* Template test (unseen families) — Ensemble (MuRIL+TF-IDF): [verdict](figures/cm_verdict_ensemble_test.png), [category](figures/cm_category_ensemble_test.png)
* Hand-written test — TF-IDF+LR: [verdict](figures/cm_verdict_tf_idf_lr_hand_test.png), [category](figures/cm_category_tf_idf_lr_hand_test.png)
* Hand-written test — muril-base-cased (joint): [verdict](figures/cm_verdict_muril_base_cased_hand_test.png), [category](figures/cm_category_muril_base_cased_hand_test.png)
* Hand-written test — Ensemble (MuRIL+TF-IDF): [verdict](figures/cm_verdict_ensemble_hand_test.png), [category](figures/cm_category_ensemble_hand_test.png)

![category confusion, hand-written test, Ensemble (MuRIL+TF-IDF)](figures/cm_category_ensemble_hand_test.png)

## 2. Tactic spans

Exact = same start, end and label. Partial = same label and any character overlap.

| Test set | Detector | Exact P | Exact R | Exact F1 | Partial P | Partial R | Partial F1 |
|---|---|---|---|---|---|---|---|
| Template test (unseen families) | Rules (regex lexicon) | 0.261 | 0.205 | 0.230 | 0.902 | 0.652 | 0.757 |
| Template test (unseen families) | MuRIL token classifier | 0.117 | 0.164 | 0.136 | 0.650 | 0.885 | 0.750 |
| Template test (unseen families) | Hybrid (rules + MuRIL) | 0.167 | 0.233 | 0.195 | 0.746 | 0.935 | 0.830 |
| Hand-written test | Rules (regex lexicon) | 0.230 | 0.242 | 0.236 | 0.745 | 0.734 | 0.740 |
| Hand-written test | MuRIL token classifier | 0.070 | 0.068 | 0.069 | 0.600 | 0.565 | 0.582 |
| Hand-written test | Hybrid (rules + MuRIL) | 0.178 | 0.242 | 0.205 | 0.652 | 0.818 | 0.726 |

### Per-tactic partial F1 (hand-written test)

| Tactic | support | Rules (regex lexicon) | MuRIL token classifier | Hybrid (rules + MuRIL) |
|---|---|---|---|---|
| AUTHORITY_IMPERSONATION | 116 | 0.706 | 0.585 | 0.665 |
| URGENCY_THREAT | 69 | 0.720 | 0.431 | 0.680 |
| ISOLATION_SECRECY | 34 | 0.941 | 0.500 | 0.873 |
| PAYMENT_DEMAND | 89 | 0.678 | 0.626 | 0.736 |
| PERSONAL_INFO_REQUEST | 53 | 0.940 | 0.759 | 0.925 |
| SUSPICIOUS_LINK_OR_APP | 68 | 0.834 | 0.736 | 0.843 |
| TOO_GOOD_TO_BE_TRUE | 67 | 0.719 | 0.656 | 0.760 |
| FEAR_LEGAL_CONSEQUENCE | 65 | 0.590 | 0.423 | 0.579 |

## 3. Results by language mix

**Template test (unseen families)**

| System | Language mix | n | Verdict acc | Verdict macro-F1 | Pipeline flagged acc | Category macro-F1 |
|---|---|---|---|---|---|---|
| TF-IDF+LR | english | 157 | 0.955 | 0.940 | 0.955 | 0.324 |
| TF-IDF+LR | hindi_devanagari | 129 | 0.984 | 0.978 | 0.984 | 0.283 |
| TF-IDF+LR | hinglish | 142 | 0.979 | 0.974 | 1.000 | 0.298 |
| TF-IDF+LR | kanglish | 135 | 1.000 | 1.000 | 1.000 | 0.342 |
| TF-IDF+LR | kannada_script | 137 | 0.942 | 0.902 | 0.942 | 0.315 |
| muril-base-cased (joint) | english | 157 | 0.975 | 0.968 | 0.987 | 0.656 |
| muril-base-cased (joint) | hindi_devanagari | 129 | 1.000 | 1.000 | 1.000 | 0.668 |
| muril-base-cased (joint) | hinglish | 142 | 0.993 | 0.991 | 1.000 | 0.657 |
| muril-base-cased (joint) | kanglish | 135 | 0.978 | 0.973 | 1.000 | 0.751 |
| muril-base-cased (joint) | kannada_script | 137 | 1.000 | 1.000 | 1.000 | 0.669 |
| Ensemble (MuRIL+TF-IDF) | english | 157 | 0.981 | 0.976 | 0.994 | 0.619 |
| Ensemble (MuRIL+TF-IDF) | hindi_devanagari | 129 | 1.000 | 1.000 | 1.000 | 0.581 |
| Ensemble (MuRIL+TF-IDF) | hinglish | 142 | 0.993 | 0.991 | 1.000 | 0.624 |
| Ensemble (MuRIL+TF-IDF) | kanglish | 135 | 0.978 | 0.973 | 1.000 | 0.564 |
| Ensemble (MuRIL+TF-IDF) | kannada_script | 137 | 1.000 | 1.000 | 1.000 | 0.573 |

**Hand-written test**

| System | Language mix | n | Verdict acc | Verdict macro-F1 | Pipeline flagged acc | Category macro-F1 |
|---|---|---|---|---|---|---|
| TF-IDF+LR | english | 132 | 0.909 | 0.909 | 0.932 | 0.716 |
| TF-IDF+LR | hindi_devanagari | 17 | 0.882 | 0.882 | 0.882 | 0.940 |
| TF-IDF+LR | hinglish | 80 | 0.912 | 0.910 | 0.950 | 0.759 |
| TF-IDF+LR | kanglish | 72 | 0.931 | 0.930 | 0.944 | 0.726 |
| TF-IDF+LR | kannada_script | 17 | 0.882 | 0.882 | 0.882 | 0.537 |
| muril-base-cased (joint) | english | 132 | 0.924 | 0.924 | 0.962 | 0.651 |
| muril-base-cased (joint) | hindi_devanagari | 17 | 0.882 | 0.871 | 0.941 | 0.785 |
| muril-base-cased (joint) | hinglish | 80 | 0.812 | 0.812 | 0.950 | 0.511 |
| muril-base-cased (joint) | kanglish | 72 | 0.736 | 0.730 | 0.903 | 0.342 |
| muril-base-cased (joint) | kannada_script | 17 | 0.765 | 0.717 | 0.941 | 0.556 |
| Ensemble (MuRIL+TF-IDF) | english | 132 | 0.924 | 0.924 | 0.955 | 0.767 |
| Ensemble (MuRIL+TF-IDF) | hindi_devanagari | 17 | 0.882 | 0.871 | 1.000 | 0.785 |
| Ensemble (MuRIL+TF-IDF) | hinglish | 80 | 0.838 | 0.837 | 0.975 | 0.711 |
| Ensemble (MuRIL+TF-IDF) | kanglish | 72 | 0.736 | 0.730 | 0.931 | 0.557 |
| Ensemble (MuRIL+TF-IDF) | kannada_script | 17 | 0.765 | 0.717 | 0.941 | 0.556 |

![language breakdown](figures/lang_breakdown_hand_test.png)

## 4. Error analysis

Errors of the primary (runtime default) system (Ensemble (MuRIL+TF-IDF), model-only labels): 65 on the hand-written test, 187 on the template test. 15 examples below (verdict errors first). `fused` is the final pipeline verdict after the fusion rule.

| # | Set | Error type | Lang | Text | Gold | Predicted | P(scam) | fused | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 1 | hand_test | missed_scam | english | Delhi Police Crime Branch: Your phone number was used to send threatening messages to a minister. You face 7 years in prison. Call back within 30 minutes. | SCAM/digital_arrest | SAFE/legitimate | 0.262 | SAFE | Threat ('7 years in prison', 'call back within 30 minutes') without any payment, link or secrecy request; only one high-risk tactic (urgency) plus authority, so the pipeline also says SAFE. Missed scam: first-contact messages that only threaten are hard. |
| 2 | hand_test | missed_scam | english | Your parcel from Dubai has arrived at Mumbai Customs. Pay Rs 14,500 duty via UPI to receive it. Unclaimed parcels are reported to police. | SCAM/courier_customs | SAFE/legitimate | 0.251 | SAFE | Hard even for humans: genuine customs duty notices exist. The scam cue is 'Pay ... via UPI' plus a police threat; the model treats customs+duty vocabulary as legitimate (our legit FedEx customs template mentions duty), and only one high-risk tactic is found, so the pipeline also says SAFE. Missed scam. |
| 3 | hand_test | missed_scam | hinglish | Sir main bank se bol raha hoon, aapke card se fraud transaction ho raha hai. Abhi jo OTP aaya wo bataiye jaldi. | SCAM/kyc_bank_fraud | SAFE/legitimate | 0.363 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found personal_info_request, urgency_threat |
| 4 | hand_test | missed_scam | english | BESCOM: Your power will be disconnected tonight 9:30 PM as last month's bill is unpaid. Contact officer on 8765432109 and pay Rs 10 via link. | SCAM/utility_disconnection | SAFE/legitimate | 0.324 | SUSPICIOUS | BESCOM is named in many legitimate bill templates, so the brand pulls the probability toward SAFE; the scam cue (call an 'officer', pay Rs 10 via link) is only partly captured. Pipeline says SUSPICIOUS. |
| 5 | hand_test | false_alarm | english | Grandma, if anyone calls you saying police or CBI and asks for money, just cut the call and tell me. These are scams. | SAFE/legitimate | SCAM/digital_arrest | 0.715 | SUSPICIOUS | legitimate text contains scam-like cue words (authority_impersonation) |
| 6 | hand_test | false_alarm | english | Online safety tip: never install apps sent through links by unknown people and never share screen with strangers. | SAFE/legitimate | SCAM/digital_arrest | 0.598 | SCAM | legitimate text contains scam-like cue words (police/bank/OTP/payment vocabulary) |
| 7 | hand_test | false_alarm | kanglish | Online safety tip: gottillada avaru kalisida link inda app install maadabedi, screen share maadabedi. | SAFE/legitimate | SCAM/utility_disconnection | 0.643 | SUSPICIOUS | legitimate text contains scam-like cue words (police/bank/OTP/payment vocabulary) |
| 8 | hand_test | category | hinglish | Mere dost ne London se gift bheja hai, customs wale ne roka hai. Duty ke 18,000 UPI par bhejiye, abhi nahi bheja to gift destroy ho jayega. | SCAM/courier_customs | SCAM/digital_arrest | 0.863 | SCAM | category confusion: courier_customs vs digital_arrest share cues (authority_impersonation) |
| 9 | hand_test | category | english | Gas Agency: Your LPG subsidy is stopped due to pending KYC. Install KYC-gas.apk and enter Aadhaar and bank account. Last day today. | SCAM/utility_disconnection | SCAM/kyc_bank_fraud | 0.976 | SCAM | category confusion: utility_disconnection vs kyc_bank_fraud share cues (authority_impersonation, personal_info_request, suspicious_link_or_app, urgency_threat) |
| 10 | hand_test | category | english | Welcome to the investors club. Install the app and log in, your profit of Rs 1.2 lakh is shown. Pay 20% tax Rs 24,000 to withdraw. Within 24 hours. | SCAM/investment_trading | SCAM/lottery_prize | 0.858 | SCAM | category confusion: investment_trading vs lottery_prize share cues (payment_demand, suspicious_link_or_app, urgency_threat) |
| 11 | test | missed_scam | kanglish | Aramex Awb 989413435240 Block Aagide Contents Illegal Anta Flag Agide Id Proof Mattu Address Kalisi +91 7394539550 Ge Police Complaint Tappisikollalu Iwattu ... | SCAM/courier_customs | SAFE/legitimate | 0.338 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, fear_legal_consequence, personal_info_request; noisy text: phonetic_asr/no_punct/title_case |
| 12 | test | missed_scam | kanglish | NIVU DIGITAL ARREST ALLI IDDIRI. CALL DISCONNECT MAADABEDI, MANE BITTU HORAGE HOGABEDI, FAMILY GE YA BANK GE HELABEDI. INCOME TAX DEPARTMENT NIMMANNU OBSERVE... | SCAM/digital_arrest | SAFE/legitimate | 0.379 | SUSPICIOUS | scam with few explicit cues the model saw in training; rules still found authority_impersonation, fear_legal_consequence, isolation_secrecy; noisy text: phonetic_asr/typos/all_caps |
| 13 | test | category | hindi_devanagari | DTDC पार्सल 014363495788 ब्लॉक है और इसमें अवैध सामान मिला है। पुलिस शिकायत से बचने के लिए +91 8556881239 पर आईडी प्रूफ और पता भेजें। आज ही जवाब दें। | SCAM/courier_customs | SCAM/digital_arrest | 0.894 | SCAM | Courier family 'AWB blocked, contents illegal, police complaint' is held out; 'illegal' + 'police complaint' are digital-arrest cues in training, so the category is digital_arrest. The verdict (SCAM) is correct. |
| 14 | test | category | hinglish | 👮 SIR HUM INSTITUTIONAL TRADING A/C KHOLTE HAIN EK HAFTE ME 10X RETURN AXISSECURE INSTALL KRO PAN AUR BANK STATEMENT UPLOAD KRO PHIR ACTIVATE KE LIYE ₹3200 D... | SCAM/investment_trading | SCAM/kyc_bank_fraud | 0.975 | SCAM | category confusion: investment_trading vs kyc_bank_fraud share cues (payment_demand, too_good_to_be_true); noisy text: sms_short/no_punct/all_caps/emoji |
| 15 | hand_test | missed_scam | hinglish | Aap abhi digital arrest me hain. Kamre ka darwaza band rakhiye, family ko mat bataiye. Police aapko dekh rahi hai. | SCAM/digital_arrest | SAFE/legitimate | 0.147 | SUSPICIOUS | Very short Hinglish digital-arrest message; MuRIL gives low P(scam) (0.16) despite 'digital arrest' + 'family ko mat bataiye'. The hand-written test shows MuRIL over-fits the template style after 3 CPU epochs; the rules find fear + isolation so fusion -> SUSPICIOUS. |

## 5. Latency (CPU, single message, 100 hand-written messages)

| Component | mean ms | p50 ms | p95 ms |
|---|---|---|---|
| TF-IDF+LR | 17.7 | 17.5 | 23.9 |
| Rules | 0.7 | 0.6 | 1.4 |
| muril-base-cased (joint) | 100.3 | 88.4 | 164.3 |
| Full pipeline (ensemble:google/muril-base-cased+tfidf-logreg+rules) | 179.4 | 181.4 | 222.4 |

## 6. Transformer training log

Encoder `google/muril-base-cased`, device cpu, max_len 128, batch 16, lr 2.5e-05, 9.38 s/step at probe time.

| Epoch | train loss | minutes | val verdict F1 | val category F1 | val span partial F1 |
|---|---|---|---|---|---|
| 1 | 0.853 | 23.9 | 0.982 | 0.636 | 0.731 |

Raw metrics: `reports/metrics_eval.json`, `reports/metrics_baseline.json` (includes val and flat-category scores).
