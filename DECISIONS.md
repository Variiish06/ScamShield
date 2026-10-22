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
