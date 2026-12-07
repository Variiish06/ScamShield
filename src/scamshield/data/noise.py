"""Span-preserving noise: operates on (text, tactic) segments so offsets stay exact."""
from __future__ import annotations

import random
import re
from typing import List, Optional, Tuple

Segment = Tuple[str, Optional[str]]

SMS_SHORT = {
    r"\bplease\b": "pls", r"\byou\b": "u", r"\byour\b": "ur", r"\baccount\b": "a/c", r"\btomorrow\b": "tmrw",
    r"\bimmediately\b": "asap", r"\btoday\b": "2day", r"\bnumber\b": "no.", r"\bthanks\b": "thx",
    r"\bwithin\b": "wthn", r"\bmessage\b": "msg", r"\btransfer\b": "trf", r"\bbefore\b": "b4",
    r"\bkijiye\b": "kijiyo", r"\bkaro\b": "kro", r"\bbhejo\b": "bhjo", r"\bmaadi\b": "madi", r"\bnahi\b": "nhi",
}
EMOJIS = ["🚨", "⚠️", "📞", "🙏", "✅", "❗", "💰", "📦", "👮", "🔒", "😊", "📱"]


def _typo(word: str, rng: random.Random) -> str:
    if len(word) < 5 or not word.isascii() or not word.isalpha():
        return word
    i = rng.randrange(1, len(word) - 2)
    op = rng.choice(["swap", "drop", "dup"])
    if op == "swap":
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    if op == "drop":
        return word[:i] + word[i + 1:]
    return word[:i] + word[i] + word[i:]


def _phonetic_asr(word: str, rng: random.Random) -> str:
    """Apply realistic Hinglish/Kanglish/ASR romanisation & vowel/consonant drift."""
    if len(word) < 4 or not word.isascii() or not word.isalpha() or word.isupper():
        return word
    rules = [
        ("aa", "a"), ("ee", "i"), ("oo", "u"), ("ai", "ae"), ("au", "o"),
        ("bh", "b"), ("dh", "d"), ("th", "t"), ("ph", "f"), ("kh", "k"),
        ("v", "w"), ("w", "v"), ("z", "j"), ("ya", "ia"), ("ye", "e"),
    ]
    low = word.lower()
    rng.shuffle(rules)
    for src, dst in rules:
        idx = low.find(src)
        if idx > 0 or (idx == 0 and len(low) > len(src) + 2):
            rep = dst.capitalize() if word[idx].isupper() else dst
            return word[:idx] + rep + word[idx + len(src):]
    return word


def apply_noise(segs: List[Segment], rng: random.Random, lang: str) -> Tuple[List[Segment], List[str]]:
    """Randomly corrupt segments (typos, phonetic ASR, caps, SMS shortening, punctuation drop, emoji)."""
    applied: List[str] = []
    out = list(segs)
    latin = lang in ("en", "hi-en", "kn-en")
    if latin and rng.random() < (0.24 if lang in ("hi-en", "kn-en") else 0.10):
        applied.append("phonetic_asr")
        out = [(re.sub(r"[A-Za-z]+", lambda m: _phonetic_asr(m.group(0), rng) if rng.random() < 0.25 else m.group(0), t), k)
               for t, k in out]
    if latin and rng.random() < 0.20:
        applied.append("typos")
        out = [(re.sub(r"[A-Za-z]+", lambda m: _typo(m.group(0), rng) if rng.random() < 0.12 else m.group(0), t), k)
               for t, k in out]
    if latin and rng.random() < 0.15:
        applied.append("sms_short")
        def short(t: str) -> str:
            for pat, rep in SMS_SHORT.items():
                t = re.sub(pat, rep, t, flags=re.I)
            return t
        out = [(short(t), k) for t, k in out]
    if rng.random() < 0.14:
        applied.append("no_punct")
        out = [(re.sub(r"[.,!;:]", "", t), k) for t, k in out]
    r = rng.random()
    if latin and r < 0.08:
        applied.append("all_caps")
        out = [(t.upper(), k) for t, k in out]
    elif latin and r < 0.16:
        applied.append("lowercase")
        out = [(t.lower(), k) for t, k in out]
    elif latin and r < 0.22:
        applied.append("title_case")
        out = [(t.title(), k) for t, k in out]
    if rng.random() < 0.14:
        applied.append("emoji")
        e = rng.choice(EMOJIS)
        if rng.random() < 0.5:
            out = [(e + " ", None)] + out
        else:
            out = out + [(" " + e, None)]
    out = [(t, k) for t, k in out if t != ""]
    return out, applied
