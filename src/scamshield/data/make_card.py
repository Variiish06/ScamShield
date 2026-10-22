"""Generate data/DATASET_CARD.md with statistics computed from the actual JSONL files."""
from __future__ import annotations

from collections import Counter

from .schema import DATA_DIR, ROOT, TACTICS, read_jsonl

SPLITS = ["train", "val", "test", "hand_test"]

HEADER = """# ScamShield Dataset Card

## Summary
A **synthetic, semi-automatically labelled** dataset of Indian scam / legitimate messages in English,
romanized Hindi (Hinglish), romanized Kannada (Kanglish), Devanagari Hindi and Kannada script.
There is no public dataset for "digital arrest" and related scams in code-mixed Indian languages, so this one
was built from scratch by the project team (with an AI coding assistant). **No real victim messages or
personal data are included.**

## Approach
1. **Template families** (`src/scamshield/data/templates_*.txt`): each family is one scam/legit *scenario*
   written by hand in 2-5 language variants. Phrases that carry a manipulation tactic are marked inline
   as `[[CODE|phrase]]`, so tactic spans come straight from the template (no manual span labelling).
2. **Slot filling** (`slots.py`): names, agencies, amounts (Rs), case numbers, cities, UPI ids, phone numbers,
   links, OTPs etc. are sampled with a fixed seed (42).
3. **Noise** (`noise.py`, ~45% of examples): typos, ALL CAPS / lowercase, SMS shortening, dropped punctuation,
   emojis. Noise is applied per segment so span offsets stay exact.
4. **Hand-written seeds** (`seeds_scam.txt`, `seeds_legit.txt`): independently written messages with
   hand-marked spans. They are **never augmented** and form the separate `hand_test` set.
5. **Splits by template family**: whole families go to exactly one of train/val/test (stratified by category),
   so test scores measure generalisation to *unseen scenarios*, not unseen slot values. Because there are
   only 4-10 families per scam category, at least one family per category goes to val and test, which makes
   the split closer to 57/18/18 by example count than 70/15/15.

## Labels
* **verdict**: `SCAM` (any scam category) or `SAFE` (`legitimate`). The model is trained on these two;
  `SUSPICIOUS` is produced at inference by the fusion rule (see README / explain module).
* **category**: digital_arrest, kyc_bank_fraud, utility_disconnection, job_task_scam, investment_trading,
  lottery_prize, sextortion_blackmail, courier_customs, other_scam, legitimate.
* **tactic spans** `[start, end, TACTIC]` (character offsets): AUTHORITY_IMPERSONATION, URGENCY_THREAT,
  ISOLATION_SECRECY, PAYMENT_DEMAND, PERSONAL_INFO_REQUEST, SUSPICIOUS_LINK_OR_APP, TOO_GOOD_TO_BE_TRUE,
  FEAR_LEGAL_CONSEQUENCE. Legitimate messages have no spans. Spans do not overlap.
* **language_mix**: english, hinglish, kanglish, hindi_devanagari, kannada_script.

Validation: `python -m scamshield.data.validate` checks every span against its stored substring, label
consistency, duplicate ids, family leakage between splits and identical text across splits.
"""

FOOTER = """
## Limitations
* **Synthetic**: messages are generated from a limited number of hand-written templates, so vocabulary and
  sentence patterns are far less diverse than real scam traffic. Scores on the template test set are
  optimistic; the hand-written test set is the more honest estimate and is still written by the same authors.
* Spans are defined by the template author's view of which phrase carries which tactic; span boundaries are
  subjective and one phrase may carry more than one tactic (only one label is stored).
* Romanization of Hindi/Kannada is not standardised; native-script text is a small share of the data.
* Kannada/Hindi were written by non-expert annotators; wording may sound unnatural to native speakers.
* Real scams evolve quickly (new agencies, new apps); the model will go stale.

## Ethics
* No real phone numbers, accounts or people appear: names, links and UPI ids are fictional; the links are
  deliberately non-working look-alike strings and should not be visited.
* The dataset is intended for defensive research and awareness. Scam templates could in principle be reused
  by fraudsters; they mirror publicly reported patterns and give no operational uplift beyond what
  is already in news and government advisories.
* Real-data collection in future work must be consent-based and anonymised.
"""


def main() -> None:
    data = {s: read_jsonl(DATA_DIR / f"{s}.jsonl") for s in SPLITS}
    cats = sorted({r["category"] for rs in data.values() for r in rs})
    langs = sorted({r["language_mix"] for rs in data.values() for r in rs})
    lines = [HEADER, "## Statistics\n", "### Examples per split\n", "| split | n | SCAM | SAFE | spans | noisy |",
             "|---|---|---|---|---|---|"]
    for s in SPLITS:
        rs = data[s]
        v = Counter(r["verdict"] for r in rs)
        lines.append(f"| {s} | {len(rs)} | {v['SCAM']} | {v['SAFE']} | {sum(len(r['spans']) for r in rs)} | "
                     f"{sum(1 for r in rs if r.get('noise'))} |")
    lines += ["", "### Category by split\n", "| category | " + " | ".join(SPLITS) + " |", "|---|" + "---|" * len(SPLITS)]
    for c in cats:
        lines.append(f"| {c} | " + " | ".join(str(sum(1 for r in data[s] if r['category'] == c)) for s in SPLITS) + " |")
    lines += ["", "### Language mix by split\n", "| language_mix | " + " | ".join(SPLITS) + " |", "|---|" + "---|" * len(SPLITS)]
    for l in langs:
        lines.append(f"| {l} | " + " | ".join(str(sum(1 for r in data[s] if r['language_mix'] == l)) for s in SPLITS) + " |")
    lines += ["", "### Tactic spans by split\n", "| tactic | " + " | ".join(SPLITS) + " |", "|---|" + "---|" * len(SPLITS)]
    for t in TACTICS:
        lines.append(f"| {t} | " + " | ".join(str(sum(1 for r in data[s] for sp in r['spans'] if sp[2] == t)) for s in SPLITS) + " |")
    fam = Counter()
    for s in ["train", "val", "test"]:
        for f in {r["family"] for r in data[s]}:
            fam[s] += 1
    lines += ["", f"Template families: train {fam['train']}, val {fam['val']}, test {fam['test']}.", FOOTER]
    (ROOT / "data" / "DATASET_CARD.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote DATASET_CARD.md")


if __name__ == "__main__":
    main()
