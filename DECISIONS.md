# DECISIONS

Running log of judgement calls made autonomously (no human available during the build).

1. **Python 3.13.7** is what is installed; requirement is 3.10+, so kept. torch 2.14.1 CPU wheel from the PyTorch CPU index.
2. **Native-script templates are hand-written**, not transliterated (indic-transliteration not used) — fewer deps and more natural text.
3. **Span generation**: templates are written with inline markup `[[TACTIC|phrase]]` and `{slot}` placeholders; the builder strips the markup and records exact char offsets. The validator re-checks offsets.
4. **Split by template family**: every template (seed or hand template) has a family id; whole families go to a single split. A separate hand-written-only test set is built from the hand-written seeds (never augmented, never in train).
5. **Verdict label** = SCAM for scam categories, SAFE for `legitimate`. SUSPICIOUS is only produced at inference by the fusion rule (see M6) — the training data has no SUSPICIOUS class; a small number of ambiguous hard-negatives are discussed in the dataset card.
6. **Hierarchical category decoding**: the flat category head over-predicts `legitimate` (largest class) on unseen
   scam scenarios. At inference the category is chosen as the best *scam* category if the verdict head says SCAM,
   else `legitimate`. Both flat and hierarchical scores are kept in `reports/metrics_*.json`.
7. **Rule tactic detector** is regex-based with a negation guard (skips PAYMENT/PERSONAL_INFO/LINK matches in
   sentences containing "never/do not/na karein/ಬೇಡ...") so safety advice like "never share your OTP" is not flagged.
8. **One joint transformer instead of two fine-tunes**: Model A (verdict + category heads on [CLS]) and Model B
   (BIO token head) share one MuRIL encoder and are trained together (sum of three cross-entropy losses). This halves
   CPU training time and inference latency. Encoder LR 3e-5, heads 20x higher, batch 16, max_len 128 (no training
   example exceeds 113 MuRIL tokens), 3 epochs, early stopping (patience 1) on mean(val verdict F1, val category F1,
   val span partial F1). Probe measured ~2.4-4 s/step on 8 CPU threads → ~6-10 min/epoch, so **no subsampling** was needed.
9. **Hybrid spans at runtime**: displayed spans = transformer spans ∪ non-overlapping rule spans. For a final SAFE
   verdict only high-risk tactic spans are kept (a bank name in a genuine OTP SMS is not "impersonation").
10. **Fusion rule** (pipeline.py): p = P(scam), h = #distinct high-risk tactics (all except AUTHORITY_IMPERSONATION).
    SCAM if p≥0.80 or (p≥0.50 and h≥2); SUSPICIOUS if p≥0.50 or h≥2 or (p≥0.30 and h≥1); else SAFE.
    Thresholds were set by hand (not tuned on test).
11. **Safety advice is appended to every explanation**, including SAFE, since the brief says the advice must always appear.
12. **Audio**: faster-whisper 1.2.1 breaks with PyAV 19 (`metadata_errors` kwarg) → pinned `av==15.1.0`.
    Sample audio is generated offline with pyttsx3 (Windows SAPI). Only English voices are installed, so the Hinglish
    sample is read with an English voice and transcribes poorly; real Hindi/Kannada recordings should be used for testing.
13. **Offline UI**: no CDN fonts/scripts; system font stack with Nirmala UI / Noto for Kannada and Devanagari.
14. **Runtime default = 50/50 ensemble (MuRIL + TF-IDF)**. MuRIL alone (3 CPU epochs) beat TF-IDF on the template
    test but was much worse on the hand-written test (verdict macro-F1 0.728 vs 0.912): it is conservative (0 false
    alarms, but missed 82/164 hand-written scams, mostly Hinglish/Kanglish). On the template-based val set MuRIL scored
    0.603 vs ensemble 0.591 vs TF-IDF 0.584 (mean of verdict and category macro-F1), so val could not reveal the gap.
    The ensemble was chosen **after** seeing the hand-test result; this is stated in RESULTS.md. Weights are a fixed
    0.5/0.5, not tuned. `SCAMSHIELD_BACKEND=transformer|baseline` switches to a single model.
15. **Training run 1 abandoned** (batch 16, lr 3e-5): after epoch 1 the token head predicted only "O" (val span F1 0.0).
    Run 2 used batch 8 / lr 5e-5 (2x more updates in the same compute, still 3 epochs); log of run 1 kept in
    `train_transformer_run1.log` (git-ignored). Each epoch took ~17.5 min on CPU, under the 40 min budget.
16. **Word-level BIO decoding**: each word takes the tag of its first sub-word and spans < 3 chars are dropped. This
    removed fragmented spans like "disc|onnect" with two labels. Gold spans survive the encode/decode round trip for
    2217/2268 training examples (the rest start or end mid-token).
17. **SAFE verdicts show no highlights**; if high-risk phrases were found anyway the response carries a note
    ("Some scam-like words were found, but overall the message looks safe.").
18. **Error analysis**: 15 examples spread over error types (missed scam / false alarm / wrong category) and both test
    sets; reasons are hand-written in `reports/error_notes.json` after reading each example.
19. **Hybrid span priority = rules first**, MuRIL spans fill only non-overlapping gaps. Justified on validation:
    rule partial span F1 0.807 vs MuRIL 0.610 on val (`metrics_baseline.json`, train log). Earlier MuRIL-first merging
    produced split phrases ("kisi" ISOLATION + "ko mat batana" FEAR). Rule matches are extended to the end of the word.
20. **Explanation wording**: "very likely a scam" only when P(scam) ≥ 0.8; SCAM verdicts reached through the fusion rule
    say "likely a … : it shows several scam warning signs (model scam probability N%)".
21. **UI redesign (Nov 2026)** after review feedback that the first UI looked generic. The new UI follows the visual
    language of OptiTeach (github.com/VasaShashank/OptiTeach): a "teacher's planner" where colour carries meaning
    (red pen = scam, caution = suspicious, tick = safe, highlighter = manipulative words), a left sidebar with grouped
    pages, and Light / Dark / Projector themes. The CSS was written for ScamShield, not copied. Still offline: no web
    fonts (Atkinson Hyperlegible Next and Mono are bundled as woff2 files under the SIL Open Font License), no CDN, no build step.
22. **Word importance = occlusion (default) and LIME**, both model-agnostic and run on the real ensemble probability.
    SHAP was not added: on CPU a KernelSHAP run over MuRIL takes minutes per message. Words are whitespace tokens so
    Kannada/Devanagari words with vowel signs stay whole; messages over 60 words are explained in neighbouring groups.
    Occlusion weights are small for very confident messages (p ≈ 0.95) because many cues are redundant; LIME, which
    removes many words at once, shows clearer weights in that case. LIME uses 160 samples, kernel width 0.25, Ridge.
23. **Link / number / UPI risk check is display-only**: it does not change the verdict, so the reported evaluation
    numbers stay valid. Rules: official-domain allow-list, brand name in a non-official domain (after undoing digit
    look-alikes like amaz0n), edit distance ≤ 2 to an official name, shorteners, raw IP, .apk, cheap TLDs, http,
    foreign phone numbers, UPI IDs (known handles). No network lookups.
24. **Live call**: browser AudioWorklet at 16 kHz + an energy-based voice activity detector cuts the audio at pauses
    (≥ 600 ms silence, max 7 s per chunk) and streams float32 PCM over a WebSocket. Each chunk is transcribed on its
    own with faster-whisper small (temperature 0, no fallback retries, all CPU cores), with the last 200 characters of
    the transcript as the prompt; the whole transcript is re-analysed after every chunk. Measured on the sample call:
    3.5–6 s per 5 s chunk on an 8-core laptop CPU. Fixed 5 s cuts split words; pause-based cuts did not.
    A "play a recorded call" option feeds a sample file through the same path, for demos in noisy rooms.
