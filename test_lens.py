"""Offline tests for Letter Lens safety checks. No API key needed.

Run with:  python3 test_lens.py
"""
from datetime import date
from pathlib import Path

import lens

LETTER = """Mr Tan Ah Kow NRIC: S1234567D
Please make full payment by 15 January 2027 to avoid further action.
amounting to $186.40. Contact us at 6123 4567. Visit www.example-tc.gov.sg"""


def fake_result(**over):
    r = {
        "letter_text": LETTER, "readable": True, "from_who": "Sample Town Council",
        "what_it_is": "Reminder", "simple_explanation": "You owe $186.40. NRIC S1234567D.",
        "action_needed": True,
        "actions": [
            {"what_to_do": "Pay", "deadline_iso": "2027-01-15", "deadline_words": "15 January 2027",
             "amount": "$186.40", "source_quote": "make full payment by 15 January 2027"},
            {"what_to_do": "Pay a fine", "deadline_iso": "2027-01-01", "deadline_words": "1 Jan",
             "amount": "$500", "source_quote": "pay a fine of $500"},
        ],
        "key_facts": [{"label": "Amount", "value": "$186.40", "source_quote": "$186.40"}],
        "contacts": [{"kind": "phone", "value": "6123 4567", "source_quote": "6123 4567"}],
        "phone_help": [], "unclear_parts": [],
        "scam_check": {"risk": "low", "warning_signs": [], "advice": "Looks normal."},
    }
    r.update(over)
    return r


def test_nric_is_masked():
    assert lens.mask_nric("NRIC: S1234567D") == "NRIC: S****567D"
    assert lens.mask_nric("fin t9876543z") == "fin t****543z"


def test_receipts():
    assert lens.has_receipt("make full payment by 15 January 2027", LETTER)
    assert not lens.has_receipt("pay a fine of $500", LETTER)


def test_invented_action_removed_and_nric_masked_everywhere():
    r = lens._apply_checks(fake_result())
    assert [a["what_to_do"] for a in r["actions"]] == ["Pay"]
    assert r["removed_no_receipt"][0]["what_to_do"] == "Pay a fine"
    assert r["actions"][0]["deadline_date"] == date(2027, 1, 15)
    assert "S1234567D" not in str(r) and "S****567D" in r["simple_explanation"]


def test_non_gov_link_raises_risk():
    text = LETTER + "\nVerify here: www.sg-tax-refund.xyz/verify or email help@gmail.com"
    assert lens.link_warnings(text) == ["sg-tax-refund.xyz", "gmail.com"]
    r = lens._apply_checks(fake_result(letter_text=text))
    assert r["scam_check"]["risk"] == "medium"


def test_gov_links_and_normal_words_not_flagged():
    assert lens.link_warnings("Visit https://www.iras.gov.sg or Mr.Tan e.g. $1.50") == []


def test_deadline_not_trusted_without_receipt():
    r = fake_result()
    r["actions"][0]["deadline_words"] = "20 January 2027"  # not in the letter
    out = lens._apply_checks(r)
    assert out["actions"][0]["deadline_date"] is None


def test_calendar_file():
    ics = lens.make_ics("Pay S&CC", date(2027, 1, 15))
    assert "DTSTART;VALUE=DATE:20270115" in ics and "TRIGGER:-P3D" in ics


def test_prepare_image_shrinks_large_photo():
    raw = (Path(__file__).parent / "samples" / "sample_letter.png").read_bytes()
    data, media = lens.prepare_image(raw)
    assert media == "image/jpeg" and len(data) > 1000


def test_bad_photo_gives_friendly_error():
    try:
        lens.prepare_image(b"not an image")
    except lens.LensError:
        return
    raise AssertionError("expected LensError")


class _FakeMessages:
    def __init__(self):
        self.calls = []

    def create(self, **kwargs):
        import json, types
        self.calls.append(kwargs)
        body = json.dumps(fake_result())
        return types.SimpleNamespace(
            stop_reason="end_turn", model=kwargs["model"],
            content=[types.SimpleNamespace(type="text", text=body)],
        )


def _with_fake_client(model):
    import types
    fake = _FakeMessages()
    lens._client = types.SimpleNamespace(beta=types.SimpleNamespace(messages=fake))
    old = lens.MODEL
    lens.MODEL = model
    try:
        result = lens._ask([{"type": "text", "text": "hi"}])
    finally:
        lens.MODEL, lens._client = old, None
    return fake.calls[0], result


def test_default_is_sonnet_at_medium_effort_with_fallback():
    assert lens.MODEL == "claude-sonnet-5-5" and lens.EFFORT == "medium"
    call, result = _with_fake_client("claude-sonnet-5-5")
    assert call["output_config"]["effort"] == "medium"
    assert call["fallbacks"] == "default"
    assert result["model_used"] == "claude-sonnet-5-5"


def test_haiku_sends_no_fallback():
    call, _ = _with_fake_client("claude-haiku-5-5")
    assert "fallbacks" not in call and "betas" not in call


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("passed", name)
