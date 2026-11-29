"""Offline risk check for the links, phone numbers, UPI IDs and amounts inside a message.

Each entity gets a risk level and the plain-language reasons behind it:
  high      strong scam signal (look-alike bank domain, link shortener, APK download, IP-address link)
  medium    worth caution (unknown domain on a cheap TLD, foreign phone number, UPI ID to pay)
  low       nothing suspicious found, but it cannot be verified offline
  official  a known official domain or helpline
No network lookups are made: everything is decided from the text itself, so it works offline and is explainable.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional

# Official domains (and their subdomains) for brands that scammers impersonate most in India
OFFICIAL_DOMAINS = {
    "sbi.co.in", "onlinesbi.sbi", "sbi.bank.in", "hdfcbank.com", "icicibank.com", "axisbank.com", "kotak.com",
    "pnbindia.in", "bankofbaroda.in", "canarabank.com", "unionbankofindia.co.in", "yesbank.in", "idfcfirstbank.com",
    "rbi.org.in", "npci.org.in", "uidai.gov.in", "incometax.gov.in", "epfindia.gov.in", "cybercrime.gov.in",
    "sancharsaathi.gov.in", "india.gov.in", "gov.in", "nic.in", "indiapost.gov.in", "paytm.com", "phonepe.com",
    "amazon.in", "amazon.com", "flipkart.com", "fedex.com", "dhl.com", "bluedart.com", "bescom.co.in",
    "tangedco.org", "irctc.co.in", "whatsapp.com", "google.com", "youtube.com",
}
# Brand words that only appear in a domain legitimately when the domain is official
BRANDS = ["sbi", "yono", "hdfc", "icici", "axis", "kotak", "pnb", "baroda", "canara", "rbi", "npci", "uidai", "aadhaar",
          "aadhar", "incometax", "epfo", "paytm", "phonepe", "gpay", "amazon", "flipkart", "fedex", "dhl", "bluedart",
          "indiapost", "bescom", "irctc", "cbi", "police", "customs", "trai", "kyc"]
SHORTENERS = {"bit.ly", "tinyurl.com", "t.ly", "cutt.ly", "is.gd", "goo.gl", "rb.gy", "shorturl.at", "tiny.cc",
              "ow.ly", "t.co", "rebrand.ly", "s.id", "v.gd"}
RISKY_TLDS = {"cc", "xyz", "top", "club", "online", "site", "buzz", "icu", "live", "info", "tk", "ml", "ga", "cf",
              "gq", "work", "click", "link", "shop", "store", "vip", "loan", "win", "bid", "monster", "rest"}
COMMON_TLDS = RISKY_TLDS | {"com", "in", "org", "net", "co", "gov", "io", "me", "app", "ai", "bank", "sbi", "edu"}
OFFICIAL_NUMBERS = {"1930": "National cyber-fraud helpline", "112": "Emergency helpline", "100": "Police",
                    "14422": "Sanchar Saathi (report fraud calls)", "1800111109": "RBI helpline"}
# Common UPI handles (the part after @); anything else with @ is treated as an e-mail address
UPI_HANDLES = {"ybl", "ibl", "axl", "okaxis", "oksbi", "okhdfcbank", "okicici", "paytm", "ptyes", "ptaxis", "pthdfc",
               "ptsbi", "upi", "apl", "yapl", "rapl", "jupiteraxis", "fbl", "sbi", "icici", "hdfcbank", "axisbank",
               "kotak", "pnb", "barodampay", "unionbank", "freecharge", "airtel", "jio", "slice", "waaxis"}

HOMOGLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a"})
GENERIC_BASES = {"india", "gov", "nic", "google", "youtube", "whatsapp"}  # too generic for look-alike checks
# Scheme/www links in any case; bare domains only in lower case, so "karo.In" after a missing space is not a link
URL_RE = re.compile(
    r"(?i:https?://|www\.)[^\s<>\"']+"
    r"|\b(?:" + "|".join(re.escape(d) for d in sorted(SHORTENERS, key=len, reverse=True)) + r")/[^\s<>\"']*"
    r"|\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:" + "|".join(sorted(COMMON_TLDS, key=len, reverse=True)) +
    r")\b(?:/[^\s<>\"']*)?")
UPI_RE = re.compile(r"\b[a-z0-9][a-z0-9._-]{1,63}@([a-z][a-z0-9]{1,30})\b(?!\.[a-z])", re.I)
EMAIL_RE = re.compile(r"\b[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+\b", re.I)
PHONE_RE = re.compile(r"(?<![\w+])(?:\+|00)?(?:\d[\s-]?){4,14}\d(?!\w)")
AMOUNT_RE = re.compile(r"(?:₹|\brs\.?|\binr)\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:lakh|lac|crore|cr|k)\b)?"
                       r"|\b\d[\d,]*(?:\.\d+)?\s?(?:lakh|lac|crore|rupees|rupaye|रुपये|ರೂಪಾಯಿ)\b", re.I)


def _levenshtein(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _host(url: str) -> str:
    u = re.sub(r"^(?:https?://)", "", url, flags=re.I)
    host = re.split(r"[/?#:]", u, maxsplit=1)[0].lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def _is_official(host: str) -> bool:
    return any(host == d or host.endswith("." + d) for d in OFFICIAL_DOMAINS)


def check_url(url: str) -> Dict:
    host = _host(url)
    reasons: List[str] = []
    level = "low"
    if _is_official(host):
        return {"risk": "official", "reasons": [f"{host} is an official domain."], "host": host}
    labels = host.split(".")
    tld = labels[-1] if labels else ""
    name = ".".join(labels[:-1])
    if host in SHORTENERS:
        level = "high"; reasons.append("Link shortener: hides the real destination.")
    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
        level = "high"; reasons.append("Uses a raw IP address instead of a domain name.")
    if re.search(r"\.apk(?:$|[?#])", url, re.I):
        level = "high"; reasons.append("Downloads an Android app (.apk) from outside the Play Store.")
    # undo digit look-alikes (amaz0n, paytrn) before looking for brand names
    plain = name.replace("-", "").replace(".", "").translate(HOMOGLYPHS).replace("rn", "m")
    brands = [b for b in BRANDS if b in plain]
    if brands:
        level = "high"; reasons.append(f"Uses the name '{brands[0]}' but is not that organisation's official domain.")
    else:
        for off in OFFICIAL_DOMAINS:
            base = off.split(".")[0]
            first = labels[0] if labels else ""
            if base in GENERIC_BASES:
                continue
            if len(base) >= 4 and first != base and _levenshtein(first, base) <= 2:
                level = "high"; reasons.append(f"Looks like '{off}' with a few letters changed (typosquatting).")
                break
    if tld in RISKY_TLDS:
        if level != "high":
            level = "medium"
        reasons.append(f"Ends in .{tld}, a cheap domain ending often used for throw-away scam sites.")
    if url.lower().startswith("http://"):
        if level == "low":
            level = "medium"
        reasons.append("Not secure (http, not https).")
    if name.count("-") >= 2 or re.search(r"\d{3,}", name):
        if level == "low":
            level = "medium"
        reasons.append("Unusual domain made of several joined words or numbers.")
    if not reasons:
        reasons.append("Nothing suspicious in the address itself, but it cannot be verified offline.")
    return {"risk": level, "reasons": reasons, "host": host}


def check_phone(raw: str) -> Optional[Dict]:
    digits = re.sub(r"\D", "", raw)
    if raw.strip().startswith("00"):
        digits = digits[2:]
        intl = True
    else:
        intl = raw.strip().startswith("+")
    if digits in OFFICIAL_NUMBERS:
        return {"risk": "official", "reasons": [f"{OFFICIAL_NUMBERS[digits]}."]}
    if len(digits) < 8:
        return None  # too short to be a phone number (OTP, amount, year...)
    if intl and not digits.startswith("91"):
        return {"risk": "medium", "reasons": ["Foreign number: many digital-arrest calls come from abroad or via internet calling."]}
    local = digits[2:] if digits.startswith("91") and len(digits) == 12 else digits
    if digits.startswith("1800") or digits.startswith("1860"):
        return {"risk": "low", "reasons": ["Toll-free number: check it matches the one printed on the official website."]}
    if len(local) == 10 and local[0] in "6789":
        return {"risk": "low", "reasons": ["Indian mobile number. Officials do not call from personal mobiles; report fraud numbers on Sanchar Saathi (Chakshu)."]}
    if len(local) in (10, 11) and local[0] == "0":
        return {"risk": "low", "reasons": ["Indian landline number. Verify it independently before calling back."]}
    return None


def extract_entities(text: str) -> Dict:
    """Find and assess links, phone numbers, UPI IDs, e-mails and amounts. Offsets are character indices."""
    ents: List[Dict] = []
    taken: List[range] = []

    def free(s: int, e: int) -> bool:
        return all(e <= r.start or s >= r.stop for r in taken)

    def add(kind: str, s: int, e: int, info: Dict) -> None:
        ents.append({"type": kind, "text": text[s:e], "start": s, "end": e, **info})
        taken.append(range(s, e))

    for m in EMAIL_RE.finditer(text):
        if free(m.start(), m.end()):
            add("email", m.start(), m.end(), {"risk": "low", "reasons": ["E-mail address: banks and police never ask you to reply with details by e-mail."]})
    for m in UPI_RE.finditer(text):
        if free(m.start(), m.end()) and m.group(1).lower() in UPI_HANDLES:
            add("upi", m.start(), m.end(), {"risk": "medium", "reasons": [
                "UPI payment ID. Police, CBI and banks never collect fines or 'verification' money by UPI."]})
    for m in URL_RE.finditer(text):
        s, e = m.start(), m.end()
        while e > s and text[e - 1] in ".,;:!?)":
            e -= 1
        if free(s, e) and "." in text[s:e]:
            info = check_url(text[s:e])
            add("url", s, e, {"risk": info["risk"], "reasons": info["reasons"], "host": info["host"]})
    for m in AMOUNT_RE.finditer(text):
        if free(m.start(), m.end()):
            add("amount", m.start(), m.end(), {"risk": "low", "reasons": ["Money amount mentioned."]})
    for m in PHONE_RE.finditer(text):
        s, e = m.start(), m.end()
        while e > s and not text[e - 1].isdigit():
            e -= 1
        if free(s, e):
            info = check_phone(text[s:e])
            if info:
                add("phone", s, e, info)
    for m in re.finditer(r"(?<!\d)(1930|112|14422)(?!\d)", text):
        if free(m.start(), m.end()):
            add("phone", m.start(), m.end(), {"risk": "official", "reasons": [f"{OFFICIAL_NUMBERS[m.group(1)]}."]})
    ents.sort(key=lambda d: d["start"])
    order = {"high": 0, "medium": 1, "low": 2, "official": 3}
    summary = {k: sum(1 for d in ents if d["risk"] == k) for k in order}
    worst = min((d["risk"] for d in ents), key=order.get, default=None)
    return {"entities": ents, "summary": summary, "worst": worst}
