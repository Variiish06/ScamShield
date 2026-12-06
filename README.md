# ScamShield

**Explainable Detection of Digital-Arrest and Financial Scam Messages in Code-Mixed Indian Languages**
NLP Experiential Learning project, RVCE Bengaluru (3rd-year CSE).

ScamShield takes a **message** (SMS / WhatsApp text) or a **call recording / voice note** and returns:

1. a **verdict**: `SCAM` / `SUSPICIOUS` / `SAFE` with a probability,
2. a **scam category** (digital_arrest, kyc_bank_fraud, utility_disconnection, job_task_scam, investment_trading,
   lottery_prize, sextortion_blackmail, courier_customs, other_scam, legitimate),
3. **highlighted tactic spans**: the exact words that show manipulation (authority impersonation, urgency,
   isolation/secrecy, payment demand, personal-info request, suspicious link/app, too-good-to-be-true, fear/legal threat),
4. a short **explanation and advice in English and Kannada**, always ending with:
   *"Digital arrest does not exist in Indian law. Never transfer money during a call. Report at 1930 or cybercrime.gov.in."*

It works fully **offline on a CPU laptop**: no paid APIs, no API keys.

## Why this matters

"Digital arrest" scams have become one of India's most damaging frauds. Callers pose as CBI, ED, Mumbai Police,
customs, TRAI or RBI officers, claim that a FedEx parcel "contained drugs" or that the victim's Aadhaar is "linked to
money laundering", keep the victim on a video call for hours ("don't disconnect, don't tell anyone") and make them
transfer savings to a "safe RBI account". Elderly people are hit hardest. Related scams are just as common: fake KYC and
electricity-disconnection SMS, Telegram "like this video" task jobs, fake stock-tip WhatsApp groups, KBC lottery and
sextortion threats. Real messages are **code-mixed**: English + Hindi + Kannada, in native script or romanized
("nimma parcel alli drugs sikkide", "aapka Aadhaar case me hai"), which generic English spam filters handle poorly.
A tool that shows *why* a message is dangerous, in the user's own language, is more useful than a bare label.

## Architecture

```mermaid
flowchart LR
    A[Text message] --> N[Normalise / truncate<br/>empty & emoji-only guard]
    V[Audio: wav/mp3/m4a/ogg] --> W[faster-whisper small int8<br/>auto language detect] --> N
    N --> M{Joint MuRIL model}
    M --> H1[Verdict head<br/>P scam]
    M --> H2[Category head<br/>10 classes]
    M --> H3[BIO token head<br/>8 tactics]
    N --> R[Rule-based multilingual<br/>tactic lexicon]
    H3 --> S[Hybrid spans<br/>rules first]
    R --> S
    H1 --> F[Fusion rule<br/>P scam + high-risk tactic count]
    S --> F
    F --> C[Hierarchical category]
    H2 --> C
    F --> E[Template explainer<br/>English + Kannada]
    C --> E
    S --> E
    E --> O[FastAPI JSON / Web UI / WhatsApp bot]
    B[TF-IDF + LogReg baseline] -. fallback if no transformer .-> F
```

* **Dataset** (`src/scamshield/data/`): 48 hand-written scam template families + 34 legitimate (hard-negative)
  families, each in 2–5 language variants (English, Hinglish, Kanglish, Devanagari, Kannada script), slot-filled and
  noised to ~3,660 examples, plus **318 hand-written seed messages** held out as a separate test set.
  Tactic spans come from inline template markup, so every character offset is exact (checked by a validator).
  See [`data/DATASET_CARD.md`](data/DATASET_CARD.md).
* **Baselines** (`models/baseline.py`, `tactics/rules.py`): TF-IDF char 2–5 + word 1–2 n-grams with logistic
  regression; a regex lexicon per tactic covering English, romanized Hindi/Kannada and native scripts.
* **Transformer** (`models/joint.py`, `models/train_transformer.py`): `google/muril-base-cased` with one shared
  encoder and three heads (verdict, category, BIO tactic tagging aligned to WordPiece offsets).
  Fallback encoders: IndicBERTv2 → XLM-R → mBERT. If no transformer is trained, the app uses the baseline.
* **Fusion rule** (`pipeline.py`): with *p* = P(scam) and *h* = number of distinct high-risk tactics
  (all except authority impersonation):
  `SCAM` if p ≥ 0.80 or (p ≥ 0.50 and h ≥ 2); `SUSPICIOUS` if p ≥ 0.50 or h ≥ 2 or (p ≥ 0.30 and h ≥ 1); else `SAFE`.
* **Explanations** (`explain/generator.py`): templates only, no LLM; English and Kannada script.

## Added in version 2

| Feature | Where | What it does |
|---|---|---|
| **Live call** | `api/live.py`, `app/static/live.js`, `mic-worklet.js` | The browser records the microphone at 16 kHz, cuts the audio at pauses (simple voice-activity detection) and streams each sentence over a WebSocket (`/ws/live`). The server transcribes it with Whisper and re-scores the whole call, so the verdict updates after every sentence. A recorded call can be played through the same path for demos. |
| **Word importance (XAI)** | `explain/attribution.py`, `POST /explain/words` | Shows which words push the scam probability up or down. **Occlusion**: remove one word at a time, weight = drop in probability. **LIME**: score ~160 randomly edited copies and fit a weighted linear model; R² reports how faithful the fit is. Both explain the real ensemble as a black box. |
| **Link, number and payment risk** | `risk/entities.py` (in every analysis as `risk`) | Finds links, phone numbers, UPI IDs, e-mails and amounts and rates them offline: look-alike bank domains (`sbi-yono-pan.cc`, `amaz0n-offers.xyz`), shorteners, `.apk` downloads, raw-IP links, cheap TLDs, foreign numbers, UPI IDs; official domains and helplines are marked official. Display-only: it does not change the verdict, so the evaluation numbers stay valid. |
| **New UI** | `app/static/` | Sidebar app with Message, Live call, Recording, How it works and Results pages, in the visual language of [OptiTeach](https://github.com/VasaShashank/OptiTeach): colour carries meaning (red pen = scam, caution = suspicious, tick = safe, highlighter = manipulative words). Light / Dark / **Projector** themes. Still offline, no build step. |

## Setup

Requires Python 3.10+ (developed on 3.13). About 3 GB of disk for the venv and models.

**Windows (PowerShell)**
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python -m pip install -r requirements.txt
# or simply:  .\run.ps1 setup
```
If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope Process Bypass`.

**macOS / Linux**
```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r requirements.txt
# or:  make setup   /   ./run.sh setup
```
(On a CUDA machine, install the CUDA torch wheel instead; the code picks the GPU automatically.)

**Trained models.** They are about 850 MB, too large for git, so they are attached to the
[models-v1 release](https://github.com/Variiish06/ScamShield/releases/tag/models-v1). Download and unpack them with:
```bash
.\run.ps1 models      # Windows   (or  ./run.sh models  /  make models)
```
This creates `models/baseline.joblib` and `models/transformer/`. To train them yourself instead: `.\run.ps1 train`
(about 1 hour on a CPU).

## Run

```bash
make app            # or  .\run.ps1 app   /   ./run.sh app
```
Opens **http://localhost:8000**. Check a message (or pick one from "Try an example…"), analyse a call live on the Live call page, or upload a recording.

API:
```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/analyze/text -H "Content-Type: application/json" \
     -d '{"text": "Main CBI officer bol raha hoon, kisi ko mat batana, 2 lakh RBI safe account me transfer karo"}'
curl -X POST http://localhost:8000/analyze/audio -F "file=@data/samples/audio/scam_digital_arrest_en.wav"
```
Interactive API docs: http://localhost:8000/docs

Environment switches: `SCAMSHIELD_BACKEND=baseline` (skip the transformer), `SCAMSHIELD_AUDIO=0` (disable audio),
`SCAMSHIELD_WHISPER=base` (smaller ASR model), `PORT=8080`, `SCAMSHIELD_NO_BROWSER=1`.

## Retrain / reproduce

```bash
make data    # regenerate dataset (seed 42) + validate + dataset card
make train   # TF-IDF baselines (~1 min) + joint MuRIL model (~30 min on an 8-core CPU)
make eval    # reports/RESULTS.md, figures, metrics json
make test    # pytest
```
Windows: `.\run.ps1 data`, `.\run.ps1 train`, `.\run.ps1 eval`, `.\run.ps1 test`.
Trained weights go to `models/` (git-ignored; ~950 MB for MuRIL). Sample audio: `python scripts/make_audio_samples.py`.

## Results (summary)

All numbers come from `make eval` on this machine (CPU). The dataset is **synthetic**; treat the scores as upper bounds.
"Template test" = template families never seen in training; "hand-written test" = 318 independently written messages.
"Pipeline flagged" = final verdict after the fusion rule, with SUSPICIOUS or SCAM counted as flagged.

| System | Template test: pipeline flagged acc | Template test: category macro-F1 | Hand-written test: verdict macro-F1 (model only) | Hand-written test: pipeline flagged acc | Hand-written test: category macro-F1 |
|---|---|---|---|---|---|
| TF-IDF + LogReg (baseline) | 0.931 | 0.352 | 0.912 | 0.937 | 0.740 |
| MuRIL joint model | 0.987 | 0.433 | 0.728 | 0.906 | 0.353 |
| **Ensemble (runtime default)** | **0.997** | **0.469** | 0.736 | **0.950** | 0.522 |

| Tactic span detector (hand-written test) | Exact F1 | Partial-overlap F1 |
|---|---|---|
| Rule lexicon | 0.233 | 0.733 |
| MuRIL token classifier | 0.265 | 0.508 |
| Hybrid: rules + MuRIL (shown in the app) | 0.239 | 0.735 |

Latency: about 65 ms per message for the full pipeline on CPU (TF-IDF alone ~3 ms).
Honest takeaways: MuRIL generalises better to *unseen scenarios* but over-fits the template *style* after 3 CPU epochs,
so on hand-written Hinglish/Kanglish it misses many scams on its own. The ensemble plus the rule-based fusion recovers most of them:
on the hand-written test the pipeline misses 14 of 164 scams and wrongly flags 2 of 154 legitimate messages. The ensemble was picked after seeing the hand-written test results
(see `DECISIONS.md` #14), so its hand-written-test numbers are optimistic.

Full tables, confusion matrices, per-language breakdown, error analysis and latency: [`reports/RESULTS.md`](reports/RESULTS.md).

## WhatsApp bot (stub, off by default)

`src/scamshield/api/whatsapp.py` exposes `POST /whatsapp/webhook`, which replies in TwiML, so the rest of the app needs no credentials.
1. Create a free Twilio account → *Messaging → Try it out → Send a WhatsApp message* (sandbox) and join the sandbox from your phone.
2. Start ScamShield (`make app`) and expose it: `ngrok http 8000`.
3. In the sandbox settings set **When a message comes in** to `https://<your-ngrok-id>.ngrok-free.app/whatsapp/webhook` (POST).
4. Forward a suspicious message to the sandbox number; the bot replies with the verdict and EN/KN explanation.
5. For voice notes, set `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN` so the bot can download the media.

## Screenshots

_Placeholder: add screenshots of the web UI (desktop + mobile) here._

## Team

_Placeholder: names, USNs, guide._

## Limitations

* **The dataset is synthetic and semi-automatically labelled.** It was written by the project team (with an AI
  coding assistant) from public descriptions of scam patterns. Real scam traffic is more varied, so real-world accuracy
  will be lower than the numbers reported here.
* Spans reflect the template author's judgement; one phrase can carry several tactics but gets one label.
* Native-script Hindi/Kannada is a small share of the data; the Kannada/Hindi wording was not reviewed by native linguists.
* Hard negatives that *talk about* scams (police advisories, family warnings) remain the hardest case.
* The ASR model can mis-transcribe heavy code-mixing; the offline TTS samples are English-voice only.
* This is a research prototype: it should support, not replace, human judgement and official reporting channels.

## Future work

* Consent-based collection of real (anonymised) scam messages and call transcripts, e.g. with cyber-cell partners.
* More Indian languages (Tamil, Telugu, Marathi, Bengali) via IndicTrans2 translation of the templates plus native review.
* Deploy the WhatsApp bot and a browser extension that checks messages in WhatsApp Web / Gmail.
* Calibrated probabilities and active learning from user feedback ("this was / wasn't a scam").
* On-device distilled model for low-end Android phones.
