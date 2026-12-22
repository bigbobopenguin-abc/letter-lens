"""What a family helper may see: only the parts the owner ticked. Never the photo, the
full letter text or the NRIC."""

import re
from . import evidence

FIELDS = ["summary", "actions", "deadlines", "amounts", "contacts", "scam", "refs"]
DEFAULT_FIELDS = ["summary", "actions", "deadlines", "scam"]


def shared_view(letter: dict, fields: list[str]) -> dict:
    r = letter["result"]
    view = {"title": r["title"], "sender": r["sender"]["name"], "category": r["category"], "lang": r["lang"],
            "source": r["source"]}
    if "summary" in fields:
        view["summary"] = [r["explain"][k]["text"] for k in ("about", "meaning") if r["explain"][k]["tag"] != "not_stated"]
    if "actions" in fields:
        view["actions"] = [{"title": s["title"], "done": i in letter["done"],
                            "deadline": s["deadline"] if "deadlines" in fields else None}
                           for i, s in enumerate(r["steps"])]
    if "deadlines" in fields:
        view["deadlines"] = [{"title": s["title"], "date": s["deadline"]["date"]}
                             for s in r["steps"] if s["deadline"]["status"] == "confirmed"]
    if "amounts" in fields:
        view["amounts"] = [{"label": d["label"], "value": d["value"]} for d in r["details"]
                           if d["kind"] == "amount" and evidence.is_backed(d["evidence"])]
    if "refs" in fields:
        view["refs"] = [{"label": d["label"], "value": d["value"]} for d in r["details"]
                        if d["kind"] in ("reference", "account") and evidence.is_backed(d["evidence"])]
    if "contacts" in fields:
        view["contacts"] = [c["value"] for c in r["contacts"] if evidence.is_backed(c["evidence"])]
    if "scam" in fields:
        view["scam"] = r["scam"]["level"]
    return view


def whatsapp_text(view: dict, link: str = "") -> str:
    lines = [f"🔍 Letter Lens: {view['title']} ({view['sender']})"]
    lines += view.get("summary", [])
    for a in view.get("actions", []):
        due = f" — {a['deadline']['words']}" if a.get("deadline") and a["deadline"]["status"] == "confirmed" else ""
        lines.append(f"{'✅' if a['done'] else '⬜'} {a['title']}{due}")
    for a in view.get("amounts", []):
        lines.append(f"💲 {a['label']}: {a['value']}")
    if link:
        lines += ["", link]
    return "\n".join(lines)


def quick_message(letter: dict, words, fmt_date=lambda iso: iso) -> str:
    """The text for "Send to family on WhatsApp" on the Explanation page.

    Only the safe parts (summary, what to do, deadlines, scam warning) - never reference or account
    numbers, contacts, the photo or the full letter. Any personal detail left in the wording is hidden
    again before it leaves, as a second lock, and shown as "(in the letter)" instead of a code."""
    from letterlens import ask                      # late import: ask imports analysis
    view = shared_view(letter, DEFAULT_FIELDS)
    lines = [words("wa_ask")]
    if view.get("scam", "low") != "low":
        lines.append(words("wa_scam"))
    lines += ["", f"🔍 {view['title']} ({view['sender']})"] + view.get("summary", [])
    for a in view.get("actions", []):
        line = f"{'✅' if a['done'] else '⬜'} {a['title']}"
        d = a.get("deadline") or {}
        if d.get("status") == "confirmed" and d.get("date"):
            y, _, day = d["date"].split("-")
            if not (y in a["title"] and str(int(day)) in a["title"]):   # date not already in the step
                line += f" — 📅 {fmt_date(d['date'])}"
        lines.append(line)
    lines += ["", "— Letter Lens"]
    text = ask.hide_details("\n".join(lines))
    return re.sub(r"\[[A-Z]+(?:-\d+)?\]", words("wa_hidden"), text)
