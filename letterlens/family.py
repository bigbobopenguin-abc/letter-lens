"""What a family helper may see: only the parts the owner ticked. Never the photo, the
full letter text or the NRIC."""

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
