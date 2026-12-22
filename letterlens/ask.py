"""Questions about a letter, typed or spoken ("Do I really need to pay this?").

Privacy, same as the rest of the app:
- Speech is turned into text by the phone's own speech recognition, in the browser.
  No recording reaches our server; only the words do.
- Personal details in the question (NRIC, phone, account numbers...) are hidden before
  anything is sent. The letter itself goes as the already-masked text, and analysis._call()
  runs pii.guard() on it again.
- Questions and answers live only in this browser session. They are never saved.

Answers must come from the letter. Each answer gives a quote, and we check the quote is
really printed in the letter before showing "From the letter".

Three quick questions (scam? what to do? deadline?) are answered from the explanation we
already have, with no AI call, so they also work in demo mode and offline.
"""

from dataclasses import replace

from . import evidence, pii
from .analysis import AI_LANG, AnalysisError, _call, _obj

QUICK = ("scam", "todo", "deadline")

SYSTEM = """You are Letter Lens. An older person in Singapore is asking a question about an \
official letter. Answer like you are talking to your grandparent: kind, very simple words, \
2 to 4 short sentences.

Rules — never break these:
- Answer ONLY from what is printed in the letter. If the letter does not say, say so plainly \
and suggest who to ask (the organisation, using a phone number printed on the letter or found \
independently, or a family member). Never guess amounts, dates, phone numbers or procedures.
- Give one short quote copied character for character from the letter that supports the \
answer, or "" if the letter does not cover it.
- You explain; you do not give legal, medical or financial advice. Never tell them to pay, \
click a link or share details unless the letter itself asks, and never if it looks like a scam.
- Never ask for, or tell them to give, passwords, OTPs, PINs or bank details.
- Placeholders like [NAME-1] or [PHONE-1] stand for hidden personal details. Do not try to \
guess them; refer to them as "your name", "the phone number on the letter" and so on.
- If the question is not about this letter, gently say you can only help with this letter."""

SCHEMA = _obj({
    "answer": {"type": "string"},
    "quote": {"type": "string"},
    "covered": {"type": "boolean"},   # does the letter actually answer this?
})


def hide_details(question: str) -> str:
    """The question with personal details swapped for placeholders. In a letter, phone numbers
    and addresses near the letterhead are kept (they are the organisation's); in a question
    they are most likely the person's own, so everything found is hidden."""
    pages = [{"page": 1, "text": question}]
    findings = pii.protect(pages)["findings"]
    masked, _ = pii.apply(pages, [replace(f, action="mask") for f in findings if f.type != "OCR"])
    return masked[0]["text"]


def ask(result: dict, question: str, lang: str) -> dict:
    """-> {"question": masked question, "answer", "evidence", "covered", "source": "ai"}"""
    question = hide_details(question.strip())[:500]
    if not question:
        raise AnalysisError("Please ask a question.")
    level = result["scam"]["level"]
    note = {"high": "Our scam check rated this letter HIGH RISK. Remind them not to pay, click or share details.",
            "caution": "Our scam check found some warning signs. Remind them to check with the organisation first.",
            "low": ""}[level]
    instructions = (f"Question from the reader: «{question}»\n\n{note}\n\n"
                    f"Write the answer in {AI_LANG[lang]}. Keep the quote in the letter's own words.")
    raw = _call(result["pages"], instructions, result.get("reviewed_safe", []),
                system=SYSTEM, schema=SCHEMA, max_tokens=4000, effort="low")
    ev = evidence.locate(raw["pages"], raw.get("quote", ""))
    return {"question": question, "answer": raw["answer"].strip(), "evidence": ev,
            "covered": bool(raw.get("covered")) and evidence.is_backed(ev), "source": "ai"}


def quick(result: dict, kind: str, words) -> dict:
    """Answer a quick question from the explanation we already have. words: the app's t()."""
    if kind == "scam":
        level = result["scam"]["level"]
        answer = words(f"scam_{level}") + ". " + (
            result["scam"]["advice"] or words("scam_high_advice" if level == "high" else
                                              "scam_caution_advice" if level == "caution" else "scam_low_note"))
        quote = next((i["quote"] for i in result["scam"]["indicators"] if i.get("quote")), "")
    elif kind == "todo":
        steps = result["steps"]
        answer = " ".join(f"{i}. {s['title']}." for i, s in enumerate(steps, 1)) if steps else words("p_none")
        quote = next((s["evidence"]["quote"] for s in steps if evidence.is_backed(s["evidence"])), "")
    else:
        dated = [s for s in result["steps"] if (s.get("deadline") or {}).get("status") == "confirmed"]
        answer = " ".join(f"{s['title']}." for s in dated) if dated else words("ask_no_deadline")
        quote = next((s["evidence"]["quote"] for s in dated if evidence.is_backed(s["evidence"])), "")
    ev = evidence.locate(result["pages"], quote)
    return {"question": words("ask_q_" + kind), "answer": answer, "evidence": ev,
            "covered": evidence.is_backed(ev), "source": "quick"}
