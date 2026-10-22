"""Dataset validator and span-offset alignment tests."""
import random

import pytest

from scamshield.data.build_dataset import fill_slots, load_seeds, load_templates, parse_markup, segments_to_example
from scamshield.data.noise import apply_noise
from scamshield.data.schema import DATA_DIR, TACTICS, read_jsonl
from scamshield.data.slots import build_slots
from scamshield.data.validate import validate_all, validate_record


def test_validator_passes_on_generated_data():
    counts = validate_all()
    assert counts["train"] > 1000 and counts["hand_test"] >= 300


@pytest.mark.parametrize("split", ["train", "val", "test", "hand_test"])
def test_every_span_matches_its_substring(split):
    for r in read_jsonl(DATA_DIR / f"{split}.jsonl"):
        for (s, e, lab), t in zip(r["spans"], r["span_texts"]):
            assert r["text"][s:e] == t and lab in TACTICS


def test_validator_catches_bad_offsets():
    bad = {"id": "x", "text": "pay now", "language_mix": "english", "verdict": "SCAM", "category": "other_scam",
           "spans": [[0, 4, "PAYMENT_DEMAND"]], "span_texts": ["pay "]}
    assert not validate_record(bad)  # "pay " == text[0:4]
    bad["span_texts"] = ["pay n"]
    assert validate_record(bad)
    bad["spans"] = [[0, 99, "PAYMENT_DEMAND"]]
    assert validate_record(bad)


def test_markup_offsets():
    text, spans = segments_to_example(parse_markup("Hi [[A|CBI officer]] here, [[P|pay ₹500]] now"))
    assert text == "Hi CBI officer here, pay ₹500 now"
    assert [text[s:e] for s, e, _ in spans] == ["CBI officer", "pay ₹500"]
    assert [l for _, _, l in spans] == ["AUTHORITY_IMPERSONATION", "PAYMENT_DEMAND"]


def test_noise_preserves_span_alignment():
    rng = random.Random(0)
    slots = build_slots(rng)
    fams = load_templates()
    for _ in range(300):
        fam = fams[rng.choice(sorted(fams))]
        lang, tpl = rng.choice(fam["templates"])
        segs, _ = apply_noise(parse_markup(fill_slots(tpl, slots)), rng, lang)
        text, spans = segments_to_example(segs)
        labelled = [t for t, k in segs if k]
        assert [text[s:e] for s, e, _ in spans] == labelled


def test_seed_counts():
    seeds = load_seeds()
    assert sum(s["category"] != "legitimate" for s in seeds) >= 150
    assert sum(s["category"] == "legitimate" for s in seeds) >= 150
