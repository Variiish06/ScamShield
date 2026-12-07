"""TF-IDF + Logistic Regression baseline with phonetic romanisation normalization."""
from __future__ import annotations

import json
from typing import Dict, List

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from scamshield.data.schema import CATEGORIES, DATA_DIR, ROOT, read_jsonl
from scamshield.metrics import cls_metrics
from scamshield.models.decode import hierarchical_category
from scamshield.models.phonetic import phonetic_norm


def _make_pipe() -> Pipeline:
    feats = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)),
        ("phon_char", TfidfVectorizer(
            preprocessor=phonetic_norm, analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True
        )),
        ("phon_word", TfidfVectorizer(
            preprocessor=phonetic_norm, ngram_range=(1, 2), min_df=2, sublinear_tf=True
        )),
    ])
    return Pipeline([
        ("tfidf", feats),
        ("lr", LogisticRegression(C=5.0, class_weight="balanced", max_iter=3000, random_state=42)),
    ])


def _load_split(name: str) -> List[dict]:
    return read_jsonl(DATA_DIR / f"{name}.jsonl")


def train_baseline() -> Dict:
    """Train verdict and category TF-IDF+LR models and save models/baseline.joblib."""
    models_dir = ROOT / "models"
    reports_dir = ROOT / "reports"
    train = _load_split("train")
    texts = [r["text"] for r in train]
    y_verdict = [r["verdict"] for r in train]
    y_cat = [r["category"] for r in train]

    v_pipe = _make_pipe().fit(texts, y_verdict)
    c_pipe = _make_pipe().fit(texts, y_cat)

    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"verdict": v_pipe, "category": c_pipe}, models_dir / "baseline.joblib", compress=3)

    v_classes = list(v_pipe.named_steps["lr"].classes_)
    c_classes = list(c_pipe.named_steps["lr"].classes_)
    report: Dict = {}
    for split in ["val", "test", "hand_test"]:
        rows = _load_split(split)
        x = [r["text"] for r in rows]
        pv = v_pipe.predict_proba(x)
        pc = c_pipe.predict_proba(x)
        pred_v = [v_classes[int(row.argmax())] for row in pv]
        pred_c_flat = [c_classes[int(row.argmax())] for row in pc]
        pred_c_hier = [
            hierarchical_category(dict(zip(c_classes, row_c.tolist())), is_scam=(pv_lbl == "SCAM"))
            for pv_lbl, row_c in zip(pred_v, pc)
        ]
        report[split] = {
            "verdict": cls_metrics([r["verdict"] for r in rows], pred_v, ["SAFE", "SCAM"]),
            "category_flat": cls_metrics([r["category"] for r in rows], pred_c_flat, CATEGORIES),
            "category_hier": cls_metrics([r["category"] for r in rows], pred_c_hier, CATEGORIES),
        }

    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "metrics_baseline.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


def main() -> None:
    report = train_baseline()
    for sp in ["val", "test", "hand_test"]:
        v = report[sp]["verdict"]
        ch = report[sp]["category_hier"]
        print(f"{sp:10s} verdict_f1={v['macro_f1']:.4f} acc={v['accuracy']:.4f} cat_hier_f1={ch['macro_f1']:.4f}")


if __name__ == "__main__":
    main()
