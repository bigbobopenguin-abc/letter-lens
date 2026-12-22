"""Find personal details in the letter's text and swap them for placeholders.

Runs on our own server, before any text goes to the AI — every time, including when a
letter is explained again. What it does with each thing it finds:

  mask       -> replaced with a placeholder such as [NAME-1]
  keep       -> left as is, because it is the organisation's own contact (letterhead or
                "please contact us at ..."), which people need to verify the letter
  uncertain  -> masked by default, and the person must review it before anything is sent

The placeholder -> original table stays in the person's own session only. It is never
stored, never shared and never sent to the AI.
"""

import re
from dataclasses import dataclass, field

LOW_CONFIDENCE = 70

TITLES = r"(?:Mr|Mrs|Ms|Mdm|Madam|Miss|Dr|Encik|Puan|Cik|Tuan|Mister)"
GENERIC_GREETING = re.compile(
    r"^(sir|madam|sir/madam|sir / madam|sir or madam|customer|valued customer|resident|residents|taxpayer|"
    r"member|patient|applicant|policyholder|all|colleagues|parent|parents|guardian|owner|occupier|householder)\b", re.I)
NAME_WORD = r"[A-Z][A-Za-z'’\-]+"
SP = r"[ \t]+"  # spaces only: a name never runs onto the next line

PATTERNS = [
    # (type, regex, group to mask)
    ("NRIC", re.compile(r"\b[STFGM][\d*]{4}\d{3}[A-Z]\b", re.I), 0),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), 0),
    ("CARD", re.compile(r"\b(?:\d{4}[ -]){3}\d{1,7}\b"), 0),
    ("ACCOUNT", re.compile(r"\b(?:A/C|Acct|Account|Policy|Customer|Member|Card|Bank account|CPF account)\s*(?:No\.?|Number|#)?\s*[:.]?\s*([A-Z0-9][A-Z0-9\- ]{3,22}\d)\b", re.I), 1),
    ("REF", re.compile(r"\b(?:Our ref|Your ref|Ref(?:erence)?|Case|Application|Invoice|Bill)\s*(?:No\.?|Number|#)?\s*[:.]\s*([A-Z0-9][A-Z0-9/\-]{3,24})\b", re.I), 1),
    ("ACCOUNT", re.compile(r"\b\d{3}-\d{5,6}-\d{1,3}\b"), 0),
    ("PHONE", re.compile(r"(?<![\d$.,])(?:\+65[\s-]?)?(?:[3689]\d{3}[\s-]?\d{4}|1[\s-]?800[\s-]?\d{3}[\s-]?\d{4})(?!\d|[,.]\d)"), 0),
    ("DOB", re.compile(r"\b(?:Date of birth|DOB|Birth date)\s*[:.]?\s*([0-9A-Za-z ,/\-]{6,20}\d)", re.I), 1),
    ("PASSPORT", re.compile(r"\bPassport\s*(?:No\.?|Number)?\s*[:.]?\s*([A-Z]\d{7,8}[A-Z]?)\b", re.I), 1),
    ("NAME", re.compile(rf"\b{TITLES}\.?{SP}({NAME_WORD}(?:{SP}{NAME_WORD}){{0,4}})"), 1),
    ("NAME", re.compile(r"\b(?:Name|Patient|Applicant|Account holder|Recipient|Policyholder)[ \t]*:[ \t]*([^\n]{2,60})", re.I), 1),
]
ID_LABEL = re.compile(r"\b(NRIC/FIN|NRIC|FIN|IC No)\b\.?[ \t]*:[ \t]*([^\n]{1,20})", re.I)
ADDRESS_LINE = re.compile(
    r"(\b(Blk|Block)\s*\d+[A-Z]?\b|#\d{1,3}\s*-\s*\d{1,5}|\bSingapore\s*\d{6}\b|\bS\(\d{6}\)|"
    r"\b\d+[A-Z]?\s+\w+(\s\w+)?\s(Road|Rd|Street|St|Avenue|Ave|Drive|Crescent|Close|Lane|Walk|Way|Ring|Link|Jalan|Lorong)\b)", re.I)
CONTACT_CONTEXT = re.compile(
    r"(contact us|call us|call|hotline|helpline|enquir|reach us|visit (us|our)|our office|write to us|email us|"
    r"tel\b|fax\b|website|for more information|speak to|talk to)", re.I)
PERSONAL_LABEL = re.compile(r"(mobile|handphone|\bhp\b|home|your (phone|mobile|email|contact))[^\n]{0,12}$", re.I)
DATE_LINE = re.compile(r"\b\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b", re.I)
LONG_NUMBER = re.compile(r"(?<![\d$.,\[-])\d[\d -]{6,}\d(?![\d\]]|[,.]\d)")  # a full stop after is fine
SIGN_OFF = re.compile(r"^(yours (faithfully|sincerely|truly)|regards|best regards|thank you)", re.I)
HEADING_WORDS = re.compile(
    r"\b(reminder|notice|notification|charges|letter|subject|re:|council|ministry|board|authority|statement|"
    r"annual|appointment|confirmation|invoice|bill|receipt|application|approval|renewal|update|summary|result|"
    r"payment|overdue|urgent|final|important|private|confidential|department|division|office|centre|center|"
    r"hospital|clinic|polyclinic|bank|limited|ltd|pte|singapore)\b", re.I)
PLACEHOLDER = re.compile(r"\[[A-Z]+-\d+\]")


@dataclass
class Finding:
    page: int
    start: int
    end: int
    type: str
    action: str  # mask | keep | uncertain
    why: str
    value: str = field(repr=False, default="")


def _letterhead_end(text: str) -> int:
    """Character offset where the letterhead ends: the first date line near the top.

    Never past "Dear ...": anything after the greeting is the letter's body, not its letterhead.
    """
    dear = re.search(r"^Dear\b", text, re.M)
    return min(_head_by_date(text), dear.start() if dear else len(text))


def _head_by_date(text: str) -> int:
    pos = 0
    for i, line in enumerate(text.split("\n")):
        if i > 12:
            break
        if DATE_LINE.search(line):
            return pos
        pos += len(line) + 1
    first3 = text.split("\n")[:3]
    return sum(len(l) + 1 for l in first3)


def _is_official(text: str, start: int, letterhead_end: int) -> str:
    """Why this looks like the organisation's own contact detail, or ""."""
    if start < letterhead_end:
        return "letterhead"
    before = text[max(0, start - 70):start]
    ends = list(re.finditer(r"[.!?](\s|$)", before))
    if ends:
        before = before[ends[-1].end():]  # only the same sentence counts
    if PERSONAL_LABEL.search(before):
        return ""
    if CONTACT_CONTEXT.search(before):
        return "contact_sentence"
    return ""


def detect(page: int, text: str, ocr_confidence: float = 100.0) -> list[Finding]:
    found: list[Finding] = []
    head = _letterhead_end(text)

    def add(start, end, kind, action, why):
        if start < end and not PLACEHOLDER.fullmatch(text[start:end].strip()):
            found.append(Finding(page, start, end, kind, action, why, text[start:end]))

    for kind, rx, grp in PATTERNS:
        for m in rx.finditer(text):
            s, e = m.span(grp)
            if kind == "NAME" and GENERIC_GREETING.match(m.group(grp)):
                continue
            if kind == "PHONE" and re.sub(r"\D", "", m.group(0)).startswith("1800"):
                add(s, e, kind, "keep", "toll_free")  # 1800 numbers belong to organisations, never to a person
                continue
            if kind in ("PHONE", "EMAIL"):
                official = _is_official(text, s, head)
                if official:
                    add(s, e, kind, "keep", official)
                    continue
            add(s, e, kind, "mask", "pattern")

    # "Dear Mr Tan," is covered above; "Dear Tan Ah Kow," is not.
    for m in re.finditer(rf"^Dear{SP}((?:{NAME_WORD}[ \t]*){{1,5}}),?[ \t]*$", text, re.M):
        if not GENERIC_GREETING.match(m.group(1)) and not re.match(TITLES, m.group(1)):
            add(*m.span(1), "NAME", "mask", "greeting")

    # A label like "NRIC:" whose number the photo reading garbled: mask it anyway, but ask.
    for m in ID_LABEL.finditer(text):
        value = m.group(2).strip()
        if value and not PATTERNS[0][1].search(value) and not PLACEHOLDER.search(value):
            add(m.start(2), m.start(2) + len(m.group(2).rstrip()), "NRIC", "uncertain", "garbled_id")

    # Address lines: the letterhead and "visit our office at" are the organisation's; others are personal.
    pos = 0
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if ADDRESS_LINE.search(line) and line.strip():
            official = _is_official(text, pos, head)
            add(pos, pos + len(line), "ADDRESS", "keep" if official else "mask", official or "address")
            # The line before a postal-code line is often the street; mask it too if short.
            if not official and i > 0 and re.search(r"\b\d{6}\b", line):
                prev = lines[i - 1]
                prev_start = pos - len(prev) - 1
                if 0 < len(prev.strip()) <= 60 and not DATE_LINE.search(prev) and prev_start >= head:
                    add(prev_start, prev_start + len(prev), "ADDRESS", "uncertain", "maybe_address")
        pos += len(line) + 1

    # Between the letterhead and "Dear ...": a short line in capitals or Title Case may be a name.
    dear = re.search(r"^Dear\b", text, re.M)
    block_end = dear.start() if dear else min(len(text), head + 400)
    pos = 0
    for line in lines:
        s = pos
        pos += len(line) + 1
        if not (head <= s < block_end):
            continue
        t = line.strip()
        if (2 <= len(t.split()) <= 5 and re.fullmatch(r"[A-Za-z'’\- ]+", t) and (t.isupper() or t.istitle())
                and not HEADING_WORDS.search(t)):
            add(s, s + len(line), "NAME", "uncertain", "maybe_name")

    # Long numbers no rule explained (not amounts, not dates): ask.
    for m in LONG_NUMBER.finditer(text):
        if not any(m.start() < f.end and f.start < m.end() for f in found):
            add(*m.span(), "NUMBER", "uncertain", "unknown_number")

    if ocr_confidence < LOW_CONFIDENCE:
        found.append(Finding(page, 0, 0, "OCR", "uncertain", "low_ocr_confidence", ""))
    return _resolve(found)


def _resolve(found: list[Finding]) -> list[Finding]:
    """Overlapping findings: keep the strongest (mask > uncertain > keep), widest first."""
    rank = {"mask": 0, "uncertain": 1, "keep": 2}
    found.sort(key=lambda f: (rank[f.action], -(f.end - f.start), f.start))
    kept: list[Finding] = []
    for f in found:
        if f.end == f.start or not any(f.start < k.end and k.start < f.end for k in kept):
            kept.append(f)
    return sorted(kept, key=lambda f: (f.start, f.end))


def preview(f: Finding) -> str:
    """A hint of what was found, without showing it in full."""
    v = f.value.strip()
    if f.type == "NAME":
        return " ".join(w[0] + "…" for w in v.split())
    if f.type in ("ADDRESS",):
        return v[:4] + "…"
    if len(v) <= 4:
        return "•" * len(v)
    return v[0] + "•" * (len(v) - 4) + v[-3:]


def apply(pages: list[dict], findings: list[Finding], unmask: set[int] = frozenset(),
          mapping: dict | None = None) -> tuple[list[dict], dict]:
    """Replace masked and uncertain findings with placeholders (unless the person unticked them).

    unmask: indexes into findings the person reviewed and said are safe to send.
    Returns (masked pages, placeholder -> original table).
    """
    mapping = dict(mapping or {})
    reverse = {(ph.strip('[]').rsplit('-', 1)[0], re.sub(r'\s+', ' ', v.strip().lower())): ph for ph, v in mapping.items()}
    counters: dict[str, int] = {}
    for ph in mapping:
        kind, n = ph.strip("[]").rsplit("-", 1)
        counters[kind] = max(counters.get(kind, 0), int(n))
    # Number placeholders in reading order, then replace from the end so offsets stay valid.
    chosen = {}
    for i, f in sorted(enumerate(findings), key=lambda x: (x[1].page, x[1].start)):
        if f.end <= f.start or f.action == "keep" or (f.action == "uncertain" and i in unmask):
            continue
        original = f.value
        key = (f.type, re.sub(r"\s+", " ", original.strip().lower()))
        ph = reverse.get(key)
        if not ph:
            counters[f.type] = counters.get(f.type, 0) + 1
            ph = f"[{f.type}-{counters[f.type]}]"
            reverse[key] = ph
            mapping[ph] = original.strip()
        chosen[i] = ph
    out = []
    for p in pages:
        text = p["text"]
        for i, f in sorted(((i, findings[i]) for i in chosen if findings[i].page == p["page"]), key=lambda x: -x[1].start):
            text = text[:f.start] + chosen[i] + text[f.end:]
        out.append({**p, "text": text})
    return out, mapping


def protect(pages: list[dict], ocr_confidence: dict | None = None) -> dict:
    """Detect personal details on every page.

    -> {"findings": [...], "needs_review": bool}
    needs_review is True when anything is uncertain: nothing may be sent until a person checks.
    """
    findings = []
    for p in pages:
        findings += detect(p["page"], p["text"], (ocr_confidence or {}).get(p["page"], 100.0))
    return {"findings": findings, "needs_review": any(f.action == "uncertain" for f in findings)}


class PrivacyHold(Exception):
    """Text still looks like it has personal details; it must not be sent."""


def guard(pages: list[dict], reviewed_safe: list[str] = ()) -> list[dict]:
    """Last check before EVERY AI request: mask anything still detectable, refuse if unsure.

    The pages given here are already masked. If a rule still finds something it is sure
    about, it is masked now. If it finds something uncertain that the person has not
    reviewed and marked safe, the request is stopped.
    """
    safe = {v.strip() for v in reviewed_safe}
    findings = protect(pages)["findings"]
    if any(f.action == "uncertain" and f.type != "OCR" and f.value.strip() not in safe for f in findings):
        raise PrivacyHold("Some details could not be confidently hidden. Please review the letter text before it is sent.")
    masked, _ = apply(pages, [f for f in findings if f.action == "mask"])
    return masked


def summary(findings: list[Finding]) -> dict:
    """Counts for the privacy report: what was hidden, kept, or needs a look."""
    out = {"mask": {}, "keep": {}, "uncertain": {}}
    for f in findings:
        out[f.action][f.type] = out[f.action].get(f.type, 0) + 1
    return out
