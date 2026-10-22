# ScamShield: 10-slide outline for the EL review

1. **Title**: "Explainable Detection of Digital-Arrest and Financial Scam Messages in Code-Mixed Indian Languages".
   Team, guide, RVCE CSE, NLP EL. One-line pitch: *"Paste a message or a call recording; ScamShield tells you if it is a scam, why, in English and Kannada."*

2. **Problem and motivation**: digital-arrest modus operandi (fake CBI/police/customs, "parcel with drugs",
   "Aadhaar in money laundering", "stay on video call", "transfer to safe RBI account"), elderly victims, related SMS
   scams (KYC, electricity, task jobs, trading groups, KBC, sextortion). Code-mixing example: "nimma parcel alli drugs sikkide".
   Key message: *digital arrest does not exist in Indian law*.

3. **Objectives and outputs**: verdict + probability, 10-way category, 8 tactic spans, bilingual explanation,
   CPU-only and offline, text + audio input.

4. **Dataset**: no public dataset, so we built one: 48 scam + 34 legit template families in 5 language variants,
   slot filling, noise (typos, caps, SMS-speak, emojis), span markup giving exact offsets, validator. Family-level splits
   plus a 318-message hand-written test set. Show the statistics table from the dataset card. Be explicit: *synthetic*.

5. **Methods 1: baselines**: TF-IDF (char 2–5 + word) + logistic regression; multilingual regex tactic lexicon with a
   negation guard ("never share your OTP" is not a request).

6. **Methods 2: joint MuRIL model**: shared encoder; verdict head, category head, BIO token head; sub-word alignment
   via offset mapping; CPU training budget and early stopping; hierarchical category decoding; fusion rule; template explainer (EN/KN).
   Architecture diagram from the README.

7. **Results**: table baseline vs MuRIL on the template test and hand-written test (verdict macro-F1, category macro-F1,
   span F1 exact/partial). Use `reports/RESULTS.md` numbers only. Show one confusion matrix.

8. **Analysis**: per-language breakdown chart; 3–4 error examples (police advisory flagged, noisy Kanglish missed,
   category confusion KYC vs utility); latency per message on CPU.

9. **Live demo**: web UI (examples dropdown, highlights, EN/ಕನ್ನಡ toggle), audio upload, WhatsApp bot design.

10. **Limitations, ethics, future work**: synthetic data and the honest gap to real data; no personal data;
    misuse risk of templates; future: consent-based real data, IndicTrans2 for more languages, WhatsApp/browser
    extension deployment, user-feedback loop. Close with the 1930 / cybercrime.gov.in message.
