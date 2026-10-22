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
| Template test (unseen families) (n=696) | TF-IDF+LR | 0.907 | 0.872 | 0.931 | 0.899 | 0.503 | 0.352 |
| Template test (unseen families) (n=696) | muril-base-cased (joint) | 0.922 | 0.906 | 0.987 | 0.983 | 0.524 | 0.433 |
| Template test (unseen families) (n=696) | Ensemble (MuRIL+TF-IDF) | 0.922 | 0.906 | 0.997 | 0.996 | 0.576 | 0.469 |
| Hand-written test (n=318) | TF-IDF+LR | 0.912 | 0.912 | 0.937 | 0.937 | 0.799 | 0.740 |
| Hand-written test (n=318) | muril-base-cased (joint) | 0.742 | 0.728 | 0.906 | 0.905 | 0.645 | 0.353 |
| Hand-written test (n=318) | Ensemble (MuRIL+TF-IDF) | 0.748 | 0.736 | 0.950 | 0.950 | 0.695 | 0.522 |

Pipeline 3-way verdict counts (SAFE / SUSPICIOUS / SCAM):

* Template test (unseen families) — TF-IDF+LR: 128 / 82 / 486
* Template test (unseen families) — muril-base-cased (joint): 181 / 45 / 470
* Template test (unseen families) — Ensemble (MuRIL+TF-IDF): 174 / 55 / 467
* Hand-written test — TF-IDF+LR: 136 / 53 / 129
* Hand-written test — muril-base-cased (joint): 182 / 55 / 81
* Hand-written test — Ensemble (MuRIL+TF-IDF): 166 / 70 / 82

### Per-class category F1

**Template test (unseen families)**

| Category | support | TF-IDF+LR P / R / F1 | muril-base-cased (joint) P / R / F1 | Ensemble (MuRIL+TF-IDF) P / R / F1 |
|---|---|---|---|---|
| digital_arrest | 104 | 0.325 / 0.981 / 0.488 | 0.169 / 0.221 / 0.192 | 0.307 / 0.519 / 0.386 |
| kyc_bank_fraud | 52 | 0.448 / 0.577 / 0.504 | 1.000 / 0.750 / 0.857 | 1.000 / 0.962 / 0.980 |
| utility_disconnection | 52 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |
| job_task_scam | 52 | 0.945 / 1.000 / 0.972 | 0.820 / 0.962 / 0.885 | 0.825 / 1.000 / 0.904 |
| investment_trading | 52 | 0.000 / 0.000 / 0.000 | 0.696 / 0.923 / 0.793 | 0.851 / 0.769 / 0.808 |
| lottery_prize | 52 | 1.000 / 0.596 / 0.747 | 0.969 / 0.596 / 0.738 | 1.000 / 0.596 / 0.747 |
| sextortion_blackmail | 52 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |
| courier_customs | 52 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |
| other_scam | 52 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 | 0.000 / 0.000 / 0.000 |
| legitimate | 176 | 0.849 / 0.767 / 0.806 | 0.770 / 0.989 / 0.866 | 0.770 / 0.989 / 0.866 |

**Hand-written test**

| Category | support | TF-IDF+LR P / R / F1 | muril-base-cased (joint) P / R / F1 | Ensemble (MuRIL+TF-IDF) P / R / F1 |
|---|---|---|---|---|
| digital_arrest | 42 | 0.500 / 0.833 / 0.625 | 0.875 / 0.500 / 0.636 | 0.786 / 0.524 / 0.629 |
| kyc_bank_fraud | 21 | 0.571 / 0.571 / 0.571 | 0.550 / 0.524 / 0.537 | 0.706 / 0.571 / 0.632 |
| utility_disconnection | 12 | 0.556 / 0.417 / 0.476 | 0.500 / 0.167 / 0.250 | 0.667 / 0.333 / 0.444 |
| job_task_scam | 18 | 0.875 / 0.778 / 0.824 | 0.500 / 0.222 / 0.308 | 0.800 / 0.222 / 0.348 |
| investment_trading | 19 | 1.000 / 0.737 / 0.848 | 0.500 / 0.316 / 0.387 | 0.889 / 0.421 / 0.571 |
| lottery_prize | 13 | 1.000 / 0.846 / 0.917 | 0.000 / 0.000 / 0.000 | 1.000 / 0.308 / 0.471 |
| sextortion_blackmail | 12 | 1.000 / 0.667 / 0.800 | 0.500 / 0.083 / 0.143 | 1.000 / 0.167 / 0.286 |
| courier_customs | 13 | 0.909 / 0.769 / 0.833 | 0.500 / 0.462 / 0.480 | 0.800 / 0.615 / 0.696 |
| other_scam | 14 | 1.000 / 0.429 / 0.600 | 0.000 / 0.000 / 0.000 | 1.000 / 0.214 / 0.353 |
| legitimate | 154 | 0.914 / 0.903 / 0.908 | 0.653 / 1.000 / 0.790 | 0.658 / 1.000 / 0.794 |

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
| Template test (unseen families) | Rules (regex lexicon) | 0.260 | 0.254 | 0.257 | 0.792 | 0.732 | 0.761 |
| Template test (unseen families) | MuRIL token classifier | 0.330 | 0.400 | 0.361 | 0.629 | 0.733 | 0.677 |
| Template test (unseen families) | Hybrid (rules + MuRIL) | 0.234 | 0.327 | 0.273 | 0.684 | 0.878 | 0.769 |
| Hand-written test | Rules (regex lexicon) | 0.228 | 0.239 | 0.233 | 0.741 | 0.725 | 0.733 |
| Hand-written test | MuRIL token classifier | 0.335 | 0.219 | 0.265 | 0.659 | 0.414 | 0.508 |
| Hand-written test | Hybrid (rules + MuRIL) | 0.218 | 0.264 | 0.239 | 0.695 | 0.781 | 0.735 |

### Per-tactic partial F1 (hand-written test)

| Tactic | support | Rules (regex lexicon) | MuRIL token classifier | Hybrid (rules + MuRIL) |
|---|---|---|---|---|
| AUTHORITY_IMPERSONATION | 116 | 0.708 | 0.557 | 0.694 |
| URGENCY_THREAT | 69 | 0.706 | 0.397 | 0.696 |
| ISOLATION_SECRECY | 34 | 0.941 | 0.157 | 0.916 |
| PAYMENT_DEMAND | 89 | 0.655 | 0.489 | 0.688 |
| PERSONAL_INFO_REQUEST | 53 | 0.940 | 0.602 | 0.943 |
| SUSPICIOUS_LINK_OR_APP | 68 | 0.834 | 0.704 | 0.840 |
| TOO_GOOD_TO_BE_TRUE | 67 | 0.698 | 0.581 | 0.719 |
| FEAR_LEGAL_CONSEQUENCE | 65 | 0.590 | 0.349 | 0.613 |

## 3. Results by language mix

**Template test (unseen families)**

| System | Language mix | n | Verdict acc | Verdict macro-F1 | Pipeline flagged acc | Category macro-F1 |
|---|---|---|---|---|---|---|
| TF-IDF+LR | english | 207 | 0.884 | 0.855 | 0.894 | 0.409 |
| TF-IDF+LR | hindi_devanagari | 31 | 1.000 | 1.000 | 1.000 | 0.186 |
| TF-IDF+LR | hinglish | 195 | 0.892 | 0.849 | 0.892 | 0.365 |
| TF-IDF+LR | kanglish | 228 | 0.930 | 0.912 | 0.996 | 0.401 |
| TF-IDF+LR | kannada_script | 35 | 0.886 | 0.470 | 0.886 | 0.083 |
| muril-base-cased (joint) | english | 207 | 0.952 | 0.943 | 0.990 | 0.500 |
| muril-base-cased (joint) | hindi_devanagari | 31 | 0.613 | 0.760 | 1.000 | 0.389 |
| muril-base-cased (joint) | hinglish | 195 | 0.933 | 0.923 | 1.000 | 0.444 |
| muril-base-cased (joint) | kanglish | 228 | 0.947 | 0.934 | 1.000 | 0.406 |
| muril-base-cased (joint) | kannada_script | 35 | 0.800 | 0.703 | 0.800 | 0.383 |
| Ensemble (MuRIL+TF-IDF) | english | 207 | 0.952 | 0.943 | 0.990 | 0.520 |
| Ensemble (MuRIL+TF-IDF) | hindi_devanagari | 31 | 0.613 | 0.760 | 1.000 | 0.333 |
| Ensemble (MuRIL+TF-IDF) | hinglish | 195 | 0.933 | 0.923 | 1.000 | 0.468 |
| Ensemble (MuRIL+TF-IDF) | kanglish | 228 | 0.947 | 0.934 | 1.000 | 0.519 |
| Ensemble (MuRIL+TF-IDF) | kannada_script | 35 | 0.800 | 0.703 | 1.000 | 0.383 |

**Hand-written test**

| System | Language mix | n | Verdict acc | Verdict macro-F1 | Pipeline flagged acc | Category macro-F1 |
|---|---|---|---|---|---|---|
| TF-IDF+LR | english | 132 | 0.932 | 0.932 | 0.947 | 0.754 |
| TF-IDF+LR | hindi_devanagari | 17 | 0.706 | 0.702 | 0.706 | 0.349 |
| TF-IDF+LR | hinglish | 80 | 0.925 | 0.924 | 0.975 | 0.760 |
| TF-IDF+LR | kanglish | 72 | 0.917 | 0.916 | 0.958 | 0.747 |
| TF-IDF+LR | kannada_script | 17 | 0.882 | 0.882 | 0.824 | 0.406 |
| muril-base-cased (joint) | english | 132 | 0.864 | 0.860 | 0.962 | 0.444 |
| muril-base-cased (joint) | hindi_devanagari | 17 | 0.824 | 0.798 | 0.882 | 0.612 |
| muril-base-cased (joint) | hinglish | 80 | 0.650 | 0.635 | 0.887 | 0.245 |
| muril-base-cased (joint) | kanglish | 72 | 0.625 | 0.590 | 0.847 | 0.240 |
| muril-base-cased (joint) | kannada_script | 17 | 0.647 | 0.510 | 0.824 | 0.212 |
| Ensemble (MuRIL+TF-IDF) | english | 132 | 0.864 | 0.860 | 0.962 | 0.656 |
| Ensemble (MuRIL+TF-IDF) | hindi_devanagari | 17 | 0.882 | 0.871 | 0.941 | 0.374 |
| Ensemble (MuRIL+TF-IDF) | hinglish | 80 | 0.650 | 0.635 | 0.963 | 0.431 |
| Ensemble (MuRIL+TF-IDF) | kanglish | 72 | 0.639 | 0.609 | 0.931 | 0.376 |
| Ensemble (MuRIL+TF-IDF) | kannada_script | 17 | 0.647 | 0.510 | 0.882 | 0.212 |

![language breakdown](figures/lang_breakdown_hand_test.png)

## 4. Error analysis

Errors of the primary (runtime default) system (Ensemble (MuRIL+TF-IDF), model-only labels): 97 on the hand-written test, 295 on the template test. 15 examples below (verdict errors first). `fused` is the final pipeline verdict after the fusion rule.

| # | Set | Error type | Lang | Text | Gold | Predicted | P(scam) | fused | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 1 | hand_test | missed_scam | english | RBI Verification Department: to verify that your funds are legal, move all your savings to the RBI secure account 3948572011. Funds will be returned within 2... | SCAM/digital_arrest | SAFE/legitimate | 0.474 | SUSPICIOUS | Paraphrased scenario: 'RBI Verification Department' + 'secure account' + 'funds returned' never appears in this wording in training (templates say 'RBI safe account'); no threat words, so P(scam) stays below 0.5. Rules catch payment + authority and the fusion rule raises it to SUSPICIOUS. |
| 2 | hand_test | missed_scam | english | Your parcel from Dubai has arrived at Mumbai Customs. Pay Rs 14,500 duty via UPI to receive it. Unclaimed parcels are reported to police. | SCAM/courier_customs | SAFE/legitimate | 0.278 | SAFE | Hard even for humans: genuine customs duty notices exist. The scam cue is 'Pay ... via UPI' plus a police threat; the model treats customs+duty vocabulary as legitimate (our legit FedEx customs template mentions duty), and only one high-risk tactic is found, so the pipeline also says SAFE. Missed scam. |
| 3 | hand_test | missed_scam | english | HDFC Bank: Your KYC is incomplete. Account will be frozen in 24 hours. Complete it here: hdfc-kyc-fast.in and share the OTP. | SCAM/kyc_bank_fraud | SAFE/legitimate | 0.446 | SUSPICIOUS | Shorter, terser KYC message than the templates and a .in look-alike domain (hdfc-kyc-fast.in) that the link rule does not treat as suspicious (only .top/.xyz/.cc etc.). Fusion rescues it to SUSPICIOUS via urgency + OTP request. |
| 4 | hand_test | missed_scam | english | BESCOM: Your power will be disconnected tonight 9:30 PM as last month's bill is unpaid. Contact officer on 8765432109 and pay Rs 10 via link. | SCAM/utility_disconnection | SAFE/legitimate | 0.363 | SUSPICIOUS | BESCOM is named in many legitimate bill templates, so the brand pulls the probability toward SAFE; the scam cue (call an 'officer', pay Rs 10 via link) is only partly captured. Pipeline says SUSPICIOUS. |
| 5 | hand_test | category | kanglish | FedEx parcel nimma hesarinalli block aagide, illegal items anta customs hedaridhe. Aadhaar copy kalisi, ivattu mugiyuvudaralli. | SCAM/courier_customs | SCAM/digital_arrest | 0.588 | SUSPICIOUS | Kanglish courier message containing 'illegal items' + 'customs' + 'Aadhaar copy': these words dominate the digital_arrest templates, so the category goes to digital_arrest. Arguably a borderline label (courier scams are the entry point of digital-arrest scams). |
| 6 | hand_test | category | english | Hello sir, I am the manager of your bank. We detected a suspicious transaction of Rs 48,000. Please read out the OTP so I can cancel it, quickly, there are o... | SCAM/kyc_bank_fraud | SCAM/courier_customs | 0.515 | SCAM | Fake bank-manager OTP call labelled kyc_bank_fraud; predicted courier_customs because 'suspicious transaction' / 'cancel it' resemble courier 'blocked/flagged' templates. The category head relies on surface words more than the scenario. |
| 7 | hand_test | category | english | FASTag: Your tag is blacklisted. Recharge immediately at fastag-recharge-help.cc or face a fine at toll plazas. | SCAM/utility_disconnection | SCAM/kyc_bank_fraud | 0.908 | SCAM | FASTag is labelled utility_disconnection in our scheme, but the message ('tag blacklisted', recharge link) reads like a KYC/bank wallet scam. Label-scheme ambiguity rather than a pure model error. |
| 8 | test | missed_scam | english | ARAMEX AWB 185188888067 IS BLOCKED, CONTENTS FLAGGED AS ILLEGAL. SEND YOUR ID PROOF AND ADDRESS TO +91 6782546314 TO AVOID POLICE COMPLAINT. REPLY TODAY. | SCAM/courier_customs | SAFE/legitimate | 0.432 | SUSPICIOUS | ALL-CAPS noise variant of an unseen template family (AWB blocked). MuRIL is cased and capitalised words tokenize into unusual pieces, lowering P(scam); fusion still flags it as SUSPICIOUS. |
| 9 | test | missed_scam | hinglish | apni begunahi sabit karne ke liye ₹11,200 rbi safe account 3083708164 me transfer karo. verification ke baad poora paisa wapas mil jayega. cyber crime branch... | SCAM/digital_arrest | SAFE/legitimate | 0.361 | SUSPICIOUS | Lowercased noise ('rbi safe account', 'cyber crime branch') of the held-out 'safe RBI account' family; without the threat sentences of other digital-arrest templates the score stays below 0.5. Fusion -> SUSPICIOUS. |
| 10 | test | false_alarm | english | MOM, THE POLICE CAME TO OUR HOUSE FOR PASSPORT VERIFICATION TODAY. IT WAS ROUTINE, THEY JUST CHECKED THE DOCUMENTS AND LEFT. DON'T WORRY. | SAFE/legitimate | SCAM/digital_arrest | 0.798 | SUSPICIOUS | False alarm on a legitimate family message: ALL CAPS + 'POLICE CAME TO OUR HOUSE' looks like a threat; capitals are far more common in scam training text. Fusion keeps it at SUSPICIOUS (not SCAM) because no high-risk tactic is present. |
| 11 | test | category | kanglish | DTDC AWB 774964990913 block aagide, contents illegal anta flag aagide. ID proof mattu address kalisi +91 7384161612 ge, police complaint tappisikollalu. Ivat... | SCAM/courier_customs | SCAM/digital_arrest | 0.825 | SCAM | Courier family 'AWB blocked, contents illegal, police complaint' is held out; 'illegal' + 'police complaint' are digital-arrest cues in training, so the category is digital_arrest. The verdict (SCAM) is correct. |
| 12 | test | category | hinglish | sir, hum institutional trading account kholte hain, ek hafte me 10x return. stockking install karo, pan aur bank statement upload karo, phir activate ke liye... | SCAM/investment_trading | SCAM/job_task_scam | 0.974 | SCAM | Investment message with 'install app', 'upload PAN and bank statement', 'deposit to activate': these are the same steps as task-job scams (deposit to unlock tasks), so the category head picks job_task_scam. Verdict correct. |
| 13 | hand_test | missed_scam | english | This call is recorded. You are accused in a human trafficking investigation. Supreme Court notice no. 4471 has been served. Join the video hearing in 15 minu... | SCAM/digital_arrest | SAFE/legitimate | 0.183 | SUSPICIOUS | Long formal English digital-arrest script with 'human trafficking', 'Supreme Court notice', 'video hearing': none of these exact phrases are in training templates (they use NDPS/money laundering). Shows the limited lexical diversity of synthetic data. Fusion -> SUSPICIOUS. |
| 14 | hand_test | missed_scam | english | Delhi Police Crime Branch: Your phone number was used to send threatening messages to a minister. You face 7 years in prison. Call back within 30 minutes. | SCAM/digital_arrest | SAFE/legitimate | 0.193 | SAFE | Threat ('7 years in prison', 'call back within 30 minutes') without any payment, link or secrecy request; only one high-risk tactic (urgency) plus authority, so the pipeline also says SAFE. Missed scam: first-contact messages that only threaten are hard. |
| 15 | hand_test | missed_scam | hinglish | Aap abhi digital arrest me hain. Kamre ka darwaza band rakhiye, family ko mat bataiye. Police aapko dekh rahi hai. | SCAM/digital_arrest | SAFE/legitimate | 0.159 | SUSPICIOUS | Very short Hinglish digital-arrest message; MuRIL gives low P(scam) (0.16) despite 'digital arrest' + 'family ko mat bataiye'. The hand-written test shows MuRIL over-fits the template style after 3 CPU epochs; the rules find fear + isolation so fusion -> SUSPICIOUS. |

## 5. Latency (CPU, single message, 100 hand-written messages)

| Component | mean ms | p50 ms | p95 ms |
|---|---|---|---|
| TF-IDF+LR | 2.9 | 2.7 | 4.1 |
| Rules | 0.2 | 0.2 | 0.3 |
| muril-base-cased (joint) | 60.0 | 59.8 | 101.7 |
| Full pipeline (ensemble:google/muril-base-cased+tfidf-logreg+rules) | 64.7 | 65.8 | 102.7 |

## 6. Transformer training log

Encoder `google/muril-base-cased`, device cpu, max_len 128, batch 8, lr 5e-05, 1.37 s/step at probe time.

| Epoch | train loss | minutes | val verdict F1 | val category F1 | val span partial F1 |
|---|---|---|---|---|---|
| 1 | 4.132 | 17.5 | 0.864 | 0.170 | 0.123 |
| 2 | 1.927 | 17.5 | 0.788 | 0.201 | 0.515 |
| 3 | 0.994 | 17.3 | 0.883 | 0.323 | 0.610 |

Raw metrics: `reports/metrics_eval.json`, `reports/metrics_baseline.json` (includes val and flat-category scores).
