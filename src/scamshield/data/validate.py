"""Dataset validator: span offsets, label consistency, split leakage."""
from __future__ import annotations

import sys
from typing import Dict, List

from .schema import CATEGORIES, DATA_DIR, TACTICS, VERDICTS, read_jsonl, verdict_for


def validate_record(r: dict) -> List[str]:
    """Return a list of problems for one record (empty if valid)."""
    errs: List[str] = []
    for key in ["id", "text", "language_mix", "verdict", "category", "spans"]:
        if key not in r:
            errs.append(f"missing {key}")
    if errs:
        return errs
    if r["category"] not in CATEGORIES:
        errs.append("bad category")
    if r["verdict"] not in VERDICTS or r["verdict"] != verdict_for(r["category"]):
        errs.append("verdict/category mismatch")
    last_end = -1
    texts = r.get("span_texts")
    if texts is not None and len(texts) != len(r["spans"]):
        errs.append("span_texts length mismatch")
    for i, sp in enumerate(sorted(r["spans"])):
        s, e, lab = sp
        if lab not in TACTICS:
            errs.append(f"bad tactic {lab}")
        if not (0 <= s < e <= len(r["text"])):
            errs.append(f"span {sp} out of range")
            continue
        if s < last_end:
            errs.append(f"overlapping span {sp}")
        last_end = e
    if texts is not None:
        for (s, e, _), t in zip(r["spans"], texts):
            if r["text"][s:e] != t:
                errs.append(f"offset mismatch: text[{s}:{e}]={r['text'][s:e]!r} != {t!r}")
    if r["category"] == "legitimate" and r["spans"]:
        errs.append("legitimate example has spans")
    return errs


def validate_all() -> Dict[str, int]:
    """Validate all splits; raise SystemExit on any problem. Returns counts."""
    counts: Dict[str, int] = {}
    problems = 0
    fam_split: Dict[str, str] = {}
    texts_by_split: Dict[str, set] = {}
    ids = set()
    for name in ["train", "val", "test", "hand_test"]:
        rows = read_jsonl(DATA_DIR / f"{name}.jsonl")
        counts[name] = len(rows)
        texts_by_split[name] = {r["text"] for r in rows}
        for r in rows:
            if r["id"] in ids:
                print("duplicate id", r["id"]); problems += 1
            ids.add(r["id"])
            for e in validate_record(r):
                print(f"[{name}] {r['id']}: {e}"); problems += 1
            if r.get("source") == "template":
                prev = fam_split.setdefault(r["family"], name)
                if prev != name:
                    print(f"family leakage: {r['family']} in {prev} and {name}"); problems += 1
    for a in texts_by_split:
        for b in texts_by_split:
            if a < b and texts_by_split[a] & texts_by_split[b]:
                print(f"identical text across {a} and {b}"); problems += 1
    print("counts:", counts, "| problems:", problems)
    if problems:
        sys.exit(1)
    return counts


if __name__ == "__main__":
    validate_all()
