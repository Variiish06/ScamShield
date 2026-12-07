"""Rule-based multilingual tactic detector (English / Hinglish / Kanglish / Devanagari / Kannada).

Used both as the tactic *baseline* and as the runtime fallback when the transformer is unavailable.
Each tactic has a list of case-insensitive regexes. Matches are merged greedily (longest wins).
Some tactics (PAYMENT, PERSONAL_INFO, LINK) skip matches that sit inside a negated sentence
("never share your OTP") to avoid flagging safety advice.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Pattern

AMT = r"(?:₹|rs\.?|inr)\s?[\d,]+(?:\.\d+)?"
NEG = re.compile(r"(do not|don't|dont|never|will not|won't|kabhi nahi|nahi (?:maangta|maangte|mangta|mangte|poochta|chahiye)|"
                 r"na karein|na kijiye|maadabedi|keluvudilla|nahi karein|official (?:app|portal|website)|nearest office|"
                 r"नहीं|कभी|न करें|ಬೇಡ|ಬೇಕಾಗಿಲ್ಲ|ಕೇಳುವುದಿಲ್ಲ|ಅಧಿಕೃತ ಆ್ಯಪ್|ಹತ್ತಿರದ ಕಚೇರಿ)", re.I)
FEAR_NEG = re.compile(r"(does not exist|doesn't exist|no such|scam (?:news|ki news)|about that digital arrest|"
                      r"fake calls?|koi kaanoon nahi|kaanoonu illa|कोई कानून नहीं|ಕಾನೂನಿನಲ್ಲಿ ಇಲ್ಲ|report at 1930)", re.I)

LEXICON: Dict[str, List[str]] = {
    "AUTHORITY_IMPERSONATION": [
        r"\b(?:cbi|ncb|trai|rbi|sebi|enforcement directorate|narcotics(?: control)?(?: bureau| dept| department)?|"
        r"customs?(?: officer| dept| department)?|income tax(?: dept| department)?|supreme court(?: of india)?|"
        r"(?:mumbai|delhi) (?:police|crime branch)(?: cyber cell| crime branch)?|cyber ?(?:crime|cell|police|wing)(?: branch| cell| wing| police)?|"
        r"crime branch|telecom regulatory authority|ed office|judge)(?:\s+(?:officer|headquarters|notice|order))?\b",
        r"\b(?:inspector|dcp|acp|sub-inspector|officer)\b(?:\s+(?-i:[A-Z][a-z]+)){0,2}",
        r"\b(?:fedex|dhl|blue ?dart|dtdc|india post|aramex|sbi|hdfc(?: bank)?|icici(?: bank)?|axis(?: bank)?|canara(?: bank)?|"
        r"pnb|kotak|yono|jio|airtel|vodafone|amazon|flipkart|kbc|bescom|fastag|paytm|microsoft support|customer care|"
        r"bank manager|head office|electricity board|bijli vibhag|gas agency|lpg gas agency|hotel booking agency)\b",
        r"सीबीआई|पुलिस|नारकोटिक्स|कस्टम|प्रवर्तन निदेशालय|केबीसी|सेबी|एसबीआई|आरबीआई|सुप्रीम कोर्ट|हेड ऑफिस|"
        r"ಸಿಬಿಐ|ಪೊಲೀಸ್|ನಾರ್ಕೋಟಿಕ್ಸ್|ಕಸ್ಟಮ್ಸ್|ಜಾರಿ ನಿರ್ದೇಶನಾಲಯ|ಕೆಬಿಸಿ|ಸೆಬಿ|ಬೆಸ್ಕಾಂ|ಕೆನರಾ ಬ್ಯಾಂಕ್|ಆರ್\u200c?ಬಿಐ|"
        r"ಸುಪ್ರೀಂ ಕೋರ್ಟ್|ಮುಖ್ಯ ಕಚೇರಿ|ಅಧಿಕಾರಿ|अधिकारी",
    ],
    "URGENCY_THREAT": [
        r"\b(?:urgent(?:ly)?|immediately|asap|right now|at once|last (?:warning|chance|date|day)|expires? (?:today|tonight|in)|"
        r"today only|tonight|within \d+ ?(?:hours?|hrs?|mins?|minutes?)|in \d+ ?(?:hours?|minutes?)|only \d+ (?:seats?|slots?|hours?)(?: left)?|"
        r"limited (?:seats|slots)|hurry(?: up)?|offer (?:closes|ends|expires)|only today|turant|jaldi|aaj (?:hi|raat)|"
        r"\d+ (?:ghante|minute) (?:me|mein)|aakhri (?:warning|chance)|takshana|bega|ivattu raatri|\d+ gante (?:olage|alli)|"
        r"kone (?:warning|dina|avakasha)|(?:aaj|ivattu) (?:last|kone)|will be (?:blocked|disconnected|deactivated|closed|cancelled)|"
        r"(?:block|band|cut|deactivate|freeze) ho(?: jayega| jayegi)?|(?:block|cut|freeze|deactivate|cancel) aagutte)\b",
        r"तुरंत|आज ही|आज रात|जल्दी|आखिरी|बंद हो जाएगा|सस्पेंड|ತಕ್ಷಣ|ಇಂದೇ|ಇಂದು ರಾತ್ರಿ|ಬೇಗ|ಕೊನೆಯ ದಿನ(?!ಾಂಕ)|"
        r"ಬ್ಲಾಕ್ ಆಗುತ್ತದೆ|ಬಂದ್ ಆಗುತ್ತದೆ|ಸ್ಥಗಿತ",
    ],
    "ISOLATION_SECRECY": [
        r"\b(?:do ?n[o']?t|never)\s+(?:tell|inform|disconnect|mention|discuss|consult|call|speak|talk|mute|leave|move|share signals)\b[^.!?]{0,40}",
        r"\b(?:stay|remain|keep)\s+(?:on|the)\s+(?:the\s+)?(?:video\s+)?(?:call|line)\b|\bkeep (?:the )?camera on\b|"
        r"\b(?:tell|inform)\s+(?:nobody|no one)\b|\b(?:confidential|secret investigation|keep (?:this|it) (?:confidential|secret|quiet))\b|"
        r"\bdelete this chat\b",
        r"\bkisi (?:ko|se) mat\b[^.!?]{0,25}|\bmat (?:batana|batao|bataiye|poochna|jana|katna|kijiye)\b[^.!?]{0,25}|"
        r"\b(?:disconnect|call|phone) (?:mat|nahi)\b[^.!?]{0,25}|\bgupt rakho\b|\bkatna mat\b",
        r"\b(?:yarigu|yaarigu|yarotteyu|family ge|appa ge|mane avarige)\s*(?:heli|helabedi)\w*|\b(?:disconnect|cut|call) maadabedi\b|"
        r"\bhorage hogabedi\b|\bgupta ittukolli\b|\bhelabedi\b",
        r"मत (?:बताना|बताइए|कीजिए)[^।]{0,20}|किसी को मत[^।]{0,20}|कॉल काटना मत|ಹೇಳಬೇಡಿ|ಕಟ್ ಮಾಡಬೇಡಿ|ಹೊರಗೆ ಹೋಗಬೇಡಿ",
    ],
    "PAYMENT_DEMAND": [
        r"\b(?:pay|payment|transfer|transform|deposit|send|remit|recharge|bharo|bhariye|bhejo|bhejiye|bhej do|jama kijiye|jama karo|"
        r"kodi|kalisi|haaki|trf|trf to)\b(?:\s+\S+){0,6}?\s*" + AMT,
        r"\b(?:pay|transfer|transform|deposit|send|remit)\s+(?:an\s+)?amount\s+(?:of\s+)?[\d,]+\b",
        r"\b(?:pay|bharo|bhariye|kodi|kalisi|maadi|karo)\b[^.]{0,50}?\b(?:fee|charges?|tax|duty|deposit|upi)\b",
        r"\b(?:registration|processing|clearance|activation|redelivery|vip|refundable|insurance|security|starter|kit|shipping|"
        r"verification|bail|margin)\s*(?:fee|charges?|deposit|duty|kit|pack)s?\b[^.]{0,30}",
        r"\b(?:safe|secure|verification)\s+(?:rbi\s+)?(?:account|wallet)\b|\brbi (?:safe|secure) account\b",
        r"\b\w+@(?:ybl|okaxis|paytm|oksbi)\b",
        AMT + r"[^.]{0,30}?\b(?:tax|fee|duty|deposit|security|processing|settlement|charge)\b",
        r"(?:₹|rs\.?)\s?[\d,]+[^.।]{0,40}?(?:ಪಾವತಿಸಿ|ವರ್ಗಾಯಿಸಿ|ಜಮೆ ಮಾಡಿ|ಜಮಾ ಮಾಡಿ|ಕಳುಹಿಸಿ|ಹಾಕಿ|ट्रांसफर करें|जमा करें|भरें|भुगतान करें|डालें)|"
        r"\b[\d,]+\s*(?:ರೂಪಾಯಿ|रुपये)[^.।]{0,30}?(?:ಪಾವತಿಸಿ|ವರ್ಗಾಯಿಸಿ|ಕಳುಹಿಸಿ|ಹಾಕಿ|ट्रांसफर करें|जमा करें|भेजें)|"
        r"rbi\s*(?:सेफ|सुरक्षित)\s*अकाउंट|सुरक्षित\s*खाते|ಸುರಕ್ಷಿತ\s*ಖಾತೆ\S*|"
        r"खाते में\s*(?:डालिए|डालें|भेजें|जमा करें|ट्रांसफर करें)|ಖಾತೆಗೆ\s*(?:ಹಾಕಿ|ವರ್ಗಾಯಿಸಿ|ಕಳುಹಿಸಿ|ಜಮಾ ಮಾಡಿ)",
        r"(?:ट्रांसफर करें|जमा करें|भुगतान करें|ಪಾವತಿಸಿ|ವರ್ಗಾಯಿಸಿ|ಜಮೆ ಮಾಡಿ|ಜಮಾ ಮಾಡಿ)",
    ],
    "PERSONAL_INFO_REQUEST": [
        r"\b(?:share|send|enter|submit|provide|tell|read out|upload|verify|confirm|daalo|daaliye|bhejo|bhejiye|bataiye|batao|"
        r"bata do|kodi|kalisi|haaki|heli|reply with|whatsapp)\b(?:\s+\S+){0,5}?\s*"
        r"(?:otp|pin|cvv|aadhaar|aadhar|pan\b|password|card number|card details|bank (?:account|details|statement)|account number|"
        r"upi pin|id proof|photo id|net[- ]?banking|customer id|passport|aadhaar copy|debit card number|expiry)",
        r"\b(?:otp|pin|cvv|aadhaar|aadhar|pan|password|card details|bank details|account number|id proof)\b(?:\s+\S+){0,5}?\s*"
        r"(?:bataiye|batao|bata\w*|share karo|bhejo|bhejiye|daalo|daaliye|kodi|kalisi|haaki|heli|bhariye)\b",
        r"(?:ओटीपी|ओ\.टी\.पी\.|पिन|सीवीवी|आधार|बैंक विवरण)(?:\s+\S+){0,4}?\s*(?:बताइए|बताओ|बताएं|दें|शेयर करें|डालें|भेजें|दर्ज करें)|"
        r"(?:ಓಟಿಪಿ|ಒಟಿಪಿ|ಪಿನ್|ಸಿವಿವಿ|ಆಧಾರ್|ಬ್ಯಾಂಕ್ ವಿವರ)(?:\s+\S+){0,4}?\s*(?:ಹೇಳಿ|ಕೊಡಿ|ಹಾಕಿ|ಕಳುಹಿಸಿ|ನೀಡಿ|ನಮೂದಿಸಿ)|"
        r"कार्ड नंबर[^।]{0,15}",
    ],
    "SUSPICIOUS_LINK_OR_APP": [
        r"\b(?:bit\.ly|tinyurl\.com|wa\.me|t\.me)/\S+",
        r"\b[\w-]+(?:\.[\w-]+)*\.(?:top|xyz|cc|club|online|help|site|icu|live|buzz|co)(?:/\S*)?",
        r"\b[\w-]+\.(?:in|com)/(?:login|pay|verify|update|claim|upd\w*)\S*",
        r"\b\S+\.apk\b",
        r"\b(?:install|download)\s+(?:the\s+)?\S+(?:\s+\S+){0,2}?\s*(?:app|apk)\b|\b(?:install|download)\s+(?:anydesk|teamviewer|\S+\.apk)",
        r"\b(?:click|tap|open)\s+(?:here|the link|this link|link|on)\b[^.]{0,30}|\bscan\s+(?:this\s+)?(?:qr)\b[^.]{0,30}|"
        r"\bcollect request\b|\bapprove the collect\b",
        r"\banydesk\b|\bteamviewer\b|\b(?:join|via|on)\s+(?:our\s+|the\s+)?(?:telegram|whatsapp)(?:\s+(?:group|channel))?\b[^.]{0,20}",
        r"\b(?:link|yahan|illi)\s+(?:par\s+)?(?:click|update|claim|reschedule|maadi|karo)\b[^.]{0,30}|"
        r"\b(?:update|verify|redeem|claim|reschedule|apply)\w*\s*(?:here|now|at)?:\s*\S+",
        r"लिंक|ऐप डाउनलोड|टेलीग्राम|ಲಿಂಕ್|ಆ್ಯಪ್ ಡೌನ್‌ಲೋಡ್|ಟೆಲಿಗ್ರಾಂ",
    ],
    "TOO_GOOD_TO_BE_TRUE": [
        r"\b(?:earn|make|kamao|kamaye|sampadisi)\s+(?:up to\s+)?(?:" + AMT + r")(?:\s+(?:per|daily|a|every|each|weekly|monthly|roz|dinakke)\b[^.!]{0,25})?",
        r"\b(?:guaranteed|assured|100%|zero risk|no risk|risk[- ]free|sure ?shots?|double your money|2x|10x|"
        r"\d+x returns?|\d+% (?:monthly|daily|guaranteed|returns?|discount|accuracy)|pakka|pakke|khachita|pakki)\b[^.!]{0,30}",
        r"\b(?:you (?:have )?won|you are (?:today's )?(?:lucky )?winner|lucky (?:winner|draw)|congratulations|badhai ho|"
        r"abhinandane|jackpot|free iphone|brand new car|no (?:experience|investment|documents)(?: needed| required)?|without documents|"
        r"work from home|ghar baithe|refunded in full|full refund|poora paisa wapas|waapas sigutte|pre-approved|instant loan|"
        r"bina (?:documents|cibil)|cibil illade|documents illade|reward points|refund of [^.]{0,15} (?:is )?pending|refund pending|"
        r"free (?:premium|recharge|iphone)|lucky draw|mahindra thar|jeete hain|jeet gaya|jeeti|gediddiri|gedditu)\b[^.!]{0,30}",
        r"घर बैठे|गारंटी|जीते|बधाई|कमाएँ|ಗೆದ್ದಿದ್ದೀರಿ|ಖಚಿತ ಲಾಭ|ಗಳಿಸಿ|ಅಭಿನಂದನೆ|ಬಹುಮಾನ|पूरा पैसा वापस|वापस मिल जाएगा|लौटा दिया जाएगा|ಪೂರ್ತಿ ಹಣ ವಾಪಸ್|ಹಣ ವಾಪಸ್",
    ],
    "FEAR_LEGAL_CONSEQUENCE": [
        r"\b(?:will|shall|be|face|get)\s+(?:be\s+)?(?:arrest\w*|prosecuted|jailed)\b|\barrest warrant\b|\bwarrant (?:issued|nikal|jaari|barutte)\b|"
        r"\bnon-bailable\b|\bndps\b|\bmoney laundering\b|\bhawala\b|\bdigital arrest\b|\bjail\b|\bprosecut\w+\b|\blegal action\b|"
        r"\bpolice complaint\b|\baccounts? (?:will be )?(?:frozen|freeze)\b|\bfreeze\b|\bpermanently (?:closed|blocked)\b|"
        r"\bfir\b[^.]{0,30}\b(?:registered|filed|darj|daakhal\w*)\b|\bfir (?:will|me|alli)\b|\b(?:rape|child pornography|human trafficking|sex racket|obscene)\b",
        r"\barrest (?:hoga|kiya jayega|ho jayega|karenge|aagutte|madtivi|maadtivi)\b|\bgir?ftar\b|\bsaza\b|\bcase (?:chalega|darj|aagutte)\b|"
        r"\bfir (?:darj|me naam)\b|\bdrugs?\b[^.!]{0,20}|\bmdma\b|\bgo viral\b|\bviral (?:kar|aagutte|ho)\w*|\bsend (?:it )?to (?:all )?your (?:family|contacts|relatives)\b|"
        r"\b(?:family|contacts|office|relatives|rishtedaron) (?:ko|ge) (?:bhej|kalisu)\w*",
        r"गिरफ्तार\w*|वारंट|एफआईआर|मनी लॉन्ड्रिंग|डिजिटल अरेस्ट|जेल|ड्रग्स|ಬಂಧ\w*|ವಾರಂಟ್|ಎಫ್‌ಐಆರ್|ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್|ಹಣ ವರ್ಗಾವಣೆ ಪ್ರಕರಣ|ಡ್ರಗ್ಸ್",
    ],
}

# Priority when two tactics match exactly the same span length (lower index wins).
PRIORITY = ["ISOLATION_SECRECY", "PAYMENT_DEMAND", "PERSONAL_INFO_REQUEST", "SUSPICIOUS_LINK_OR_APP", "FEAR_LEGAL_CONSEQUENCE",
            "TOO_GOOD_TO_BE_TRUE", "URGENCY_THREAT", "AUTHORITY_IMPERSONATION"]
NEGATION_SENSITIVE = {"PAYMENT_DEMAND", "PERSONAL_INFO_REQUEST", "SUSPICIOUS_LINK_OR_APP"}

_COMPILED: Dict[str, List[Pattern[str]]] = {
    t: [re.compile(p, re.I | re.U) for p in pats] for t, pats in LEXICON.items()
}


@dataclass(frozen=True)
class Span:
    """A tactic span with character offsets (end exclusive)."""
    start: int
    end: int
    label: str
    text: str = ""

    def as_list(self) -> list:
        return [self.start, self.end, self.label]


def _negated(text: str, s: int, e: int) -> bool:
    ctx_start = max(0, text.rfind(".", 0, s) + 1, s - 40)
    ctx_end = min(len(text), e + 40)
    tail_stop = text.find(".", e)
    if tail_stop != -1:
        ctx_end = min(ctx_end, tail_stop)
    return bool(NEG.search(text[ctx_start:ctx_end]))


def detect_tactics(text: str) -> List[Span]:
    """Find non-overlapping tactic spans in ``text`` using the lexicon."""
    cands = []
    for tactic, pats in _COMPILED.items():
        for p in pats:
            for m in p.finditer(text):
                s, e = m.start(), m.end()
                while e < len(text) and e > s and text[e - 1].isalnum() and text[e].isalnum():  # never cut a word
                    e += 1
                while e > s and text[e - 1] in " .,;:!?":  # trim trailing punctuation/space
                    e -= 1
                if e <= s:
                    continue
                if tactic in NEGATION_SENSITIVE and _negated(text, s, e):
                    continue
                if tactic == "FEAR_LEGAL_CONSEQUENCE":
                    ctx = text[max(0, s - 45) : min(len(text), e + 45)]
                    if FEAR_NEG.search(ctx):
                        continue
                cands.append((s, e, tactic))
    cands.sort(key=lambda c: (-(c[1] - c[0]), PRIORITY.index(c[2]), c[0]))
    chosen: List[tuple] = []
    for s, e, t in cands:
        if all(e <= cs or s >= ce for cs, ce, _ in chosen):
            chosen.append((s, e, t))
    return [Span(s, e, t, text[s:e]) for s, e, t in sorted(chosen)]
