"""Template-based (no LLM) explanation generator in English and Kannada."""
from __future__ import annotations

from typing import Dict, List, Tuple

ADVICE_EN = ("Digital arrest does not exist in Indian law. Never transfer money during a call. "
             "Report at 1930 or cybercrime.gov.in.")
ADVICE_KN = ("ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ಎಂಬುದು ಭಾರತೀಯ ಕಾನೂನಿನಲ್ಲಿ ಇಲ್ಲ. ಕರೆಯ ಸಮಯದಲ್ಲಿ ಎಂದಿಗೂ ಹಣ ವರ್ಗಾಯಿಸಬೇಡಿ. "
             "1930 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ cybercrime.gov.in ನಲ್ಲಿ ದೂರು ನೀಡಿ.")

CATEGORY_TEXT: Dict[str, Tuple[str, str]] = {
    "digital_arrest": ("digital-arrest scam", "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆ"),
    "kyc_bank_fraud": ("fake KYC / bank scam", "ನಕಲಿ ಕೆವೈಸಿ / ಬ್ಯಾಂಕ್ ವಂಚನೆ"),
    "utility_disconnection": ("fake bill / disconnection scam", "ನಕಲಿ ಬಿಲ್ / ಸಂಪರ್ಕ ಕಡಿತ ವಂಚನೆ"),
    "job_task_scam": ("fake job / task scam", "ನಕಲಿ ಉದ್ಯೋಗ / ಟಾಸ್ಕ್ ವಂಚನೆ"),
    "investment_trading": ("fake investment / trading scam", "ನಕಲಿ ಹೂಡಿಕೆ / ಟ್ರೇಡಿಂಗ್ ವಂಚನೆ"),
    "lottery_prize": ("fake lottery / prize scam", "ನಕಲಿ ಲಾಟರಿ / ಬಹುಮಾನ ವಂಚನೆ"),
    "sextortion_blackmail": ("sextortion / blackmail attempt", "ಲೈಂಗಿಕ ಬ್ಲ್ಯಾಕ್‌ಮೇಲ್ ಪ್ರಯತ್ನ"),
    "courier_customs": ("fake courier / customs scam", "ನಕಲಿ ಕೊರಿಯರ್ / ಕಸ್ಟಮ್ಸ್ ವಂಚನೆ"),
    "other_scam": ("online fraud attempt", "ಆನ್‌ಲೈನ್ ವಂಚನೆ ಪ್ರಯತ್ನ"),
    "legitimate": ("normal message", "ಸಾಮಾನ್ಯ ಸಂದೇಶ"),
}

CATEGORY_TIP: Dict[str, Tuple[str, str]] = {
    "digital_arrest": ("Real police or CBI never question or 'arrest' anyone over a video call, and never ask for money.",
                       "ನಿಜವಾದ ಪೊಲೀಸರು ಅಥವಾ ಸಿಬಿಐ ವೀಡಿಯೊ ಕರೆಯಲ್ಲಿ ವಿಚಾರಣೆ ಮಾಡುವುದಿಲ್ಲ, ಹಣವನ್ನೂ ಕೇಳುವುದಿಲ್ಲ."),
    "kyc_bank_fraud": ("Banks never ask for OTP, PIN or KYC updates through links or calls.",
                       "ಬ್ಯಾಂಕ್‌ಗಳು ಲಿಂಕ್ ಅಥವಾ ಕರೆಯ ಮೂಲಕ ಒಟಿಪಿ, ಪಿನ್ ಅಥವಾ ಕೆವೈಸಿ ಕೇಳುವುದಿಲ್ಲ."),
    "utility_disconnection": ("Electricity and gas companies do not cut supply after one SMS; pay only on the official app or office.",
                              "ವಿದ್ಯುತ್ ಅಥವಾ ಗ್ಯಾಸ್ ಸಂಸ್ಥೆಗಳು ಒಂದು ಎಸ್‌ಎಂಎಸ್ ಆಧಾರದ ಮೇಲೆ ಸಂಪರ್ಕ ಕಡಿತ ಮಾಡುವುದಿಲ್ಲ; ಅಧಿಕೃತ ಆ್ಯಪ್ ಅಥವಾ ಕಚೇರಿಯಲ್ಲಿ ಮಾತ್ರ ಪಾವತಿಸಿ."),
    "job_task_scam": ("Genuine jobs never ask you to pay money to start working.",
                      "ನಿಜವಾದ ಉದ್ಯೋಗಕ್ಕೆ ಮುಂಚಿತವಾಗಿ ಹಣ ಕಟ್ಟಬೇಕಾಗಿಲ್ಲ."),
    "investment_trading": ("Guaranteed high returns are a classic fraud sign; check SEBI registration before investing.",
                           "ಖಚಿತ ಹೆಚ್ಚಿನ ಲಾಭದ ಭರವಸೆ ವಂಚನೆಯ ಲಕ್ಷಣ; ಹೂಡಿಕೆಗೆ ಮೊದಲು ಸೆಬಿ ನೋಂದಣಿ ಪರಿಶೀಲಿಸಿ."),
    "lottery_prize": ("You cannot win a lottery you never entered, and real prizes never need a fee.",
                      "ನೀವು ಭಾಗವಹಿಸದ ಲಾಟರಿಯನ್ನು ಗೆಲ್ಲಲು ಸಾಧ್ಯವಿಲ್ಲ; ನಿಜವಾದ ಬಹುಮಾನಕ್ಕೆ ಶುಲ್ಕ ಇರುವುದಿಲ್ಲ."),
    "sextortion_blackmail": ("Do not pay: block the sender, keep the evidence and report. Paying only brings more demands.",
                             "ಹಣ ಕೊಡಬೇಡಿ; ಕಳುಹಿಸಿದವರನ್ನು ಬ್ಲಾಕ್ ಮಾಡಿ, ಸಾಕ್ಷ್ಯ ಇಟ್ಟುಕೊಂಡು ದೂರು ನೀಡಿ."),
    "courier_customs": ("Courier companies do not collect customs fees through UPI or unknown links.",
                        "ಕೊರಿಯರ್ ಸಂಸ್ಥೆಗಳು ಯುಪಿಐ ಅಥವಾ ಅಪರಿಚಿತ ಲಿಂಕ್ ಮೂಲಕ ಕಸ್ಟಮ್ಸ್ ಶುಲ್ಕ ಸಂಗ್ರಹಿಸುವುದಿಲ್ಲ."),
    "other_scam": ("Verify the person on a number you already know before paying or sharing anything.",
                   "ಹಣ ಕಳುಹಿಸುವ ಮೊದಲು ನಿಮಗೆ ಗೊತ್ತಿರುವ ಸಂಖ್ಯೆಗೆ ಕರೆ ಮಾಡಿ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ."),
}

TACTIC_TEXT: Dict[str, Tuple[str, str]] = {
    "AUTHORITY_IMPERSONATION": ("pretends to be an official (police, CBI, bank or courier)",
                                "ಅಧಿಕಾರಿಗಳಂತೆ (ಪೊಲೀಸ್, ಸಿಬಿಐ, ಬ್ಯಾಂಕ್ ಅಥವಾ ಕೊರಿಯರ್) ನಟಿಸುತ್ತದೆ"),
    "URGENCY_THREAT": ("creates urgency or a deadline", "ತುರ್ತು ಅಥವಾ ಗಡುವಿನ ಒತ್ತಡ ಹೇರುತ್ತದೆ"),
    "ISOLATION_SECRECY": ("asks you to keep it secret or stay on the call", "ಗುಟ್ಟಾಗಿ ಇಡಲು ಅಥವಾ ಕರೆಯಲ್ಲೇ ಇರಲು ಹೇಳುತ್ತದೆ"),
    "PAYMENT_DEMAND": ("demands money or a fee", "ಹಣ ಅಥವಾ ಶುಲ್ಕ ಕೇಳುತ್ತದೆ"),
    "PERSONAL_INFO_REQUEST": ("asks for OTP, PIN, Aadhaar or bank details", "ಒಟಿಪಿ, ಪಿನ್, ಆಧಾರ್ ಅಥವಾ ಬ್ಯಾಂಕ್ ವಿವರ ಕೇಳುತ್ತದೆ"),
    "SUSPICIOUS_LINK_OR_APP": ("pushes a suspicious link or app", "ಅನುಮಾನಾಸ್ಪದ ಲಿಂಕ್ ಅಥವಾ ಆ್ಯಪ್ ಬಳಸಲು ಹೇಳುತ್ತದೆ"),
    "TOO_GOOD_TO_BE_TRUE": ("promises rewards that are too good to be true", "ನಂಬಲಾಗದಷ್ಟು ಬಹುಮಾನ ಅಥವಾ ಲಾಭದ ಭರವಸೆ ನೀಡುತ್ತದೆ"),
    "FEAR_LEGAL_CONSEQUENCE": ("threatens arrest, legal action or exposure", "ಬಂಧನ, ಕಾನೂನು ಕ್ರಮ ಅಥವಾ ಮಾನಹಾನಿಯ ಬೆದರಿಕೆ ಹಾಕುತ್ತದೆ"),
}

TACTIC_ORDER = ["FEAR_LEGAL_CONSEQUENCE", "PAYMENT_DEMAND", "ISOLATION_SECRECY", "PERSONAL_INFO_REQUEST",
                "SUSPICIOUS_LINK_OR_APP", "URGENCY_THREAT", "TOO_GOOD_TO_BE_TRUE", "AUTHORITY_IMPERSONATION"]


def _join_en(items: List[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def explain(verdict: str, probability: float, category: str, tactics: List[str]) -> Dict[str, str]:
    """Build a 2-4 sentence explanation (EN + KN). Safety advice is always appended."""
    pct = int(round(probability * 100))
    tset = [t for t in TACTIC_ORDER if t in set(tactics)][:3]
    cat_en, cat_kn = CATEGORY_TEXT.get(category, CATEGORY_TEXT["other_scam"])
    if verdict == "SAFE":
        en = [f"This message looks safe (scam risk {pct}%). No strong scam tactics were found. "
              "Still, never share your OTP or PIN with anyone."]
        kn = [f"ಈ ಸಂದೇಶ ಸುರಕ್ಷಿತವಾಗಿ ಕಾಣುತ್ತದೆ (ವಂಚನೆಯ ಅಪಾಯ {pct}%). ಯಾವುದೇ ಪ್ರಮುಖ ವಂಚನೆಯ ತಂತ್ರ ಕಂಡುಬಂದಿಲ್ಲ. "
              "ಆದರೂ ನಿಮ್ಮ ಒಟಿಪಿ ಅಥವಾ ಪಿನ್ ಅನ್ನು ಯಾರೊಂದಿಗೂ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ."]
    else:
        if verdict == "SCAM" and probability >= 0.8:
            en = [f"This message is very likely a {cat_en} (scam risk {pct}%)."]
            kn = [f"ಈ ಸಂದೇಶವು ಬಹುಶಃ {cat_kn} ಆಗಿದೆ (ವಂಚನೆಯ ಅಪಾಯ {pct}%)."]
        elif verdict == "SCAM":  # flagged by the fusion rule: moderate probability + several tactics
            en = [f"This message is likely a {cat_en}: it shows several scam warning signs (model scam probability {pct}%)."]
            kn = [f"ಈ ಸಂದೇಶವು {cat_kn} ಆಗಿರುವ ಸಾಧ್ಯತೆ ಹೆಚ್ಚು: ಇದರಲ್ಲಿ ಹಲವು ವಂಚನೆಯ ಎಚ್ಚರಿಕೆಯ ಲಕ್ಷಣಗಳಿವೆ (ವಂಚನೆಯ ಸಂಭವನೀಯತೆ {pct}%)."]
        else:
            en = [f"This message shows warning signs of a possible {cat_en} (scam risk {pct}%)."]
            kn = [f"ಈ ಸಂದೇಶದಲ್ಲಿ {cat_kn} ಆಗಿರಬಹುದಾದ ಎಚ್ಚರಿಕೆಯ ಲಕ್ಷಣಗಳಿವೆ (ವಂಚನೆಯ ಅಪಾಯ {pct}%)."]
        if tset:
            en.append("It " + _join_en([TACTIC_TEXT[t][0] for t in tset]) + ".")
            kn.append("ಇದು " + ", ".join(TACTIC_TEXT[t][1] for t in tset) + ".")
        tip = CATEGORY_TIP.get(category)
        if tip:
            en.append(tip[0]); kn.append(tip[1])
    en.append(ADVICE_EN); kn.append(ADVICE_KN)
    return {"explanation_en": " ".join(en), "explanation_kn": " ".join(kn)}
