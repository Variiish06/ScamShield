# PROGRESS

(MORNING SUMMARY will be inserted at the top at the end of the build.)

## 2026-10-23 M0 — Scaffold
- Repo layout, venv (.venv, Python 3.13.7), requirements.txt, Makefile, run.ps1, run.sh, DECISIONS.md created.
- CPU-only machine (no CUDA), 15.6 GB RAM.

## 2026-10-23 M1 — Dataset
- 48 scam template families + 34 legit families (hand-written, 2-5 language variants each), slot filling, span-preserving noise.
- 164 hand-written scam seeds + 154 legit seeds -> separate `hand_test` (318 rows, never augmented).
- Total ~3,980 examples; validator passes (0 problems, no family leakage). Dataset card generated from real stats.
- Note: split by family gives ~57/18/18, not 70/15/15 (few families per category) — documented in the card.

## 2026-10-23 M2 — Baselines
- TF-IDF (char_wb 2-5 + word 1-2) + LogisticRegression for verdict and category -> models/baseline.joblib, reports/metrics_baseline.json.
- Verdict acc: val 0.970, test 0.907, hand_test 0.912. Category (hierarchical) macro-F1: test 0.352, hand_test 0.740.
- Rule-based tactic detector (src/scamshield/tactics/rules.py): partial-overlap span F1 test 0.760, hand_test 0.734; exact F1 ~0.2 (rule spans are shorter than gold clause-level spans).
- Weakness: category on *unseen template families* is poor (whole scenarios held out, only 2-8 train families per category).
