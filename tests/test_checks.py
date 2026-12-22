"""Evidence, deadlines, scam rules and the prepared samples."""

from datetime import date

from letterlens import deadlines, evidence, safety, samples
from letterlens.sample_letters import text

PAGES = [{"page": 1, "text": "Hello.\nPlease make full payment by 15 January 2027 to avoid further action.\nTotal $186.40"},
         {"page": 2, "text": "Call 6123 4567 for help."}]


def test_quote_found_on_right_page_even_if_ai_named_wrong_page():
    ev = evidence.locate(PAGES, "Call 6123 4567", page_hint=1)
    assert ev["status"] == evidence.VERIFIED and ev["page"] == 2


def test_quote_across_line_break_and_close_match():
    assert evidence.locate(PAGES, "Hello. Please make full payment", 1)["status"] == evidence.VERIFIED
    assert evidence.locate(PAGES, "Please make fu11 payment by 15 January 2027", 1)["status"] == evidence.CLOSE


def test_invented_quote_and_amount_are_caught():
    assert evidence.locate(PAGES, "a late fee of $50 applies", 1)["status"] == evidence.UNVERIFIED
    assert evidence.amounts_missing("Pay $50 now", PAGES) == ["$50"]
    assert evidence.amounts_missing("Pay $186.40", PAGES) == []


def test_highlight_escapes_html():
    out = evidence.highlight("<script>x</script> pay by 15 January 2027", ["pay by 15 January 2027"])
    assert "<script>" not in out and "<mark" in out


def test_deadlines_parse_and_trust():
    assert deadlines.parse_words("15 January 2027") == date(2027, 1, 15)
    assert deadlines.parse_words("15/01/2027") == date(2027, 1, 15)  # day first, Singapore style
    assert deadlines.check("15 January 2027", "2027-01-15", True)["status"] == "confirmed"
    assert deadlines.check("15 January 2027", "2027-01-16", True)["status"] == "unclear"  # AI date disagrees
    assert deadlines.check("15 January 2027", "2027-01-15", False)["status"] == "unclear"  # not in letter
    assert deadlines.check("within 14 days", "2027-01-15", True)["status"] == "unclear"
    ics = deadlines.make_ics([("a", "Pay, now", "2027-01-15")], 3)
    assert "DTSTART;VALUE=DATE:20270115" in ics and "TRIGGER:-P3D" in ics


def test_scam_rules_find_signs_with_sentences():
    found = safety.rule_findings([{"page": 1, "text": text("scam")}], "Singapore Tax & Customs Bureau")
    kinds = {f["type"] for f in found}
    assert {"otp_password", "unusual_payment", "suspicious_link", "urgency_threat", "secrecy", "sender_mismatch"} <= kinds
    assert all(f["quote"] for f in found)


def test_otp_warning_is_not_a_request():
    found = safety.rule_findings([{"page": 1, "text": "We will never ask for your OTP or password."}], "CPF Board")
    assert not any(f["type"] == "otp_password" for f in found)


def test_gov_links_are_fine():
    assert not safety.rule_findings([{"page": 1, "text": "Visit www.cpf.gov.sg to log in."}], "CPF Board")


def test_rules_raise_ai_level_never_lower():
    r = safety.assess([{"page": 1, "text": "Pay with Google Play gift cards."}], "X", {"level": "low", "indicators": [], "advice": ""})
    assert r["level"] == "high"


def test_payment_sample_catches_unsupported_late_fee_in_every_language():
    for lang in samples.SAMPLE_LANGS["payment"]:
        r = samples.sample_result("payment", lang)
        assert len(r["needs_check"]) == 1 and r["needs_check"][0]["amounts_not_in_letter"] == ["$50"]
        assert [s["tag"] for s in r["steps"]] == ["stated", "stated", "stated", "general"]
        pay = r["steps"][1]
        assert pay["deadline"]["status"] == "confirmed" and pay["guide"] == "pay_app"
        assert r["source"] == "sample"


def test_scam_sample_is_high_risk_and_has_no_letter_backed_actions():
    r = samples.sample_result("scam", "en")
    assert r["scam"]["level"] == "high"
    assert all(s["tag"] == "general" and s["guide"] == "none" for s in r["steps"])


def test_appointment_if_no_action_is_not_stated():
    r = samples.sample_result("appointment", "zh")
    assert r["explain"]["if_no_action"]["tag"] == "not_stated"


def test_official_sites_and_printed_card_labels_are_not_warnings():
    from letterlens import safety
    text = ("You can also apply online at www.chas.sg.\nCard Number: [CARD-1]\n"
            "Renew through the Parking.sg app.")
    assert safety.rule_findings([{"page": 1, "text": text}], "Ministry of Health") == []
    scam = "Please enter your card number, CVV and OTP at https://tinyurl.com/x."
    assert {f["type"] for f in safety.rule_findings([{"page": 1, "text": scam}], "")} >= {"sensitive_info", "suspicious_link"}
