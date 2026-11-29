"""End-to-end inference pipeline: classifier + tactic spans + fusion rule + bilingual explanation.

Backends (override with env ``SCAMSHIELD_BACKEND=ensemble|transformer|baseline``; default ``auto``):
* ``ensemble`` (auto default when both are trained): 50/50 average of MuRIL and TF-IDF probabilities;
  spans = rule spans + non-overlapping MuRIL BIO spans.
* ``transformer``: joint MuRIL model (verdict, category, BIO spans) + rule spans.
* ``baseline``: TF-IDF + LogisticRegression + rule-based tactic detector (always available fallback).

Fusion rule (documented in README / DECISIONS):
  p = model P(scam); h = number of distinct *high-risk* tactics (all except AUTHORITY_IMPERSONATION)
  SCAM        if p >= 0.80, or (p >= 0.50 and h >= 2)
  SUSPICIOUS  if p >= 0.50, or h >= 2, or (p >= 0.30 and h >= 1)
  SAFE        otherwise
"""
from __future__ import annotations

import os
import re
import time
from typing import Dict, List, Optional

import joblib

from .data.schema import CATEGORIES, ROOT
from .explain.generator import explain
from .models.decode import hierarchical_category
from .risk.entities import extract_entities
from .tactics.rules import detect_tactics

MAX_CHARS = 2000
HIGH_RISK = {"URGENCY_THREAT", "ISOLATION_SECRECY", "PAYMENT_DEMAND", "PERSONAL_INFO_REQUEST",
             "SUSPICIOUS_LINK_OR_APP", "TOO_GOOD_TO_BE_TRUE", "FEAR_LEGAL_CONSEQUENCE"}
T_SCAM, T_SUSP, T_LOW = 0.80, 0.50, 0.30


def fuse(p_scam: float, tactics: List[str]) -> str:
    """Combine model probability with the number of distinct high-risk tactics."""
    h = len(set(tactics) & HIGH_RISK)
    if p_scam >= T_SCAM or (p_scam >= T_SUSP and h >= 2):
        return "SCAM"
    if p_scam >= T_SUSP or h >= 2 or (p_scam >= T_LOW and h >= 1):
        return "SUSPICIOUS"
    return "SAFE"


def merge_spans(primary: List[list], secondary: List[list]) -> List[list]:
    """Union of span lists; secondary spans are added only where they do not overlap primary spans."""
    out = [list(s) for s in primary]
    for s in secondary:
        if all(s[1] <= p[0] or s[0] >= p[1] for p in out):
            out.append(list(s))
    return sorted(out)


class ScamShield:
    """Loads available models once and analyses messages."""

    def __init__(self, backend: Optional[str] = None):
        # auto = ensemble when both models exist (see DECISIONS #14); transformer = MuRIL only; baseline = TF-IDF only
        backend = backend or os.environ.get("SCAMSHIELD_BACKEND", "auto")
        self.backend = backend
        self.baseline = None
        self.transformer = None
        bpath = ROOT / "models" / "baseline.joblib"
        if bpath.exists() and backend in ("auto", "ensemble", "baseline"):
            self.baseline = joblib.load(bpath)
        tdir = ROOT / "models" / "transformer"
        if backend in ("auto", "ensemble", "transformer") and (tdir / "meta.json").exists():
            try:
                from .models.joint import JointPredictor
                self.transformer = JointPredictor(tdir)
            except Exception as e:  # never break the app because of the transformer
                print(f"[ScamShield] transformer unavailable ({e!r}); using baseline")
                if self.baseline is None and bpath.exists():
                    self.baseline = joblib.load(bpath)
        if self.transformer is None and self.baseline is None:
            print("[ScamShield] no trained models found; rules-only mode (run `make train`)")

    @property
    def model_used(self) -> str:
        if self.transformer is not None and self.baseline is not None:
            return f"ensemble:{self.transformer.name}+tfidf-logreg+rules"
        if self.transformer is not None:
            return f"transformer:{self.transformer.name}+rules"
        if self.baseline is not None:
            return "baseline:tfidf-logreg+rules"
        return "rules-only"

    def _baseline(self, text: str) -> Dict:
        v, c = self.baseline["verdict"], self.baseline["category"]
        p = float(v.predict_proba([text])[0][list(v.classes_).index("SCAM")])
        cp = dict(zip(c.classes_, (float(x) for x in c.predict_proba([text])[0])))
        return {"p_scam": p, "category_probs": cp, "model_spans": []}

    def _classify(self, text: str) -> Dict:
        if self.transformer is not None:
            r = self.transformer.predict([text])[0]
            out = {"p_scam": r["p_scam"], "category_probs": r["category_probs"], "model_spans": r["spans"]}
            if self.baseline is not None:  # fixed 50/50 probability average
                b = self._baseline(text)
                out["p_scam"] = (out["p_scam"] + b["p_scam"]) / 2
                out["category_probs"] = {k: (v + b["category_probs"].get(k, 0.0)) / 2 for k, v in out["category_probs"].items()}
            return out
        if self.baseline is not None:
            return self._baseline(text)
        # rules-only: crude probability from tactic count
        h = len({s.label for s in detect_tactics(text)} & HIGH_RISK)
        return {"p_scam": min(0.95, 0.2 * h), "category_probs": {c: 0.0 for c in CATEGORIES}, "model_spans": []}

    def p_scam_batch(self, texts: List[str]) -> List[float]:
        """Model scam probability for many texts at once (same 50/50 ensemble as ``_classify``)."""
        if not texts:
            return []
        parts = []
        if self.transformer is not None:
            parts.append([r["p_scam"] for r in self.transformer.predict(texts)])
        if self.baseline is not None:
            v = self.baseline["verdict"]
            k = list(v.classes_).index("SCAM")
            parts.append([float(p[k]) for p in v.predict_proba(texts)])
        if not parts:  # rules-only fallback
            return [self._classify(t)["p_scam"] for t in texts]
        return [sum(col) / len(col) for col in zip(*parts)]

    def analyze(self, text: str) -> Dict:
        """Analyse one message and return the API response dict."""
        t0 = time.perf_counter()
        raw = text or ""
        text = raw.strip()
        notes: List[str] = []
        if len(text) > MAX_CHARS:
            text = text[:MAX_CHARS]
            notes.append(f"Input truncated to {MAX_CHARS} characters.")
        if not text or not re.search(r"\w", text):
            msg = "Empty input." if not text else "No words found (emoji/symbols only)."
            ex = explain("SAFE", 0.0, "legitimate", [])
            return {"text": text, "verdict": "SAFE", "probability": 0.0, "category": "legitimate",
                    "category_probs": {}, "spans": [], "tactics": [], "model_used": "none",
                    "notes": notes + [msg], "risk": extract_entities(text),
                    "latency_ms": round((time.perf_counter() - t0) * 1000, 1), **ex}
        cls = self._classify(text)
        rule_spans = [s.as_list() for s in detect_tactics(text)]
        spans = merge_spans(rule_spans, cls["model_spans"])  # rules first: better span F1 on val (DECISIONS #19)
        tactics = sorted({s[2] for s in spans})
        verdict = fuse(cls["p_scam"], tactics)
        if verdict == "SAFE":  # do not highlight "tactics" in a message we judge safe (mixed message for users)
            if any(s[2] in HIGH_RISK for s in spans):
                notes.append("Some scam-like words were found, but overall the message looks safe.")
            spans, tactics = [], []
        cp = cls["category_probs"]
        category = hierarchical_category(cp, verdict != "SAFE") if any(cp.values()) else (
            "other_scam" if verdict != "SAFE" else "legitimate")
        ex = explain(verdict, cls["p_scam"], category, tactics)
        return {
            "text": text, "verdict": verdict, "probability": round(cls["p_scam"], 4), "category": category,
            "category_probs": {k: round(v, 4) for k, v in sorted(cp.items(), key=lambda kv: -kv[1])},
            "spans": [{"start": s, "end": e, "label": l, "text": text[s:e]} for s, e, l in spans],
            "tactics": tactics, "model_used": self.model_used, "notes": notes, "risk": extract_entities(text),
            "latency_ms": round((time.perf_counter() - t0) * 1000, 1), **ex,
        }


_INSTANCE: Optional[ScamShield] = None


def get_pipeline() -> ScamShield:
    """Process-wide singleton."""
    global _INSTANCE
    if _INSTANCE is None:
        _INSTANCE = ScamShield()
    return _INSTANCE
