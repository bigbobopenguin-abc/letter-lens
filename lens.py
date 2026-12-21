"""Letter Lens: reads a photo of a letter and explains it simply.

All the Claude calls and safety checks live here, so app.py stays simple and
this file can be tested without the web page.
"""

import base64
import io
import json
import os
import re
from datetime import date

import anthropic
from PIL import Image, ImageOps

# Change these in Streamlit secrets (or environment variables) without touching the code:
#   LETTER_LENS_MODEL  = "claude-sonnet-5-5" | "claude-opus-5-5" | "claude-haiku-5-5"
#   LETTER_LENS_EFFORT = "low" | "medium" | "high"
MODEL = os.environ.get("LETTER_LENS_MODEL", "claude-sonnet-5-5")
EFFORT = os.environ.get("LETTER_LENS_EFFORT", "medium")
# If a model declines a request for safety reasons, the API retries it on a suitable
# fallback model in the same call. Haiku models have no server-side fallback.
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_SIDE = 1568  # larger photos are shrunk; this is plenty to read a letter

LANGUAGES = {
    "English": "English",
    "中文": "Simplified Chinese",
    "Bahasa Melayu": "Malay",
    "தமிழ்": "Tamil",
}

_client = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY or an `ant auth login` profile
    return _client


class LensError(Exception):
    """Something went wrong; the message is safe to show to the user."""


SYSTEM = """You are Letter Lens. You help older people in Singapore understand letters \
they receive, especially from government agencies (CPF, IRAS, HDB, MOH, ICA, Town Councils, \
hospitals, banks), when their English is not strong.

How you write:
- Very simple words, short sentences, like explaining to your grandparent. No jargon.
- Write everything for the reader in the language you are asked for. Keep names of agencies, \
schemes and amounts as they appear (you may add a short explanation).

Rules you never break:
- Use only what is printed in the letter. Never guess a date, amount, reference number, phone \
number or website. If something is unclear or cut off in the photo, say so.
- For every action, deadline, amount and contact, copy the exact English words from the letter \
into "source_quote", character for character.
- Never repeat a full NRIC/FIN number.
- You explain letters. You do not give legal or financial advice, and you never tell the reader \
to pay, click a link, or give personal details. Tell them to check with the agency using the \
contact printed on the letter, or with family or a ServiceSG centre, when in doubt.
- Scams: look for warning signs such as threats, very short deadlines, requests for bank details, \
OTPs or passwords, payment by gift cards, crypto or transfers to personal accounts, links that \
are not on gov.sg, poor spelling, or a mismatch with how the agency normally writes. Be careful \
not to scare people about real letters."""


def _obj(properties: dict) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


_STR = {"type": "string"}

READ_SCHEMA = _obj({
    "letter_text": _STR,
    "readable": {"type": "boolean"},
    "from_who": _STR,
    "what_it_is": _STR,
    "simple_explanation": _STR,
    "action_needed": {"type": "boolean"},
    "actions": {"type": "array", "items": _obj({
        "what_to_do": _STR,
        "deadline_iso": _STR,
        "deadline_words": _STR,
        "amount": _STR,
        "source_quote": _STR,
    })},
    "key_facts": {"type": "array", "items": _obj({
        "label": _STR,
        "value": _STR,
        "source_quote": _STR,
    })},
    "contacts": {"type": "array", "items": _obj({
        "kind": {"type": "string", "enum": ["phone", "website", "email", "address", "other"]},
        "value": _STR,
        "source_quote": _STR,
    })},
    "phone_help": {"type": "array", "items": _obj({
        "task": _STR,
        "steps": {"type": "array", "items": _STR},
    })},
    "scam_check": _obj({
        "risk": {"type": "string", "enum": ["low", "medium", "high"]},
        "warning_signs": {"type": "array", "items": _STR},
        "advice": _STR,
    }),
    "unclear_parts": {"type": "array", "items": _STR},
})


# ---------------------------------------------------------------- image

def prepare_image(raw: bytes) -> tuple[str, str]:
    """Turn an uploaded photo into base64 JPEG, upright and not too large."""
    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except Exception as e:
        raise LensError("Sorry, this photo could not be opened. Please try a JPG or PNG photo.") from e
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return base64.standard_b64encode(buf.getvalue()).decode(), "image/jpeg"


# ---------------------------------------------------------------- safety checks

NRIC_RE = re.compile(r"\b([STFGM])\d{4}(\d{3}[A-Z])\b", re.IGNORECASE)


def mask_nric(text: str) -> str:
    """S1234567D -> S****567D, so the screen never shows a full NRIC."""
    return NRIC_RE.sub(lambda m: f"{m.group(1)}****{m.group(2)}", text)


def _normalise(s: str) -> str:
    s = s.lower().replace("\u2019", "'").replace("\u2018", "'")
    s = re.sub(r"[^\w\s'$.]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def has_receipt(quote: str, letter_text: str) -> bool:
    """True if the quoted words really appear in the letter's text."""
    q = _normalise(quote)
    return len(q) >= 3 and q in _normalise(letter_text)


def link_warnings(letter_text: str) -> list[str]:
    """Plain rule: list web links in the letter that are not on gov.sg."""
    tlds = r"(?:sg|com|net|org|co|io|me|ly|xyz|info|link|top|cc|biz|app|site|online)"
    links = re.findall(
        rf"(?:https?://|www\.)?((?:[a-z0-9-]+\.)+{tlds})\b", letter_text, re.I
    )
    odd = []
    for host in links:
        host = host.lower().removeprefix("www.")
        if not (host == "gov.sg" or host.endswith(".gov.sg")) and host not in odd:
            odd.append(host)
    return odd


def parse_deadline(iso: str) -> date | None:
    try:
        return date.fromisoformat(iso.strip())
    except ValueError:
        return None


def make_ics(title: str, day: date) -> str:
    """A calendar file the phone can open to add a reminder."""
    d = day.strftime("%Y%m%d")
    return (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Letter Lens//EN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:{d}-{abs(hash(title))}@letterlens\r\n"
        f"DTSTART;VALUE=DATE:{d}\r\n"
        f"SUMMARY:{title[:70]}\r\n"
        "BEGIN:VALARM\r\nTRIGGER:-P3D\r\nACTION:DISPLAY\r\nDESCRIPTION:Reminder\r\nEND:VALARM\r\n"
        "END:VEVENT\r\nEND:VCALENDAR\r\n"
    )


def _apply_checks(result: dict) -> dict:
    """Keep only claims backed by the letter's own words; mask NRICs everywhere."""
    text = result["letter_text"]
    for key in ("actions", "key_facts", "contacts"):
        kept, dropped = [], []
        for item in result[key]:
            (kept if has_receipt(item["source_quote"], text) else dropped).append(item)
        result[key] = kept
        result.setdefault("removed_no_receipt", []).extend(dropped)
    for a in result["actions"]:
        day = parse_deadline(a["deadline_iso"])
        a["deadline_date"] = day if day and has_receipt(a["deadline_words"], text) else None
    result["odd_links"] = link_warnings(text)
    if result["odd_links"] and result["scam_check"]["risk"] == "low":
        result["scam_check"]["risk"] = "medium"
    return json.loads(mask_nric(json.dumps(result, default=str)), object_hook=_restore_dates)


def _restore_dates(d: dict) -> dict:
    if isinstance(d.get("deadline_date"), str):
        d["deadline_date"] = parse_deadline(d["deadline_date"])
    return d


# ---------------------------------------------------------------- Claude

def _ask(content: list) -> dict:
    fallback = {} if MODEL.startswith("claude-haiku") else {
        "betas": [FALLBACK_BETA],
        "fallbacks": "default",
    }
    try:
        response = client().beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM,
            thinking={"type": "adaptive"},
            output_config={
                "effort": EFFORT,
                "format": {"type": "json_schema", "schema": READ_SCHEMA},
            },
            messages=[{"role": "user", "content": content}],
            **fallback,
        )
    except anthropic.AuthenticationError as e:
        raise LensError("No valid Claude API key. Set ANTHROPIC_API_KEY before starting the app.") from e
    except anthropic.RateLimitError as e:
        raise LensError("Too many requests right now. Please wait a minute and try again.") from e
    except anthropic.APIStatusError as e:
        raise LensError(f"The Claude service returned an error ({e.status_code}). Please try again.") from e
    except anthropic.APIConnectionError as e:
        raise LensError("No internet connection to the Claude service. Please check your connection.") from e

    if response.stop_reason == "refusal":
        raise LensError("This letter could not be explained. Please ask a family member to help.")
    if response.stop_reason == "max_tokens":
        raise LensError("The letter is too long to explain in one go. Try one page at a time.")
    text = next((b.text for b in response.content if b.type == "text"), None)
    if text is None:
        raise LensError("No explanation came back. Please try again.")
    result = json.loads(text)
    result["model_used"] = response.model  # the model that actually answered
    return result


def read_letter(images: list[bytes], language: str, today: date | None = None) -> dict:
    """Explain one letter (one or more page photos) in the chosen language."""
    if not images:
        raise LensError("Please add a photo of the letter first.")
    lang = LANGUAGES[language]
    today = today or date.today()
    content = []
    for i, raw in enumerate(images, 1):
        data, media_type = prepare_image(raw)
        content.append({"type": "text", "text": f"Page {i}:"})
        content.append({"type": "image", "source": {"type": "base64", "media_type": media_type, "data": data}})
    content.append({"type": "text", "text": f"""Today is {today.isoformat()}. Explain this letter.

1. letter_text: type out the letter's words exactly as printed, in the original language \
(mask any NRIC/FIN as S****123A). If the photo is not a letter or cannot be read, set readable to false.
2. from_who and what_it_is: who sent it and what kind of letter it is, in {lang}.
3. simple_explanation: 2-4 short sentences in {lang} saying what the letter means for the reader.
4. actions: each thing the reader must do, in {lang}, with the deadline as YYYY-MM-DD in \
deadline_iso (empty if none), the deadline exactly as printed in deadline_words, any amount, \
and source_quote. Empty list if nothing needs doing.
5. key_facts: up to 5 important details (reference number, amount, appointment time...).
6. contacts: only phone numbers, websites, emails or addresses printed in the letter.
7. phone_help: for actions that can be done on a phone, simple general steps in {lang} \
(e.g. which app or website named in the letter, logging in with Singpass). Keep it general; \
do not invent menu names. Empty list if not relevant.
8. scam_check: risk level, the warning signs you see (in {lang}), and one sentence of advice in {lang}.
9. unclear_parts: anything you could not read or are unsure about, in {lang}."""})
    result = _ask(content)
    if not result["readable"]:
        raise LensError("The letter could not be read clearly. Please take the photo again in good light, flat and straight.")
    return _apply_checks(result)
