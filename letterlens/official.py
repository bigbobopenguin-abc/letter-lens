"""Official phone numbers, for "Call to check".

Scam letters print their own phone numbers and links. This list lets the app show the REAL
number for the agency a letter claims to be from, plus the ScamShield Helpline, so nobody has
to trust a number printed in a suspicious letter.

Only numbers confirmed on the agencies' own websites are listed. Checked December 2026:
  ScamShield 1799        scamshield.gov.sg (24/7)
  IRAS 1800 356 8300     iras.gov.sg/contact-us/individual-income-tax
  CPF 1800 227 1188      cpf.gov.sg/service/contact-us
  HDB 6490 1111          HDB general line
  ICA 6391 6100          ica.gov.sg/contact-us
  MOH 6325 9220          MOH general line (healthwatch.moh.gov.sg, ask.gov.sg)
  Singpass 6335 3533     ask.gov.sg/singpass
  Police 1800 255 0000   police.gov.sg/contact-us (999 for emergencies)
Banks are left out on purpose: their scam lines change often, and ScamShield can connect
callers to their bank. Re-check this list before each release.
"""

import re

SCAMSHIELD = {"id": "scamshield", "name": "ScamShield Helpline", "phone": "1799", "hours": "24/7"}

AGENCIES = [
    # id, name, phone, hours, words that point to it (sender, letter text), categories
    {"id": "iras", "name": "IRAS (tax)", "phone": "1800 356 8300", "hours": "Mon–Fri 8am–5pm",
     "words": r"\bIRAS\b|Inland Revenue|income tax|property tax|\btax\b", "categories": ["tax"]},
    {"id": "cpf", "name": "CPF Board", "phone": "1800 227 1188", "hours": "Mon–Fri 8.30am–5.30pm",
     "words": r"\bCPF\b|Central Provident", "categories": ["cpf"]},
    {"id": "hdb", "name": "HDB", "phone": "6490 1111", "hours": "Mon–Fri",
     "words": r"\bHDB\b|Housing (?:&|and) Development Board", "categories": ["hdb"]},
    {"id": "ica", "name": "ICA", "phone": "6391 6100", "hours": "Mon–Fri 8am–5.30pm",
     "words": r"\bICA\b|Immigration (?:&|and) Checkpoints|passport", "categories": []},
    {"id": "moh", "name": "Ministry of Health", "phone": "6325 9220", "hours": "Mon–Fri",
     "words": r"\bMOH\b|Ministry of Health", "categories": []},
    {"id": "singpass", "name": "Singpass Helpdesk", "phone": "6335 3533", "hours": "Mon–Fri",
     "words": r"Singpass", "categories": []},
    {"id": "police", "name": "Police Hotline", "phone": "1800 255 0000", "hours": "24/7 · 999 for emergencies",
     "words": r"\bpolice\b|\bSPF\b|warrant of arrest|\barrest", "categories": []},
]


def digits(number: str) -> str:
    return re.sub(r"\D", "", number)


def tel(number: str) -> str:
    return "tel:" + digits(number)


def match(result: dict) -> list[dict]:
    """Up to two agencies this letter is from, or claims to be from. The sender's name and the
    letter's category count most; a mention in the text (e.g. "warrant of arrest") counts less."""
    sender = result["sender"]["name"]
    text = " ".join(p["text"] for p in result["pages"])
    scored = []
    for order, a in enumerate(AGENCIES):
        if re.search(a["words"], sender, re.I) or result["category"] in a["categories"]:
            scored.append((0, order, a))
        elif re.search(a["words"], text, re.I):
            scored.append((1, order, a))
    return [a for _, _, a in sorted(scored, key=lambda x: x[:2])][:2]


def call_list(result: dict) -> list[dict]:
    """Numbers to show: ScamShield first when the letter looks risky, then the real agency."""
    numbers = match(result)
    if result["scam"]["level"] != "low":
        numbers = [SCAMSHIELD] + numbers
    return numbers


def unofficial_numbers(result: dict) -> list[str]:
    """Phone numbers printed in the letter that are not the official number we know."""
    known = {digits(a["phone"]) for a in AGENCIES} | {SCAMSHIELD["phone"]}
    return [c["value"] for c in result["contacts"]
            if c["kind"] == "phone" and digits(c["value"]) and digits(c["value"]) not in known]
