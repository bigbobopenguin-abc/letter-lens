"""Every screen text exists in all four languages, and guides are complete."""

import re
from pathlib import Path

from letterlens import analysis, family, guides, safety
from letterlens.i18n import S

ROOT = Path(__file__).resolve().parent.parent


def test_all_used_keys_exist_with_four_languages():
    used = set()
    for f in list((ROOT / "views").glob("*.py")) + [ROOT / "app.py", ROOT / "letterlens" / "ui.py"]:
        used |= {k for k in re.findall(r'\bt\("([a-z_0-9]+)"', f.read_text(encoding="utf-8")) if not k.endswith("_")}
    used |= {f"cat_{c}" for c in analysis.CATEGORIES} | {f"ind_{k}" for k in safety.SEVERITY}
    used |= {f"whyr_{k}" for k in safety.SEVERITY} | {f"scam_{k}" for k in safety.LEVELS}
    used |= {f"fld_{k}" for k in family.FIELDS}
    assert not sorted(used - set(S))
    assert all(len(v) == 4 for v in S.values())


def test_placeholders_match_across_languages():
    for key, row in S.items():
        names = [set(re.findall(r"\{(\w+)\}", x)) for x in row]
        assert all(n == names[0] for n in names), key


def test_guides_have_all_languages():
    for g in guides.GUIDES.values():
        for s in g["steps"]:
            assert set(s["title"]) == set(s["text"]) == {"en", "zh", "ms", "ta"}


def test_envelope_mascot_is_valid_svg_for_every_state():
    """Streamlit strips inline <svg>, so the mascot ships as an image; a broken one shows as a broken icon."""
    import base64
    import xml.dom.minidom
    from letterlens import design
    for state in ("hello", "focus", "bounce", "notice", "think", "orbit", "still"):
        uri = design._envelope_uri(state)
        xml.dom.minidom.parseString(base64.b64decode(uri.split(",", 1)[1]))


def test_online_voice_falls_back_quietly_when_unavailable(monkeypatch):
    """No network or a service change must not crash the page: the player then shows its message."""
    import gtts
    from letterlens import ui

    class Broken:
        def __init__(self, *a, **k):
            raise RuntimeError("no network")
    monkeypatch.setattr(gtts, "gTTS", Broken)
    ui.online_voice.clear()
    assert ui.online_voice("வணக்கம்", "ta") == ""


def test_database_link_copy_paste_slips_are_fixed():
    from letterlens import config
    tidy = config._tidy_database_url
    assert tidy("postgresql://postgres.ab:[Pa@ss#1]@aws-0-x.pooler.supabase.com:5432/postgres") == \
        "postgresql://postgres.ab:Pa%40ss%231@aws-0-x.pooler.supabase.com:5432/postgres"
    plain = "postgresql://postgres.ab:Abc123@aws-0-x.pooler.supabase.com:5432/postgres"
    assert tidy(plain) == plain and tidy("") == ""


def test_database_problems_are_explained_without_the_password(monkeypatch):
    from letterlens import config, storage
    for url, words in (("postgresql://postgres.ab:[YOUR-PASSWORD]@aws-0-x.pooler.supabase.com:5432/postgres", "[YOUR-PASSWORD]"),
                       ("postgresql://postgres:secret99@db.ab.supabase.co:5432/postgres", "Session pooler"),
                       ("https://ab.supabase.co", "postgresql://")):
        monkeypatch.setattr(config, "DATABASE_URL", url)
        reason = storage.diagnose()
        assert words in reason and "secret99" not in reason
