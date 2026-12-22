"""Reading a letter with Claude, then checking every claim against the letter.

Privacy: Claude never sees the photo or unmasked text. Pages are read on our own server
(ocr.py), personal details are swapped for placeholders (pii.py), and pii.guard() runs
again inside _call(), so EVERY request to the AI is checked, including "explain again".

analyse()   -> asks Claude to explain the masked text (structured JSON)
finalise()  -> checks evidence, deadlines and scam signs against the masked text.
               Used for real results and for the prepared sample results alike.
"""

import json
from datetime import date, datetime

from . import deadlines, evidence, pii, safety
from .config import EFFORT, MODEL
from .guides import GUIDE_IDS
from .privacy import mask_everywhere

FALLBACK_BETA = "server-side-fallback-2026-07-01"
AI_LANG = {"en": "English", "zh": "Simplified Chinese", "ms": "Malay", "ta": "Tamil"}
CATEGORIES = ["payment", "tax", "cpf", "hdb", "healthcare", "appointment", "insurance",
              "application", "government_notice", "legal", "other"]
SECTIONS = ["about", "why", "meaning", "if_no_action"]


class AnalysisError(Exception):
    """Something went wrong; the message is safe to show."""


def _obj(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


S = {"type": "string"}
I = {"type": "integer"}
_claim = _obj({"text": S, "basis": {"type": "string", "enum": ["stated", "explained", "general", "not_stated"]},
               "quote": S, "page": I})

SCHEMA = _obj({
    "readable": {"type": "boolean"},
    "sender": _obj({"name": S, "quote": S, "page": I}),
    "category": {"type": "string", "enum": CATEGORIES},
    "title": S,
    "action_required": {"type": "boolean"},
    "explain": _obj({k: _claim for k in SECTIONS}),
    "details": {"type": "array", "items": _obj({
        "kind": {"type": "string", "enum": ["amount", "date", "reference", "account", "appointment", "other"]},
        "label": S, "value": S, "quote": S, "page": I})},
    "actions": {"type": "array", "items": _obj({
        "title": S, "explanation": S,
        "priority": {"type": "string", "enum": ["high", "medium", "low"]},
        "basis": {"type": "string", "enum": ["stated", "general"]},
        "quote": S, "page": I, "deadline_words": S, "deadline_iso": S,
        "guide": {"type": "string", "enum": GUIDE_IDS + ["none"]}})},
    "contacts": {"type": "array", "items": _obj({
        "kind": {"type": "string", "enum": ["phone", "website", "email", "address", "other"]},
        "value": S, "quote": S, "page": I})},
    "scam": _obj({
        "level": {"type": "string", "enum": safety.LEVELS},
        "indicators": {"type": "array", "items": _obj({
            "type": {"type": "string", "enum": list(safety.SEVERITY)}, "quote": S, "page": I, "why": S})},
        "advice": S}),
    "unclear": {"type": "array", "items": S},
})

SYSTEM = """You are Letter Lens. You help older people in Singapore understand official letters \
(CPF, IRAS, HDB, MOH, ICA, Town Councils, hospitals, banks, insurers) when their English is not strong.

Writing: very simple words and short sentences, like explaining to your grandparent. Write every \
explanation in the language you are asked for. Keep names of agencies, schemes and amounts as printed.

Evidence rules — never break these:
- Use only what is printed in the letter. Never invent a payment method, amount, deadline, \
consequence, phone number, website or procedure.
- Every quote must be copied character for character from your transcription in "pages", and \
"page" must be the page it is on.
- basis "stated": the letter says this; give the quote. "explained": your plain-words explanation \
of something the letter says; give the quote it explains. "general": common-sense advice the letter \
does not state (e.g. keep your receipt); quote "". "not_stated": the letter does not say; text \
should say so simply, quote "".
- Never repeat a full NRIC/FIN; write it as S****567D.
- You explain; you do not give legal or financial advice, and you never tell the reader to pay, \
click a link or give details beyond what the letter itself asks. When in doubt, tell them to \
check with the organisation using contact details printed on the letter or found independently.
- Scams: look for requests for passwords or OTPs, payment by gift cards, crypto or transfers to \
personal accounts, links not on gov.sg, threats or extreme urgency, demands for secrecy, and \
sender details that don't match. Do not scare people about normal letters."""


def _instructions(lang: str, today: date) -> str:
    lang = AI_LANG[lang]
    return f"""Today is {today.isoformat()}. Above is the text of a letter, read from a photo or PDF. \
Personal details were replaced with placeholders like [NAME-1], [ADDRESS-1], [ACCOUNT-1]. Keep \
placeholders exactly as written; never guess what they hide. The text may contain reading mistakes. \
If it is not a letter or is unreadable, set readable false.

Quotes must be copied character for character from the text above, with its page number.

Writing in {lang}:
- sender: who sent it (organisation name as printed) with the quote where the name appears.
- category, and title: a short name for this letter in {lang} (e.g. "S&CC payment reminder").
- action_required: does the letter ask the reader to do something?
- explain.about / why / meaning / if_no_action: 1-3 short sentences each. if_no_action must only \
describe consequences the letter itself states; otherwise use basis "not_stated".
- details: amounts, dates, reference/account placeholders, appointment times, with quotes.
- actions: an ordered step-by-step plan. Steps the letter asks for use basis "stated" with the \
supporting quote. You may add a few "general" steps (check the amount, keep the receipt) — never \
a new payment method or procedure. deadline_words exactly as printed, deadline_iso as YYYY-MM-DD \
(both "" if none). guide: pick a walkthrough only if the letter itself names that way of doing it \
(pay_app: a payment app such as AXS or internet banking; paynow_qr: a QR code to scan; gov_online: \
a website or online form; call_org: phone the organisation; visit_office: go in person); else "none".
- contacts: only phone numbers, websites, emails, addresses printed in the letter.
- scam: level, each warning sign with its quote and why (in {lang}), and one sentence of advice in {lang}.
- unclear: anything that looks misread or that you are unsure of, in {lang}."""


_client = None


def _client_():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic()
    return _client


def _call(pages: list[dict], instructions: str, reviewed_safe: list[str] = (), *,
          system: str = None, schema: dict = None, max_tokens: int = 16000, effort: str = None) -> dict:
    """The ONLY function that talks to the AI. It re-checks the text for personal details first.
    Used for explaining a letter and for answering a question about it (ask.py)."""
    import anthropic

    safe_pages = pii.guard(pages, reviewed_safe)  # raises PrivacyHold if anything is uncertain
    letter = "\n\n".join(f"--- Page {p['page']} ---\n{p['text']}" for p in safe_pages)
    content = [{"type": "text", "text": letter}, {"type": "text", "text": instructions}]

    extra = {} if MODEL.startswith("claude-haiku") else {"betas": [FALLBACK_BETA], "fallbacks": "default"}
    try:
        response = _client_().beta.messages.create(
            model=MODEL, max_tokens=max_tokens, system=system or SYSTEM,
            thinking={"type": "adaptive"},
            output_config={"effort": effort or EFFORT, "format": {"type": "json_schema", "schema": schema or SCHEMA}},
            messages=[{"role": "user", "content": content}], **extra,
        )
    except anthropic.AuthenticationError as e:
        raise AnalysisError("The Claude API key is not valid. Check ANTHROPIC_API_KEY in the app's secrets.") from e
    except anthropic.RateLimitError as e:
        raise AnalysisError("Too many requests right now. Please wait a minute and try again.") from e
    except anthropic.APIStatusError as e:
        raise AnalysisError(f"The AI service returned an error ({e.status_code}). Please try again.") from e
    except anthropic.APIConnectionError as e:
        raise AnalysisError("Could not reach the AI service. Please check the internet connection.") from e
    if response.stop_reason == "refusal":
        raise AnalysisError("This letter could not be explained. Please ask a family member to help.")
    if response.stop_reason == "max_tokens":
        raise AnalysisError("The letter is too long to explain in one go. Try fewer pages.")
    text = next((b.text for b in response.content if b.type == "text"), None)
    if text is None:
        raise AnalysisError("No explanation came back. Please try again.")
    raw = json.loads(text)
    raw["_model"] = response.model
    raw["pages"] = safe_pages  # evidence is checked against exactly the masked text that was sent
    return raw


def analyse(masked_pages: list[dict], lang: str, reviewed_safe: list[str] = (), today: date | None = None) -> dict:
    """Explain a letter from its masked text. Also used for "explain again in another language"."""
    pages = [{"page": i, "text": p["text"]} for i, p in enumerate(masked_pages, 1)]
    raw = _call(pages, _instructions(lang, today or date.today()), reviewed_safe)
    if not raw["readable"]:
        raise AnalysisError("This does not look like a letter, or the text could not be read. Please try a clearer photo.")
    result = finalise(raw, lang, source="ai")
    result["reviewed_safe"] = list(reviewed_safe)  # so "explain again" passes the same check
    return result


# ---------------------------------------------------------------- checking

def _number_pages(pages: list[dict]) -> list[dict]:
    return [{"page": i, "text": p.get("text", "")} for i, p in enumerate(pages, 1)]


def _claim(item: dict, pages: list[dict], text_keys=("text",)) -> dict:
    """Attach evidence and a label: stated / explained / general / not_stated / needs_check."""
    basis = item.get("basis", "stated")
    ev = evidence.locate(pages, item.get("quote", ""), item.get("page"))
    missing = [a for k in text_keys for a in evidence.amounts_missing(item.get(k, ""), pages)]
    if basis in ("stated", "explained"):
        label = basis if evidence.is_backed(ev) and not missing else "needs_check"
    elif basis == "general":
        label = "needs_check" if missing else "general"
    else:
        label = "not_stated"
    return {**item, "evidence": ev, "tag": label, "amounts_not_in_letter": missing}


def finalise(raw: dict, lang: str, source: str) -> dict:
    """Check everything against the letter. source: "ai" or "sample" (prepared in advance)."""
    pages = _number_pages(raw["pages"])
    raw = mask_everywhere(raw)

    explain = {k: _claim(raw["explain"][k], pages) for k in SECTIONS}
    details = [_claim({**d, "basis": "stated"}, pages, ("value",)) for d in raw["details"]]
    contacts = [_claim({**c, "basis": "stated"}, pages, ()) for c in raw["contacts"]]

    steps, needs_check = [], []
    for a in raw["actions"]:
        c = _claim(a, pages, ("title", "explanation"))
        words_ok = bool(a["deadline_words"]) and evidence.is_backed(evidence.locate(pages, a["deadline_words"], a.get("page")))
        # A step whose date is unclear stays a step; the date is shown as "not clear".
        c["deadline"] = deadlines.check(a["deadline_words"], a["deadline_iso"], words_ok)
        if c["tag"] == "needs_check":
            needs_check.append(c)  # never shown as a confirmed instruction
            continue
        if c["tag"] != "stated":
            c["guide"] = "none"  # walkthroughs only for steps the letter itself asks for
        if c["deadline"]["status"] == "confirmed" and deadlines.days_left(c["deadline"]["date"]) <= 7:
            c["priority"] = "high"
        steps.append(c)

    sender_ev = evidence.locate(pages, raw["sender"].get("quote") or raw["sender"]["name"], raw["sender"].get("page"))
    return {
        "version": 2,
        "source": source,  # "ai" = read from the user's upload; "sample" = prepared in advance
        "model": raw.get("_model", ""),
        "lang": lang,
        "created": datetime.now().isoformat(timespec="seconds"),
        "pages": pages,
        "sender": {**raw["sender"], "evidence": sender_ev},
        "category": raw["category"],
        "title": raw["title"],
        "action_required": raw["action_required"],
        "explain": explain,
        "details": details,
        "steps": steps,
        "needs_check": needs_check,
        "contacts": contacts,
        "scam": safety.assess(pages, raw["sender"]["name"], raw["scam"]),
        "unclear": raw["unclear"],
    }


def evidence_quotes(result: dict) -> list[str]:
    """Every verified quote in a result, for highlighting the letter."""
    items = list(result["explain"].values()) + result["details"] + result["steps"] + result["contacts"]
    return [i["evidence"]["quote"] for i in items if evidence.is_backed(i["evidence"])]
