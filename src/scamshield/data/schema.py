"""Shared constants and helpers for the ScamShield dataset."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "data" / "processed"
SRC_DATA = Path(__file__).resolve().parent

TACTICS: List[str] = [
    "AUTHORITY_IMPERSONATION", "URGENCY_THREAT", "ISOLATION_SECRECY", "PAYMENT_DEMAND",
    "PERSONAL_INFO_REQUEST", "SUSPICIOUS_LINK_OR_APP", "TOO_GOOD_TO_BE_TRUE", "FEAR_LEGAL_CONSEQUENCE",
]
CODE_TO_TACTIC: Dict[str, str] = dict(zip("AUIPKLGF", TACTICS))
CATEGORIES: List[str] = [
    "digital_arrest", "kyc_bank_fraud", "utility_disconnection", "job_task_scam", "investment_trading",
    "lottery_prize", "sextortion_blackmail", "courier_customs", "other_scam", "legitimate",
]
VERDICTS: List[str] = ["SAFE", "SUSPICIOUS", "SCAM"]
LANG_TAGS: Dict[str, str] = {"en": "english", "hi-en": "hinglish", "kn-en": "kanglish",
                             "hi": "hindi_devanagari", "kn": "kannada_script"}


def verdict_for(category: str) -> str:
    """Training verdict label: SAFE for legitimate, SCAM otherwise."""
    return "SAFE" if category == "legitimate" else "SCAM"


def read_jsonl(path: Path) -> List[dict]:
    """Read a JSONL file into a list of dicts."""
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    """Write rows to a JSONL file (UTF-8, no ASCII escaping)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
