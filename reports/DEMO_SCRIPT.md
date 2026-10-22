# ScamShield: 5-minute demo script

**Before the demo** (2 minutes earlier): run `.\run.ps1 app` (Windows) or `make app`, wait for
"Application startup complete", open http://localhost:8000. Do one throw-away analysis so the model is warm.
For the audio part, do one throw-away upload first: the first transcription loads Whisper (about 10–20 s).
Have `data/samples/audio/scam_digital_arrest_en.wav` ready in a file dialog.

---

### 0:00–0:40 Problem (talk, no clicks)
"Digital-arrest scams: someone claiming to be CBI or Mumbai Police says your parcel had drugs or your Aadhaar is in a
money-laundering case, keeps you on a video call and makes you transfer money to a 'safe RBI account'. These messages
are code-mixed: Hinglish, Kanglish, native scripts. We built ScamShield to say *whether* a message is a scam and *why*,
in English and Kannada, fully offline on a laptop CPU."

### 0:40–1:40 Example 1: "Digital arrest (Hinglish)"
* Pick it from **Try an example**. It analyses automatically.
* Point at: the red **SCAM** badge and probability; the category **digital arrest**; the coloured highlights:
  *CBI officer* (authority), *money laundering* (fear), *kisi ko phone mat kijiye* (the model tags this as fear rather than isolation, an honest imperfection worth mentioning),
  *RBI safe account me transfer karo* (payment).
* Say: "Each colour is a manipulation tactic. These come from our MuRIL token classifier merged with a multilingual rule lexicon."

### 1:40–2:20 Kannada explanation
* Click **ಕನ್ನಡ**. Read the first sentence aloud, then the advice line: digital arrest does not exist in Indian law,
  never transfer money during a call, report at 1930 / cybercrime.gov.in.
* "The explanations are template-based, not an LLM, so they are predictable and always contain the official advice."

### 2:20–3:10 Hard negatives: the most important part
* **"Legit: bank OTP (tricky)"**: should be **SAFE**. "It contains OTP, a bank name and an amount, but *Do not share this
  OTP* is safety advice, not a request. Our rules have a negation guard for this."
* **"Legit: police at home (tricky)"** (Kanglish): mentions police at the house, routine passport verification.
* **"Legit: police advisory (tricky)"**: talks about "digital arrest" itself and comes out **SAFE**, with the note
  "Some scam-like words were found, but overall the message looks safe". Say: "Awareness messages use the same words
  as scams; this is the hardest kind of hard negative."

### 3:10–3:50 Other languages / categories
* **"Electricity disconnection (Kannada)"** (Kannada script): comes out **SUSPICIOUS**, not SCAM, and the category is
  wrong (digital_arrest). Use it to show *why the fusion rule exists*: the model probability is low (~24%) because
  native Kannada script is only ~3% of the training data (70 of 2,268 examples), but the rules find urgency (ಇಂದು ರಾತ್ರಿ, ತಕ್ಷಣ) and payment
  (₹10 ಪಾವತಿಸಿ), so the message is still flagged.
* **"Task job scam (Hindi)"** (Devanagari): SCAM with too-good-to-be-true + payment + Telegram link highlighted;
  the category says investment_trading instead of job_task_scam (a known confusion; both are "pay to earn" scams).
* Optional: type a live variant, e.g. `nimma parcel alli drugs sikkide, CBI officer jote video call alli iri, yarigu helabedi`.

### 3:50–4:30 Audio
* Expand **Or upload a call recording**, upload `scam_digital_arrest_en.wav`, click **Transcribe & check**.
* "Whisper small (int8) runs offline on the CPU, auto-detects Hindi/Kannada/English, and the transcript goes through the same pipeline."

### 4:30–5:00 Results and honesty
* Show `reports/RESULTS.md`: baseline vs MuRIL on both test sets, span F1, per-language table.
* Close: "The dataset is synthetic and semi-automatically labelled, so these numbers are upper bounds; real-world testing
  with consented data is the next step. The WhatsApp bot webhook is ready for a Twilio sandbox."

**Fallbacks:** if the transformer fails to load, the app shows `model_used: baseline:tfidf-logreg+rules` and still works.
If audio fails, set `SCAMSHIELD_AUDIO=0` and skip that section.
