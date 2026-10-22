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
