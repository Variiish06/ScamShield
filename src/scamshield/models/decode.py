"""Decoding helpers for category prediction and word-level BIO tactic spans."""
from __future__ import annotations

import re
from typing import Dict, List, Sequence, Tuple


def hierarchical_category(category_probs: Dict[str, float], is_scam: bool) -> str:
    """Choose 'legitimate' when safe, otherwise the highest-probability scam category."""
    if not is_scam:
        return "legitimate"
    scam_probs = {k: v for k, v in category_probs.items() if k != "legitimate"}
    if not scam_probs:
        return "other_scam"
    return max(scam_probs, key=lambda k: scam_probs[k])


def _is_valid_span(snippet: str) -> bool:
    """Filter malformed or repetitive Whisper-garbage spans."""
    if len(snippet) < 3 or "\ufffd" in snippet:
        return False
    tokens = snippet.lower().split()
    if len(tokens) >= 3 and len(set(tokens)) == 1:
        return False
    return True


def decode_bio_word_spans(
    text: str,
    offsets: Sequence[Tuple[int, int]],
    tag_ids: Sequence[int],
    bio_tags: Sequence[str],
) -> List[list]:
    """Decode sub-word BIO tag IDs into word-level [start, end, label] spans."""
    words = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    if not words:
        return []

    word_tags: List[str] = []
    tok_idx = 0
    n_toks = len(offsets)
    for w_start, w_end in words:
        while tok_idx < n_toks and (offsets[tok_idx][1] <= w_start or offsets[tok_idx][0] == offsets[tok_idx][1]):
            tok_idx += 1
        if tok_idx < n_toks and offsets[tok_idx][0] < w_end and offsets[tok_idx][1] > w_start:
            tid = int(tag_ids[tok_idx])
            tag = bio_tags[tid] if 0 <= tid < len(bio_tags) else "O"
        else:
            tag = "O"
        word_tags.append(tag)

    spans: List[list] = []
    cur_start, cur_end, cur_label = None, None, None
    for (w_start, w_end), tag in zip(words, word_tags):
        if tag.startswith("B-"):
            if cur_label is not None and _is_valid_span(text[cur_start:cur_end]):
                spans.append([cur_start, cur_end, cur_label])
            cur_start, cur_end, cur_label = w_start, w_end, tag[2:]
        elif tag.startswith("I-"):
            label = tag[2:]
            if cur_label == label:
                cur_end = w_end
            else:
                if cur_label is not None and _is_valid_span(text[cur_start:cur_end]):
                    spans.append([cur_start, cur_end, cur_label])
                cur_start, cur_end, cur_label = w_start, w_end, label
        else:
            if cur_label is not None and _is_valid_span(text[cur_start:cur_end]):
                spans.append([cur_start, cur_end, cur_label])
            cur_start, cur_end, cur_label = None, None, None

    if cur_label is not None and _is_valid_span(text[cur_start:cur_end]):
        spans.append([cur_start, cur_end, cur_label])
    return spans
