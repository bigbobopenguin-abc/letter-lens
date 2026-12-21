"""Evidence checks: is each claim really backed by words printed in the letter?

Every quote the AI gives is looked up in the text read from the letter. A claim is
only shown as "From the letter" if its quote is found, on the page it names (or we
correct the page). Amounts written in a claim must also appear in the letter.
"""

import html
import re
from difflib import SequenceMatcher

WORD_RE = re.compile(r"[\w$]+(?:[.,]\d+)*", re.UNICODE)
MONEY_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")
CLOSE_ENOUGH = 0.88  # photos are sometimes misread by a letter or two

VERIFIED, CLOSE, UNVERIFIED, NOT_STATED = "verified", "close", "unverified", "not_stated"


def _words(text: str) -> list[tuple[str, int, int]]:
    return [(m.group().lower(), m.start(), m.end()) for m in WORD_RE.finditer(text)]


def find_span(page_text: str, quote: str) -> tuple[int, int, float] | None:
    """Where the quote appears in the page: (start, end, similarity), or None."""
    q = [w for w, _, _ in _words(quote)]
    if len(" ".join(q)) < 4:
        return None
    words = _words(page_text)
    n = len(q)
    if n == 0 or len(words) < n:
        return None
    target = " ".join(q)
    best = None
    for i in range(len(words) - n + 1):
        window = words[i:i + n]
        if [w for w, _, _ in window] == q:
            return window[0][1], window[-1][2], 1.0
        if best is None or best[2] < 1:
            ratio = SequenceMatcher(None, target, " ".join(w for w, _, _ in window)).ratio()
            if ratio >= CLOSE_ENOUGH and (best is None or ratio > best[2]):
                best = (window[0][1], window[-1][2], ratio)
    return best


def locate(pages: list[dict], quote: str, page_hint: int | None = None) -> dict:
    """Find a quote in the letter. Tries the page the AI named first, then the others."""
    if not quote or not quote.strip():
        return {"status": NOT_STATED, "quote": "", "page": None}
    order = sorted(pages, key=lambda p: p["page"] != page_hint)
    for p in order:
        span = find_span(p["text"], quote)
        if span:
            start, end, ratio = span
            return {
                "status": VERIFIED if ratio == 1.0 else CLOSE,
                "quote": p["text"][start:end],
                "page": p["page"],
            }
    return {"status": UNVERIFIED, "quote": quote, "page": None}


def is_backed(evidence: dict) -> bool:
    return evidence["status"] in (VERIFIED, CLOSE)


def amounts_missing(claim_text: str, pages: list[dict]) -> list[str]:
    """Money amounts written in a claim that do not appear anywhere in the letter."""
    letter = " ".join(p["text"] for p in pages)
    have = {re.sub(r"[\s$,]", "", a) for a in MONEY_RE.findall(letter)}
    return [a for a in MONEY_RE.findall(claim_text) if re.sub(r"[\s$,]", "", a) not in have]


def highlight(page_text: str, quotes: list[str], focus: str = "") -> str:
    """The page as safe HTML, with every evidence quote marked and the focus quote stronger."""
    marks = []
    for q in quotes:
        span = find_span(page_text, q)
        if span:
            marks.append((span[0], span[1], q == focus))
    marks.sort()
    out, pos = [], 0
    for start, end, is_focus in marks:
        if start < pos:
            continue  # overlapping quote; keep the first
        out.append(html.escape(page_text[pos:start]))
        cls = "ll-mark focus" if is_focus else "ll-mark"
        anchor = ' id="ll-focus"' if is_focus else ""
        out.append(f'<mark class="{cls}"{anchor}>{html.escape(page_text[start:end])}</mark>')
        pos = end
    out.append(html.escape(page_text[pos:]))
    return "".join(out).replace("\n", "<br>")
