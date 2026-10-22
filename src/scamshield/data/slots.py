"""Slot pools used to fill dataset templates (names, amounts, agencies, links ...)."""
from __future__ import annotations

import random
from typing import Callable, Dict, List

NAMES = ["Ramesh", "Suresh", "Anita", "Priya", "Mahesh", "Lakshmi", "Rahul", "Sunita", "Venkatesh", "Kavitha",
         "Arjun", "Deepa", "Manjunath", "Shanti", "Rajesh", "Meena", "Prakash", "Geeta", "Nagaraj", "Sneha"]
NAMES_HI = ["रमेश", "सुरेश", "अनीता", "प्रिया", "महेश", "सुनीता", "राहुल", "गीता", "राजेश", "मीना"]
NAMES_KN = ["ರಮೇಶ್", "ಸುರೇಶ್", "ಅನಿತಾ", "ಪ್ರಿಯಾ", "ಮಹೇಶ್", "ಲಕ್ಷ್ಮಿ", "ವೆಂಕಟೇಶ್", "ಕವಿತಾ", "ನಾಗರಾಜ್", "ಶಾಂತಾ"]
AGENCIES = ["CBI", "Mumbai Police Cyber Cell", "Narcotics Control Bureau", "Enforcement Directorate", "Delhi Police",
            "Customs Department", "TRAI", "Cyber Crime Branch", "RBI", "Income Tax Department"]
AGENCIES_HI = ["सीबीआई", "मुंबई पुलिस साइबर सेल", "नारकोटिक्स ब्यूरो", "प्रवर्तन निदेशालय", "दिल्ली पुलिस", "कस्टम विभाग"]
AGENCIES_KN = ["ಸಿಬಿಐ", "ಮುಂಬೈ ಪೊಲೀಸ್ ಸೈಬರ್ ಸೆಲ್", "ನಾರ್ಕೋಟಿಕ್ಸ್ ಬ್ಯೂರೋ", "ಜಾರಿ ನಿರ್ದೇಶನಾಲಯ", "ದೆಹಲಿ ಪೊಲೀಸ್", "ಕಸ್ಟಮ್ಸ್ ಇಲಾಖೆ"]
OFFICERS = ["Inspector Vikram Rathore", "Officer Rajesh Sharma", "DCP Amit Verma", "Sub-Inspector Sanjay Patil",
            "Officer Rohit Malhotra", "ACP Deepak Yadav", "Inspector Anil Kapoor"]
COURIERS = ["FedEx", "DHL", "Blue Dart", "DTDC", "India Post", "Aramex"]
CITIES = ["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Pune", "Kolkata", "Mysuru", "Hubballi", "Mangaluru"]
CITIES_HI = ["मुंबई", "दिल्ली", "बेंगलुरु", "हैदराबाद", "चेन्नई", "पुणे"]
CITIES_KN = ["ಮುಂಬೈ", "ದೆಹಲಿ", "ಬೆಂಗಳೂರು", "ಹೈದರಾಬಾದ್", "ಮೈಸೂರು", "ಮಂಗಳೂರು"]
BANKS = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Canara Bank", "Kotak Bank", "Bank of Baroda", "PNB"]
APPS = ["SBI YONO Lite", "RewardsPro", "AxisSecure", "TradeMax Pro", "StockKing", "QuickLoan Plus", "BharatCash"]
MERCHANTS = ["Amazon", "Flipkart", "Swiggy", "Zomato", "Myntra", "BigBasket", "Meesho"]
SCAM_LINKS = ["bit.ly/3xKyc9", "sbi-kyc-update.in/login", "tinyurl.com/upd8-now", "hdfc-secure-verify.top",
              "bescom-pay.xyz/bill", "indiapost-redeliver.cc", "wa.me/919876501234", "t.me/earnfast_jobs",
              "fedex-clearance.help/pay", "kbc-winner.online/claim", "pan-update-gov.in.co/verify", "rbi-verify.club"]
LEGIT_SITES = ["sbi.co.in", "hdfcbank.com", "bescom.karnataka.gov.in", "amazon.in/orders", "irctc.co.in", "uidai.gov.in"]


def _amt(rng: random.Random, lo: int, hi: int) -> str:
    v = rng.randrange(lo, hi, 500)
    head, tail = str(v)[:-3], str(v)[-3:]
    parts = []
    while len(head) > 2:  # Indian digit grouping: ...,xx,xxx
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts + [tail])


def _phone(rng: random.Random) -> str:
    return f"+91 {rng.choice('6789')}{rng.randrange(10**8, 10**9)}"


def _upi(rng: random.Random) -> str:
    return rng.choice(["rbi.verify", "cbi.safe", "secure.acc", "govt.pay", "trade.vip"]) + str(rng.randrange(10, 99)) + "@" + rng.choice(["ybl", "okaxis", "paytm", "oksbi"])


def _digits(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("0123456789") for _ in range(n))


def build_slots(rng: random.Random) -> Dict[str, Callable[[], str]]:
    """Return slot-name -> generator (each call draws a fresh value from ``rng``)."""
    n_hours = lambda: str(rng.randint(1, 6))
    return {
        "name": lambda: rng.choice(NAMES), "name_hi": lambda: rng.choice(NAMES_HI), "name_kn": lambda: rng.choice(NAMES_KN),
        "agency": lambda: rng.choice(AGENCIES), "agency_hi": lambda: rng.choice(AGENCIES_HI), "agency_kn": lambda: rng.choice(AGENCIES_KN),
        "officer": lambda: rng.choice(OFFICERS), "courier": lambda: rng.choice(COURIERS),
        "city": lambda: rng.choice(CITIES), "city_hi": lambda: rng.choice(CITIES_HI), "city_kn": lambda: rng.choice(CITIES_KN),
        "amt": lambda: _amt(rng, 200, rng.choice([3000, 20000, 99000])), "amt2": lambda: _amt(rng, 100000, 4900000),
        "small": lambda: "₹" + str(rng.choice([5, 10, 25, 49, 99, 150, 299, 499])),
        "case": lambda: f"{rng.choice(['MH', 'DL', 'KA', 'CB'])}/{rng.randint(2023, 2025)}/{rng.randint(1000, 99999)}",
        "phone": lambda: _phone(rng), "link": lambda: rng.choice(SCAM_LINKS), "upi": lambda: _upi(rng),
        "acct": lambda: _digits(rng, rng.choice([10, 12, 14])), "bank": lambda: rng.choice(BANKS),
        "n": n_hours, "tm": lambda: f"{rng.randint(1, 11)}:{rng.choice(['00', '15', '30', '45'])} {rng.choice(['AM', 'PM'])}",
        "awb": lambda: _digits(rng, 12), "otp": lambda: _digits(rng, 6), "pct": lambda: str(rng.choice([20, 30, 40, 50, 80, 90])),
        "date": lambda: f"{rng.randint(1, 28)} {rng.choice(['Oct', 'Nov', 'Dec', 'Jan'])}",
        "app": lambda: rng.choice(APPS), "merchant": lambda: rng.choice(MERCHANTS),
        "lsite": lambda: rng.choice(LEGIT_SITES), "bill": lambda: _digits(rng, 10),
        "prize": lambda: rng.choice(["₹25,00,000", "₹50,00,000", "₹10,00,000", "₹1,00,00,000"]),
        "units": lambda: str(rng.randint(80, 450)), "ref": lambda: f"{rng.choice(['SR', 'TX', 'RF'])}{_digits(rng, 7)}",
        "bal": lambda: _amt(rng, 1500, 90000), "group": lambda: rng.choice(["VIP Alpha", "Profit Club", "Smart Investors", "Elite Traders"]),
    }
