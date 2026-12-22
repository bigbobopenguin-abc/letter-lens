import re
"""Questions about a letter: personal details hidden, answers checked against the letter."""
from letterlens import ask, samples
from letterlens.i18n import tr


def test_personal_details_in_a_question_are_hidden():
    q = ask.hide_details("My NRIC is S1234567D and my number is 9123 4567, must I pay?")
    assert "S1234567D" not in q and "9123 4567" not in q
    assert "must I pay" in q


def test_answers_only_count_as_from_the_letter_when_the_quote_is_real(monkeypatch):
    r = samples.sample_result("payment", "en")
    seen = {}

    def fake_call(pages, instructions, reviewed_safe=(), **kw):
        seen.update(pages=pages, instructions=instructions, kw=kw)
        return {"answer": "Yes, pay $186.40 by 15 January 2027.", "quote": "full payment by 15 January 2027",
                "covered": True, "pages": pages}
    monkeypatch.setattr(ask, "_call", fake_call)
    out = ask.ask(r, "Do I need to pay? My NRIC is S1234567D", "en")
    assert out["covered"] and out["evidence"]["status"] == "verified"
    assert "S1234567D" not in seen["instructions"]           # the question was masked before sending
    assert seen["pages"] == r["pages"]                       # only the already-masked letter text
    assert seen["kw"]["schema"] is ask.SCHEMA

    def made_up(pages, instructions, reviewed_safe=(), **kw):
        return {"answer": "A late fee of $50.", "quote": "a late fee of $50 applies", "covered": True, "pages": pages}
    monkeypatch.setattr(ask, "_call", made_up)
    assert not ask.ask(r, "Is there a late fee?", "en")["covered"]   # quote not in the letter


def test_quick_questions_work_without_the_ai_in_every_language():
    for lang in ("en", "zh", "ms", "ta"):
        words = lambda key, **kw: tr(key, lang, **kw)
        scam = ask.quick(samples.sample_result("scam", lang), "scam", words)
        assert scam["answer"].startswith(tr("scam_high", lang)) and scam["covered"]
        todo = ask.quick(samples.sample_result("payment", lang), "todo", words)
        assert todo["answer"].startswith("1. ")
        due = ask.quick(samples.sample_result("payment", lang), "deadline", words)
        assert "186.40" in due["answer"] and due["covered"]


def test_call_to_check_shows_real_numbers_not_the_letters():
    from letterlens import official
    scam = samples.sample_result("scam", "en")
    names = [a["id"] for a in official.call_list(scam)]
    assert names[0] == "scamshield" and "iras" in names        # fake "tax bureau" -> the real IRAS
    assert official.tel("1800 356 8300") == "tel:18003568300"
    payment = samples.sample_result("payment", "en")
    assert official.call_list(payment) == []                    # a normal Town Council letter: nothing extra
    assert official.unofficial_numbers(payment) == ["6123 4567"]


def test_microphone_key_is_safe_for_any_letter_id():
    from unittest import mock
    from letterlens import ui
    with mock.patch.object(ui, "_mic") as mic, mock.patch.object(ui, "t", lambda k: k), \
         mock.patch.object(ui, "lang", lambda: "en"):
        ui.listen("mic_ab__cd")                      # letter ids are random and can contain "__"
    assert "__" not in mic.call_args.kwargs["key"]


def test_whatsapp_summary_shares_only_safe_parts():
    from letterlens import family, i18n
    for name in ("scam", "payment", "appointment"):
        for lg in ("en", "zh", "ms", "ta"):
            r = samples.sample_result(name, lg)
            msg = family.quick_message({"result": r, "done": []}, lambda k: i18n.tr(k, lg))
            assert i18n.tr("wa_ask", lg) in msg
            assert not re.search(r"\[[A-Z]+-\d+\]", msg)                  # no masking codes
            assert not re.search(r"\b[STFGM]\d{7}[A-Z]\b", msg)            # no NRIC
            assert not re.search(r"\b[3689]\d{3} ?\d{4}\b", msg)           # no phone numbers
            for d in r["details"]:
                if d["kind"] in ("reference", "account"):
                    assert d["value"] not in msg                           # no reference/account numbers
            assert (i18n.tr("wa_scam", lg) in msg) == (r["scam"]["level"] != "low")
