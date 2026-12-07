"""Language-agnostic Latin phonetic/ASR normalization helpers."""
from __future__ import annotations

import re

_PHON_PAIRS = [
    ("chh", "ch"), ("bh", "b"), ("dh", "d"), ("th", "t"), ("ph", "f"),
    ("kh", "k"), ("gh", "g"), ("jh", "j"), ("sh", "s"),
    ("aa", "a"), ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u"),
    ("ai", "e"), ("ae", "e"), ("au", "o"), ("ou", "o"),
    ("w", "v"), ("z", "j"), ("q", "k"), ("x", "ks"),
]


def phonetic_norm(text: str) -> str:
    """Fold common Hinglish/Kanglish/ASR romanisation variants while preserving Indic scripts."""
    s = re.sub(r"(.)\1+", r"\1", text.lower())
    out = []
    for tok in re.findall(r"[^\s]+", s):
        if tok.isascii():
            t = re.sub(r"[^a-z0-9]", "", tok)
            for src, dst in _PHON_PAIRS:
                t = t.replace(src, dst)
            out.append(t)
        else:
            out.append(tok)
    return " ".join(out)
