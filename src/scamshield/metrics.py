"""Classification and span-level metrics."""
from __future__ import annotations

from typing import Dict, List, Sequence

from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score


def cls_metrics(y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str]) -> Dict:
    """Accuracy, macro-F1 (over labels present in y_true), per-class report and confusion matrix."""
    present = [l for l in labels if l in set(y_true) or l in set(y_pred)]
    return {
        "n": len(y_true),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=[l for l in labels if l in set(y_true)], average="macro", zero_division=0)),
        "per_class": classification_report(y_true, y_pred, labels=present, output_dict=True, zero_division=0),
        "labels": present,
        "confusion": confusion_matrix(y_true, y_pred, labels=present).tolist(),
    }


def span_metrics(gold: List[List[list]], pred: List[List[list]], tactics: Sequence[str]) -> Dict:
    """Span P/R/F1. *exact*: same (start, end, label). *partial*: same label and any character overlap
    (each gold span matched at most once). Also per-tactic partial F1."""
    def prf(tp_p: int, n_p: int, tp_g: int, n_g: int) -> Dict[str, float]:
        p = tp_p / n_p if n_p else 0.0
        r = tp_g / n_g if n_g else 0.0
        return {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0}

    out: Dict = {}
    n_p = sum(len(p) for p in pred)
    n_g = sum(len(g) for g in gold)
    ex = sum(len({tuple(s) for s in g} & {tuple(s) for s in p}) for g, p in zip(gold, pred))
    out["exact"] = prf(ex, n_p, ex, n_g)

    def partial(filter_label=None):
        tp_p = tp_g = npred = ngold = 0
        for g, p in zip(gold, pred):
            g = [s for s in g if filter_label in (None, s[2])]
            p = [s for s in p if filter_label in (None, s[2])]
            npred += len(p); ngold += len(g)
            tp_p += sum(1 for ps in p if any(ps[2] == gs[2] and ps[0] < gs[1] and gs[0] < ps[1] for gs in g))
            tp_g += sum(1 for gs in g if any(ps[2] == gs[2] and ps[0] < gs[1] and gs[0] < ps[1] for ps in p))
        return prf(tp_p, npred, tp_g, ngold), ngold
    out["partial"], _ = partial()
    out["per_tactic_partial"] = {}
    for t in tactics:
        m, ng = partial(t)
        m["support"] = ng
        out["per_tactic_partial"][t] = m
    out["n_gold"], out["n_pred"] = n_g, n_p
    return out
