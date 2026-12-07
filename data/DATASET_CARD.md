# ScamShield Dataset Card

## Summary
A **synthetic, semi-automatically labelled** dataset of Indian scam / legitimate messages in English,
romanized Hindi (Hinglish), romanized Kannada (Kanglish), Devanagari Hindi and Kannada script.
There is no public dataset for "digital arrest" and related scams in code-mixed Indian languages, so this one
was built from scratch by the project team (with an AI coding assistant). **No real victim messages or
personal data are included.**

## Approach
1. **Template families** (`src/scamshield/data/templates_*.txt`): each family is one scam/legit *scenario*
   written by hand in 2-5 language variants. Phrases that carry a manipulation tactic are marked inline
   as `[[CODE|phrase]]`, so tactic spans come straight from the template (no manual span labelling).
2. **Slot filling** (`slots.py`): names, agencies, amounts (Rs), case numbers, cities, UPI ids, phone numbers,
   links, OTPs etc. are sampled with a fixed seed (42).
3. **Noise** (`noise.py`, ~45% of examples): typos, ALL CAPS / lowercase, SMS shortening, dropped punctuation,
   emojis. Noise is applied per segment so span offsets stay exact.
4. **Hand-written seeds** (`seeds_scam.txt`, `seeds_legit.txt`): independently written messages with
   hand-marked spans. They are **never augmented** and form the separate `hand_test` set.
5. **Splits by template family**: whole families go to exactly one of train/val/test (stratified by category),
   so test scores measure generalisation to *unseen scenarios*, not unseen slot values. Because there are
   only 4-10 families per scam category, at least one family per category goes to val and test, which makes
   the split closer to 57/18/18 by example count than 70/15/15.

## Labels
* **verdict**: `SCAM` (any scam category) or `SAFE` (`legitimate`). The model is trained on these two;
  `SUSPICIOUS` is produced at inference by the fusion rule (see README / explain module).
* **category**: digital_arrest, kyc_bank_fraud, utility_disconnection, job_task_scam, investment_trading,
  lottery_prize, sextortion_blackmail, courier_customs, other_scam, legitimate.
* **tactic spans** `[start, end, TACTIC]` (character offsets): AUTHORITY_IMPERSONATION, URGENCY_THREAT,
  ISOLATION_SECRECY, PAYMENT_DEMAND, PERSONAL_INFO_REQUEST, SUSPICIOUS_LINK_OR_APP, TOO_GOOD_TO_BE_TRUE,
  FEAR_LEGAL_CONSEQUENCE. Legitimate messages have no spans. Spans do not overlap.
* **language_mix**: english, hinglish, kanglish, hindi_devanagari, kannada_script.

Validation: `python -m scamshield.data.validate` checks every span against its stored substring, label
consistency, duplicate ids, family leakage between splits and identical text across splits.

## Statistics

### Examples per split

| split | n | SCAM | SAFE | spans | noisy |
|---|---|---|---|---|---|
| train | 2444 | 1508 | 936 | 5455 | 670 |
| val | 700 | 520 | 180 | 1878 | 167 |
| test | 700 | 520 | 180 | 2132 | 213 |
| hand_test | 318 | 164 | 154 | 561 | 0 |

### Category by split

| category | train | val | test | hand_test |
|---|---|---|---|---|
| courier_customs | 156 | 52 | 52 | 13 |
| digital_arrest | 364 | 104 | 104 | 42 |
| investment_trading | 156 | 52 | 52 | 19 |
| job_task_scam | 156 | 52 | 52 | 18 |
| kyc_bank_fraud | 260 | 52 | 52 | 21 |
| legitimate | 936 | 180 | 180 | 154 |
| lottery_prize | 104 | 52 | 52 | 13 |
| other_scam | 104 | 52 | 52 | 14 |
| sextortion_blackmail | 104 | 52 | 52 | 12 |
| utility_disconnection | 104 | 52 | 52 | 12 |

### Language mix by split

| language_mix | train | val | test | hand_test |
|---|---|---|---|---|
| english | 532 | 163 | 157 | 132 |
| hindi_devanagari | 409 | 127 | 129 | 17 |
| hinglish | 501 | 141 | 142 | 80 |
| kanglish | 556 | 149 | 135 | 72 |
| kannada_script | 446 | 120 | 137 | 17 |

### Tactic spans by split

| tactic | train | val | test | hand_test |
|---|---|---|---|---|
| AUTHORITY_IMPERSONATION | 1023 | 364 | 468 | 116 |
| URGENCY_THREAT | 948 | 266 | 312 | 69 |
| ISOLATION_SECRECY | 416 | 104 | 104 | 34 |
| PAYMENT_DEMAND | 832 | 416 | 260 | 89 |
| PERSONAL_INFO_REQUEST | 520 | 156 | 260 | 53 |
| SUSPICIOUS_LINK_OR_APP | 676 | 156 | 312 | 68 |
| TOO_GOOD_TO_BE_TRUE | 572 | 208 | 156 | 67 |
| FEAR_LEGAL_CONSEQUENCE | 468 | 208 | 260 | 65 |

Template families: train 55, val 15, test 15.

## Limitations
* **Synthetic**: messages are generated from a limited number of hand-written templates, so vocabulary and
  sentence patterns are far less diverse than real scam traffic. Scores on the template test set are
  optimistic; the hand-written test set is the more honest estimate and is still written by the same authors.
* Spans are defined by the template author's view of which phrase carries which tactic; span boundaries are
  subjective and one phrase may carry more than one tactic (only one label is stored).
* Romanization of Hindi/Kannada is not standardised; native-script text is a small share of the data.
* Kannada/Hindi were written by non-expert annotators; wording may sound unnatural to native speakers.
* Real scams evolve quickly (new agencies, new apps); the model will go stale.

## Ethics
* No real phone numbers, accounts or people appear: names, links and UPI ids are fictional; the links are
  deliberately non-working look-alike strings and should not be visited.
* The dataset is intended for defensive research and awareness. Scam templates could in principle be reused
  by fraudsters; they mirror publicly reported patterns and give no operational uplift beyond what
  is already in news and government advisories.
* Real-data collection in future work must be consent-based and anonymised.
