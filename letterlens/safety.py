"""Scam and safety check: plain rules that look for warning signs, combined with the AI's view.

The rules run on the letter's own text, so their findings always point at a real sentence.
We never call a letter "genuine": the best result is "low concern".
"""

import re

from . import evidence

LEVELS = ["low", "caution", "high"]

# Type of warning sign -> how serious it is on its own.
SEVERITY = {
    "otp_password": "high",
    "unusual_payment": "high",
    "personal_account": "high",
    "sensitive_info": "caution",
    "suspicious_link": "caution",
    "urgency_threat": "caution",
    "sender_mismatch": "caution",
    "secrecy": "caution",
    "other": "caution",
}

# Sentences that *warn* about OTPs ("We will never ask for your OTP") are not requests.
NEGATION = re.compile(r"\b(never|not|don't|do not|will not|won't|no one|nobody|should not)\b", re.I)

RULES = [
    ("otp_password", re.compile(r"\b(OTP|one[- ]time (pass(word|code)|PIN)|pass ?word|Singpass (PIN|password)|PIN number)\b", re.I), True),
    ("sensitive_info", re.compile(r"\b(CVV|card number|bank (log ?in|account) details|credit card details|photo of your (NRIC|IC)|security code)\b", re.I), True),
    ("unusual_payment", re.compile(r"\b(gift ?cards?|iTunes|Google Play|Steam cards?|bitcoin|crypto(currency)?|USDT|Western Union|remittance)\b", re.I), False),
    ("personal_account", re.compile(r"\b(personal account|officer'?s? account|transfer(ring)? to the (officer|following) account|PayNow to \+?\d{8})\b", re.I), False),
    ("urgency_threat", re.compile(r"\b(within \d+ ?hours?|immediately|warrant of arrest|arrest(ed)?|police will|account(s)? will be (frozen|suspended|closed)|final notice)\b", re.I), False),
    ("secrecy", re.compile(r"\b(do not tell anyone|keep this (confidential|secret)|don't tell (anyone|your family))\b", re.I), False),
]

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "rb.gy", "cutt.ly", "is.gd", "ow.ly"}
FREE_MAIL = re.compile(r"@(gmail|yahoo|hotmail|outlook|live)\.(com|sg)\b", re.I)
GOV_SOUNDING = re.compile(r"\b(ministry|authority|board|council|bureau|customs|police|government|IRAS|CPF|HDB|ICA|MOH|MOM|court)\b", re.I)
URL_RE = re.compile(
    r"(?:https?://|www\.)?((?:[a-z0-9-]+\.)+(?:sg|com|net|org|co|io|me|ly|xyz|info|link|top|cc|biz|app|site|online|gy|gd|gl))\b(/[^\s]*)?",
    re.I,
)


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 3]


def links(text: str) -> list[str]:
    hosts = []
    for m in URL_RE.finditer(text):
        host = m.group(1).lower().removeprefix("www.")
        if host not in hosts:
            hosts.append(host)
    return hosts


# Official government services whose websites do not end in gov.sg.
OFFICIAL_NOT_GOV_SG = {"chas.sg", "parking.sg", "healthhub.sg", "lifesg.sg", "go.gov.sg"}


def is_gov_sg(host: str) -> bool:
    return host == "gov.sg" or host.endswith(".gov.sg") or host in OFFICIAL_NOT_GOV_SG


def rule_findings(pages: list[dict], sender: str) -> list[dict]:
    """Warning signs found by plain rules, each tied to the exact sentence."""
    found = []
    for p in pages:
        for s in sentences(p["text"]):
            for kind, pattern, can_be_negated in RULES:
                m = pattern.search(s)
                if m and kind == "sensitive_info" and re.match(r"\s*(No\.?|Number)?\s*:", s[m.end():]):
                    continue  # a printed label such as "Card Number: [CARD-1]" is not a request
                if m and not (can_be_negated and NEGATION.search(s)):
                    found.append({"type": kind, "quote": s, "page": p["page"], "source": "rule"})
            for host in links(s):
                if host in SHORTENERS or not is_gov_sg(host):
                    found.append({"type": "suspicious_link", "quote": s, "page": p["page"],
                                  "source": "rule", "detail": host})
            if FREE_MAIL.search(s) and GOV_SOUNDING.search(sender or ""):
                found.append({"type": "sender_mismatch", "quote": s, "page": p["page"], "source": "rule"})
    # If a government-sounding sender sends you to a non-government website, say so too.
    if GOV_SOUNDING.search(sender or "") and any(f["type"] == "suspicious_link" for f in found):
        first = next(f for f in found if f["type"] == "suspicious_link")
        found.append({"type": "sender_mismatch", "quote": first["quote"], "page": first["page"],
                      "source": "rule", "detail": first.get("detail", "")})
    return _dedupe(found)


def _dedupe(items: list[dict]) -> list[dict]:
    seen, out = set(), []
    for f in items:
        key = (f["type"], f["quote"])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def assess(pages: list[dict], sender: str, ai: dict) -> dict:
    """Combine the rules with the AI's view. The more serious of the two wins."""
    findings = rule_findings(pages, sender)
    for ind in ai.get("indicators", []):
        ev = evidence.locate(pages, ind.get("quote", ""), ind.get("page"))
        findings.append({
            "type": ind.get("type", "other"),
            "quote": ev["quote"] if evidence.is_backed(ev) else "",
            "page": ev["page"],
            "why": ind.get("why", ""),
            "source": "ai",
        })
    findings = _dedupe(findings)
    level = ai.get("level", "low") if ai.get("level") in LEVELS else "low"
    for f in findings:
        if LEVELS.index(SEVERITY.get(f["type"], "caution")) > LEVELS.index(level):
            level = SEVERITY.get(f["type"], "caution")
    return {"level": level, "indicators": findings, "advice": ai.get("advice", "")}
