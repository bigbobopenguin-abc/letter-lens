"""Deadlines: only trusted when the date is printed clearly in the letter."""

import calendar
import re
from datetime import date, timedelta

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
MONTHS["sept"] = 9


def parse_words(words: str) -> date | None:
    """Read a printed date such as '15 January 2027', '15 Jan 2027', '15/01/2027' or '2027-01-15'.

    Numeric dates are read the Singapore way: day first.
    """
    s = words.strip().lower().replace(",", " ")
    tries = [
        (r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)\.?\s+(\d{4})\b", lambda m: (m[3], m[2], m[1])),
        (r"\b([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?\s+(\d{4})\b", lambda m: (m[3], m[1], m[2])),
        (r"\b(\d{4})-(\d{2})-(\d{2})\b", lambda m: (m[1], m[2], m[3])),
        (r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", lambda m: (m[3], m[2], m[1])),
    ]
    for pattern, pick in tries:
        m = re.search(pattern, s)
        if not m:
            continue
        y, mo, d = pick(m)
        month = MONTHS.get(mo) if not mo.isdigit() else int(mo)
        try:
            return date(int(y), month, int(d)) if month else None
        except (TypeError, ValueError):
            return None
    return None


def check(words: str, iso: str, words_in_letter: bool) -> dict:
    """A deadline is 'confirmed' only if its words are in the letter and read as one clear date."""
    if not words.strip():
        return {"status": "none", "date": None, "words": ""}
    parsed = parse_words(words)
    try:
        claimed = date.fromisoformat(iso.strip()) if iso.strip() else None
    except ValueError:
        claimed = None
    if words_in_letter and parsed and (claimed is None or claimed == parsed):
        return {"status": "confirmed", "date": parsed.isoformat(), "words": words}
    return {"status": "unclear", "date": None, "words": words}


def days_left(day: str, today: date | None = None) -> int:
    return (date.fromisoformat(day) - (today or date.today())).days


def make_ics(events: list[tuple[str, str, str]], remind_days: int = 3) -> str:
    """A calendar file the phone can open. events: (uid, title, iso date)."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Letter Lens//EN"]
    for uid, title, day in events:
        d = day.replace("-", "")
        title = re.sub(r"[\r\n,;]", " ", title)[:70]
        lines += [
            "BEGIN:VEVENT", f"UID:{uid}@letterlens", f"DTSTAMP:{d}T000000Z",
            f"DTSTART;VALUE=DATE:{d}", f"SUMMARY:{title}",
            "BEGIN:VALARM", f"TRIGGER:-P{remind_days}D", "ACTION:DISPLAY",
            "DESCRIPTION:Letter Lens reminder", "END:VALARM", "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def month_grid(year: int, month: int) -> list[list[date | None]]:
    """Weeks of the month (Monday first); days outside the month are None."""
    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
    return [[d if d.month == month else None for d in w] for w in weeks]


def week_of(day: date) -> tuple[date, date]:
    start = day - timedelta(days=day.weekday())
    return start, start + timedelta(days=6)
