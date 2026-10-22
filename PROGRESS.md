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
