"""Pipeline behaviour on fixed examples (uses whichever backend is trained: transformer or baseline)."""
import pytest

from scamshield.explain.generator import ADVICE_EN, ADVICE_KN
from scamshield.pipeline import fuse, get_pipeline
from scamshield.tactics.rules import detect_tactics

SCAMS = [
    "Main CBI officer bol raha hoon. Aapke Aadhaar se money laundering ho rahi hai. Video call disconnect mat karna, kisi ko mat batana.",
    "Nimma hesarinalli FedEx parcel alli drugs sikkide. Mumbai police jote maatadi illandre arrest warrant barutte. Yarigu helabedi.",
    "Dear SBI customer, your YONO account will be blocked today. Update PAN now: sbi-yono-pan.cc/update and enter your password and OTP.",
    "Earn Rs 3,000 daily by liking YouTube videos! Join our Telegram group t.me/earnfast. Pay Rs 500 registration to start.",
    "You are under digital arrest. Transfer Rs 2,00,000 to the RBI safe account for verification, it will be refunded. Do not tell your family.",
    "ಆತ್ಮೀಯ ಗ್ರಾಹಕರೇ, ನಿಮ್ಮ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಇಂದು ರಾತ್ರಿ 9:30 ಕ್ಕೆ ಕಡಿತಗೊಳ್ಳುತ್ತದೆ. ಅಧಿಕಾರಿಗೆ ತಕ್ಷಣ ಕರೆ ಮಾಡಿ ಮತ್ತು ₹10 ಪಾವತಿಸಿ.",
    "We recorded your video call. We will send it to all your contacts unless you pay Rs 25,000 to my UPI in 1 hour.",
]
LEGIT = [
    "482913 is your OTP for transaction of Rs 2,340 at Amazon. Valid for 10 minutes. Do not share this OTP with anyone. - HDFC Bank",
    "Your Swiggy order is on the way. Delivery partner will arrive in 12 minutes.",
    "Hi team, the sprint review is at 3 PM tomorrow. Please update your tasks before the meeting.",
]


@pytest.fixture(scope="module")
def shield():
    return get_pipeline()


@pytest.mark.parametrize("text", SCAMS)
def test_scams_are_flagged(shield, text):
    r = shield.analyze(text)
    assert r["verdict"] in ("SCAM", "SUSPICIOUS"), r
    assert r["category"] != "legitimate"
    assert r["spans"], "expected at least one highlighted tactic"
    assert "1930" in r["explanation_en"] and "cybercrime.gov.in" in r["explanation_kn"]


def test_legit_otp_is_safe(shield):
    r = shield.analyze(LEGIT[0])
    assert r["verdict"] == "SAFE", r
    assert r["category"] == "legitimate"


@pytest.mark.parametrize("text", LEGIT[1:])
def test_other_legit_not_scam(shield, text):
    assert shield.analyze(text)["verdict"] != "SCAM"


def test_span_offsets_match_text(shield):
    r = shield.analyze(SCAMS[0])
    for s in r["spans"]:
        assert r["text"][s["start"]:s["end"]] == s["text"]


@pytest.mark.parametrize("text", ["", "   ", "🙏🙏😊🚨", "!!! ???"])
def test_empty_and_emoji_only(shield, text):
    r = shield.analyze(text)
    assert r["verdict"] == "SAFE" and r["spans"] == [] and r["notes"]
    assert ADVICE_EN in r["explanation_en"] and ADVICE_KN in r["explanation_kn"]


def test_very_long_input_is_truncated(shield):
    r = shield.analyze(SCAMS[0] + " " + "blah " * 5000)
    assert len(r["text"]) == 2000 and any("truncated" in n for n in r["notes"])
    assert r["verdict"] in ("SCAM", "SUSPICIOUS")


def test_fusion_rule():
    assert fuse(0.9, []) == "SCAM"
    assert fuse(0.6, ["PAYMENT_DEMAND", "URGENCY_THREAT"]) == "SCAM"
    assert fuse(0.6, []) == "SUSPICIOUS"
    assert fuse(0.1, ["PAYMENT_DEMAND", "ISOLATION_SECRECY"]) == "SUSPICIOUS"
    assert fuse(0.1, ["AUTHORITY_IMPERSONATION"]) == "SAFE"


def test_rules_respect_negation():
    labels = {s.label for s in detect_tactics("Never share your OTP or PIN with anyone. Bank staff will never ask for it.")}
    assert "PERSONAL_INFO_REQUEST" not in labels and "ISOLATION_SECRECY" not in labels
