"""Build the ScamShield dataset: slot-filled template augmentation + hand-written seed test set.

Run:  python -m scamshield.data.build_dataset   (deterministic, seed=42)
"""
from __future__ import annotations

import random
import re
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Tuple

from .noise import Segment, apply_noise
from .schema import (CATEGORIES, CODE_TO_TACTIC, DATA_DIR, LANG_TAGS, SRC_DATA, verdict_for, write_jsonl)
from .slots import build_slots

SEED = 42
N_PER_SCAM_FAMILY = 52
N_PER_LEGIT_FAMILY = 36
MARKUP = re.compile(r"\[\[([AUKPILGF])\|(.*?)\]\]", re.S)
SLOT = re.compile(r"\{(\w+)\}")


def parse_markup(s: str) -> List[Segment]:
    """Split a marked-up string into (text, tactic|None) segments."""
    segs: List[Segment] = []
    pos = 0
    for m in MARKUP.finditer(s):
        if m.start() > pos:
            segs.append((s[pos:m.start()], None))
        segs.append((m.group(2), CODE_TO_TACTIC[m.group(1)]))
        pos = m.end()
    if pos < len(s):
        segs.append((s[pos:], None))
    return segs


def segments_to_example(segs: List[Segment]) -> Tuple[str, List[list]]:
    """Join segments into text and compute exact [start, end, TACTIC] offsets."""
    text, spans, pos = "", [], 0
    for t, k in segs:
        if k:
            spans.append([pos, pos + len(t), k])
        text += t
        pos += len(t)
    return text, spans


def load_templates() -> Dict[str, dict]:
    """Parse templates_*.txt into {family: {category, templates: [(lang, text)]}}."""
    fams: Dict[str, dict] = {}
    cur: Optional[str] = None
    for fn in ["templates_scam_1.txt", "templates_scam_2.txt", "templates_legit.txt"]:
        for line in (SRC_DATA / fn).read_text(encoding="utf-8").splitlines():
            line = line.rstrip("\n")
            if not line.strip() or line.startswith("#"):
                continue
            if line.startswith("@fam"):
                _, cur, cat = line.split()
                assert cat in CATEGORIES, cat
                fams[cur] = {"category": cat, "templates": []}
            else:
                lang, tpl = line.split("|", 1)
                assert lang in LANG_TAGS, (lang, line)
                fams[cur]["templates"].append((lang, tpl))
    return fams


def load_seeds() -> List[dict]:
    """Parse seeds_scam.txt / seeds_legit.txt (hand-written, never augmented)."""
    rows = []
    for fn in ["seeds_scam.txt", "seeds_legit.txt"]:
        for line in (SRC_DATA / fn).read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            lang, cat, txt = line.split("|", 2)
            assert lang in LANG_TAGS and cat in CATEGORIES, line
            rows.append({"lang": lang, "category": cat, "markup": txt})
    return rows


def fill_slots(tpl: str, slots: Dict[str, callable]) -> str:
    """Fill {slot} placeholders; each slot name keeps one value per message."""
    cache: Dict[str, str] = {}

    def rep(m: re.Match) -> str:
        k = m.group(1)
        if k not in cache:
            cache[k] = slots[k]()
        return cache[k]
    return SLOT.sub(rep, tpl)


def make_record(rid: str, segs: List[Segment], lang: str, category: str, family: str, source: str,
                noise: List[str]) -> dict:
    """Assemble a dataset record."""
    text, spans = segments_to_example(segs)
    return {"id": rid, "text": text, "language_mix": LANG_TAGS[lang], "verdict": verdict_for(category),
            "category": category, "spans": spans, "span_texts": [text[s:e] for s, e, _ in spans],
            "family": family, "source": source, "noise": noise}


def assign_splits(fams: Dict[str, dict], rng: random.Random) -> Dict[str, str]:
    """Assign whole template families to train/val/test, stratified by category (~70/15/15)."""
    by_cat: Dict[str, List[str]] = defaultdict(list)
    for f, d in fams.items():
        by_cat[d["category"]].append(f)
    split: Dict[str, str] = {}
    for cat, fl in sorted(by_cat.items()):
        fl = sorted(fl)
        rng.shuffle(fl)
        n = len(fl)
        k = max(1, round(0.15 * n))
        for i, f in enumerate(fl):
            split[f] = "val" if i < k else "test" if i < 2 * k else "train"
    return split


def main() -> None:
    rng = random.Random(SEED)
    slots = build_slots(rng)
    fams = load_templates()
    split_of = assign_splits(fams, rng)
    out: Dict[str, List[dict]] = defaultdict(list)
    seen = set()
    counter = 0
    for fam in sorted(fams):
        d = fams[fam]
        n = N_PER_LEGIT_FAMILY if d["category"] == "legitimate" else N_PER_SCAM_FAMILY
        tries = 0
        made = 0
        while made < n and tries < n * 6:
            tries += 1
            lang, tpl = rng.choice(d["templates"])
            segs = parse_markup(fill_slots(tpl, slots))
            noise: List[str] = []
            if rng.random() < 0.45:
                segs, noise = apply_noise(segs, rng, lang)
            rec = make_record(f"t{counter:05d}", segs, lang, d["category"], fam, "template", noise)
            if rec["text"] in seen:
                continue
            seen.add(rec["text"])
            counter += 1
            made += 1
            out[split_of[fam]].append(rec)
    # hand-written seeds -> separate held-out test set (no slot filling, no noise)
    for i, s in enumerate(load_seeds()):
        rec = make_record(f"h{i:04d}", parse_markup(s["markup"]), s["lang"], s["category"], f"seed_{i}", "seed", [])
        if rec["text"] in seen:
            continue
        seen.add(rec["text"])
        out["hand_test"].append(rec)
    for name in ["train", "val", "test", "hand_test"]:
        rng.shuffle(out[name])
        write_jsonl(DATA_DIR / f"{name}.jsonl", out[name])
    write_jsonl(DATA_DIR / "all.jsonl", [r for n in ["train", "val", "test", "hand_test"] for r in out[n]])
    print({k: len(v) for k, v in out.items()}, "total", sum(len(v) for v in out.values()))
    print("verdicts:", Counter(r["verdict"] for v in out.values() for r in v))


if __name__ == "__main__":
    main()
