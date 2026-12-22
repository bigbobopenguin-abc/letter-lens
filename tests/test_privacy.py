"""The privacy pipeline: what is hidden, kept, or held for review, and the guard before every AI call."""

import json
import types

import pytest

from letterlens import analysis, pii, samples
from letterlens.sample_letters import text


def masked(t):
    pages = [{"page": 1, "text": t}]
    check = pii.protect(pages)
    return pii.apply(pages, check["findings"])[0][0]["text"], check


def test_sample_letter_personal_details_hidden_official_kept():
    out, check = masked(text("payment"))
    for secret in ["Tan Ah Kow", "S1234567D", "456 Sample Street", "560456", "4567-0812-3"]:
        assert secret not in out
    # the organisation's own address and phone stay, so people can verify the letter
    assert "Blk 123 Sample Avenue 4" in out and "6123 4567" in out
    assert "$186.40" in out and "15 January 2027" in out
    assert not check["needs_review"]


def test_personal_phone_and_email_hidden_but_contact_us_number_kept():
    t = "12 December 2026\nDear Sir,\nPlease contact us at 6123 4567.\nMobile: 9123 4567 Email: tan.ah@gmail.com"
    out, _ = masked(t)
    assert "6123 4567" in out and "9123 4567" not in out and "tan.ah@gmail.com" not in out


def test_names_do_not_swallow_next_line_and_financial_is_not_FIN():
    out, check = masked("12 Dec 2026\nMr Tan Ah Kow\nNRIC: S1234567D\nIf you are facing financial difficulties, call us.")
    assert "Mr [NAME-1]\nNRIC: [NRIC-1]" in out
    assert "financial difficulties" in out


def test_uncertain_items_force_review_and_stay_hidden_by_default():
    t = "SAMPLE CPF BOARD\n3 December 2026\nLIM BEE HWA\nNRIC: S12E4S67D\nANNUAL STATEMENT\nDear Member,"
    out, check = masked(t)
    assert check["needs_review"]
    kinds = {(f.type, f.value) for f in check["findings"] if f.action == "uncertain"}
    assert ("NAME", "LIM BEE HWA") in kinds and ("NRIC", "S12E4S67D") in kinds
    assert "LIM BEE HWA" not in out and "S12E4S67D" not in out
    assert "ANNUAL STATEMENT" in out  # headings are not names


def test_guard_blocks_unreviewed_uncertain_text_and_allows_reviewed():
    pages = [{"page": 1, "text": "SAMPLE BOARD\n3 December 2026\nLIM BEE HWA\nDear Member,"}]
    with pytest.raises(pii.PrivacyHold):
        pii.guard(pages)
    assert pii.guard(pages, reviewed_safe=["LIM BEE HWA"])[0]["text"] == pages[0]["text"]


def test_guard_masks_anything_still_detectable():
    out = pii.guard([{"page": 1, "text": "12 Dec 2026\nNRIC: S1234567D\nDear Sir,"}])
    assert "S1234567D" not in out[0]["text"]


def test_same_value_gets_same_placeholder_in_reading_order():
    out, _ = masked("12 Dec 2026\nDear Mdm Siti Aminah,\nMdm Siti Aminah please come.")
    assert out.count("[NAME-1]") == 2


class FakeClient:
    def __init__(self):
        self.sent = []
        self.beta = types.SimpleNamespace(messages=self)

    def create(self, **kw):
        self.sent.append(kw)
        raw = samples._payment(samples.PAYMENT["en"])
        return types.SimpleNamespace(stop_reason="end_turn", model="claude-sonnet-5-5",
                                     content=[types.SimpleNamespace(type="text", text=json.dumps(raw))])


def test_every_ai_request_gets_only_masked_text(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(analysis, "_client_", lambda: fake)
    pages = [{"page": 1, "text": text("payment")}]  # NOT masked: the guard inside _call must still hide it
    result = analysis.analyse(pages, "en")
    blocks = fake.sent[0]["messages"][0]["content"]
    assert all(b["type"] == "text" for b in blocks)  # no image ever
    sent = "".join(b["text"] for b in blocks)
    for secret in ["Tan Ah Kow", "S1234567D", "456 Sample Street", "4567-0812-3"]:
        assert secret not in sent
    # evidence is checked against the masked text that was sent
    assert all("S1234567D" not in p["text"] for p in result["pages"])
    # "explain again" goes through the same guard
    analysis.analyse(result["pages"], "zh", result["reviewed_safe"])
    assert "Tan Ah Kow" not in "".join(b["text"] for b in fake.sent[1]["messages"][0]["content"])


def test_default_model_and_fallbacks(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(analysis, "_client_", lambda: fake)
    analysis.analyse(samples.masked_pages("payment"), "en")
    kw = fake.sent[0]
    assert kw["model"] == "claude-sonnet-5-5" and kw["output_config"]["effort"] == "medium"
    assert kw["fallbacks"] == "default"
    monkeypatch.setattr(analysis, "MODEL", "claude-haiku-5-5")
    analysis.analyse(samples.masked_pages("payment"), "en")
    assert "fallbacks" not in fake.sent[1]


# ---- found by the 24-letter test (eval/), 22 Dec 2026

def _sent(text):
    pages = [{"page": 1, "text": text}]
    return pii.guard(pii.apply(pages, pii.protect(pages)["findings"])[0])[0]["text"]


def test_toll_free_hotline_is_kept_whole():
    out = _sent("Dear Sir,\nFor enquiries, please call 1800 356 8300.\nThank you.")
    assert "1800 356 8300." in out


def test_home_address_after_greeting_is_never_letterhead():
    out = _sent("HDB REBATE\n\nDear Mdm Ong Ah Lian,\nBlk 77 Redhill Close #04-21\nSingapore 150077\n\n"
                "The offer ends on 31 December 2026.")
    assert "Redhill" not in out and "150077" not in out


def test_speak_to_us_number_is_kept():
    out = _sent("Dear Patient,\nIf you need help, please speak to our social worker at 6222 3322.")
    assert "6222 3322" in out


def test_all_24_test_letters_pass_privacy():
    from eval.run import privacy
    from eval.letters import LETTERS
    for letter in LETTERS:
        result = privacy(letter)
        assert not result["leaks"], letter["id"]
        assert len(result["kept"]) == len(letter["official"]), letter["id"]
