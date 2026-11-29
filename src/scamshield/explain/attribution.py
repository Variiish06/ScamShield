"""Word-importance explanations for the model's scam probability (explainable AI).

Two model-agnostic methods, both treating the MuRIL + TF-IDF ensemble as a black box:

* ``occlusion`` (default, fast): remove one word at a time and measure how much the scam probability drops.
  weight(word) = p(full message) - p(message without that word). Positive = the word pushes towards SCAM.
* ``lime`` (slower, more robust to word interactions): score many random copies of the message with words
  removed, then fit a weighted linear model (Ribeiro et al., 2016, "Why should I trust you?"). Its
  coefficients are the word weights; R^2 says how well the linear model imitates the real one.

Words are whitespace tokens, so Kannada and Devanagari words (with vowel signs) stay whole. Long messages are
explained in groups of neighbouring words to keep the number of model calls bounded.
"""
from __future__ import annotations

import re
import time
from typing import Callable, Dict, List

import numpy as np

MAX_UNITS = 60       # explain at most this many words or word groups
LIME_SAMPLES = 160   # random perturbations for LIME
LIME_KERNEL = 0.25   # kernel width on cosine distance, as in LIME's text explainer (25 on a 0-100 scale)


def _units(text: str) -> List[List[int]]:
    """Whitespace tokens as [start, end], merged into at most MAX_UNITS groups of neighbours."""
    toks = [[m.start(), m.end()] for m in re.finditer(r"\S+", text)]
    if len(toks) <= MAX_UNITS:
        return toks
    size = -(-len(toks) // MAX_UNITS)
    return [[toks[i][0], toks[min(i + size, len(toks)) - 1][1]] for i in range(0, len(toks), size)]


def _without(text: str, units: List[List[int]], keep: np.ndarray) -> str:
    """Rebuild the message keeping only the units where keep is True."""
    return " ".join(text[s:e] for (s, e), k in zip(units, keep) if k)


def explain_words(text: str, predict: Callable[[List[str]], List[float]], method: str = "occlusion",
                  seed: int = 0) -> Dict:
    """Return per-word weights for ``predict`` (a function from texts to scam probabilities)."""
    t0 = time.perf_counter()
    text = (text or "").strip()
    units = _units(text)
    n = len(units)
    if n == 0:
        return {"method": method, "base_p": 0.0, "units": [], "n_model_calls": 0, "ms": 0.0}
    base_p = float(predict([text])[0])
    extra: Dict = {}
    if method == "lime":
        rng = np.random.default_rng(seed)
        masks = np.ones((LIME_SAMPLES, n), dtype=bool)
        for row in masks[1:]:  # row 0 = the original message
            k = rng.integers(1, n + 1) if n > 1 else 1
            row[rng.choice(n, size=min(k, n), replace=False)] = False
        preds = np.array(predict([_without(text, units, m) for m in masks]), dtype=float)
        kept = masks.sum(1)
        dist = 1 - np.sqrt(kept / n)  # cosine distance between the original and the perturbed bag of words
        w = np.exp(-(dist ** 2) / LIME_KERNEL ** 2)
        from sklearn.linear_model import Ridge
        lin = Ridge(alpha=1.0).fit(masks.astype(float), preds, sample_weight=w)
        weights = lin.coef_
        extra = {"r2": round(float(lin.score(masks.astype(float), preds, sample_weight=w)), 3),
                 "intercept": round(float(lin.intercept_), 4)}
        calls = LIME_SAMPLES + 1
    else:
        method = "occlusion"
        eye = ~np.eye(n, dtype=bool)
        preds = np.array(predict([_without(text, units, m) for m in eye]), dtype=float)
        weights = base_p - preds
        calls = n + 1
    out = [{"start": s, "end": e, "text": text[s:e], "weight": round(float(wt), 4)} for (s, e), wt in zip(units, weights)]
    ranked = sorted(out, key=lambda u: -u["weight"])
    return {
        "method": method, "base_p": round(base_p, 4), "units": out,
        "top_scam": [u for u in ranked if u["weight"] > 0][:5],
        "top_safe": [u for u in ranked[::-1] if u["weight"] < 0][:3],
        "n_model_calls": calls, "ms": round((time.perf_counter() - t0) * 1000, 1), **extra,
    }
