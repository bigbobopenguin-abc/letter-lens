"""Exercise the local UI against the v2 workflow, without an API key or user database."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from letterlens import config, storage, ui


class LetterFlow(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for override in (patch.object(config, "DATA_DIR", Path(folder.name)),
                         patch.object(config, "ai_enabled", return_value=False)):
            override.start()
            self.addCleanup(override.stop)
        self.app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20)
        self.app.session_state["profile_loaded"] = True
        self.app.run()
        self.assertFalse(self.app.session_state["started"])
        self.app.text_input(key="name_field").set_value("Sam").run()
        self.press("begin")
        self.press("ob_next_2")
        self.press("ob_next_3")
        self.press("ob_done")
        self.assertEqual(self.app.session_state["display_name"], "Sam")

    def press(self, key):
        self.app.button(key=key).click().run()
        self.assertFalse(self.app.exception)

    def open_settings(self):
        self.app.switch_page("views/settings.py").run()
        self.assertFalse(self.app.exception)

    def test_logout(self):
        self.press("demo")
        previous = self.app.session_state["space"]
        self.open_settings()
        self.press("logout")
        self.assertFalse(self.app.session_state["started"])
        self.assertNotEqual(previous, self.app.session_state["space"])
        self.assertNotIn("letter", self.app.session_state)
        self.assertEqual(self.app.text_input[0].value, "")

    def test_personal_settings(self):
        self.open_settings()
        self.app.text_input(key="settings_name").set_value("Maya").run()
        self.app.toggle(key="settings_motion").set_value(True).run()
        self.assertEqual(self.app.session_state["display_name"], "Maya")
        self.assertTrue(self.app.session_state["reduced"])
        self.assertTrue(self.app.session_state["started"])

    def test_languages_and_scale(self):
        self.open_settings()
        self.app.radio(key="size_pick").set_value("Extra large").run()
        for code, label in ui.LANG_LABELS.items():
            self.app.radio(key="lang_settings").set_value(label).run()
            self.assertFalse(self.app.exception)
            saved = storage.get_settings(self.app.session_state["space"])
            self.assertEqual(saved["lang"], code)
            self.assertEqual(saved["size"], "xl")
            self.assertEqual(self.app.session_state["settings"]["lang"], code)

    def test_sample_and_plan(self):
        self.press("demo")
        s = self.app.session_state
        letter = storage.get_letter(s["space"], s["letter"])
        self.assertEqual(letter["result"]["sample"], "payment")
        self.assertTrue(letter["result"]["privacy"]["photo_deleted"])
        self.press("to_plan")
        self.assertTrue(self.app.checkbox)

    def test_letters_follow_the_language(self):
        self.press("demo")
        s = self.app.session_state
        storage.set_done(s["space"], s["letter"], [0])
        self.open_settings()
        self.app.radio(key="lang_settings").set_value(ui.LANG_LABELS["zh"]).run()
        self.app.switch_page("views/dashboard.py").run()
        self.assertFalse(self.app.exception)
        letter = storage.get_letter(s["space"], s["letter"])
        self.assertEqual(letter["result"]["lang"], "zh")
        self.assertIn("en", letter["result"]["versions"])
        self.assertEqual(letter["done"], [0])          # ticked steps survive the switch
        self.open_settings()
        self.app.radio(key="lang_settings").set_value(ui.LANG_LABELS["en"]).run()
        self.app.switch_page("views/dashboard.py").run()
        letter = storage.get_letter(s["space"], s["letter"])
        self.assertEqual(letter["result"]["lang"], "en")
        self.assertIn("zh", letter["result"]["versions"])

    def test_uploaded_letter_follows_the_language(self):
        """An uploaded (not sample) letter explained in English, then the app switched to Chinese."""
        from letterlens import analysis, i18n, samples
        self.assertIn("English", i18n.tr("a_lang_changed", "zh", lang="English"))   # used to raise TypeError
        space = self.app.session_state["space"]
        def explained(lang):
            r = samples.sample_result("scam", lang)
            r["source"] = "upload"
            r.pop("sample", None)
            return r
        letter = storage.save_letter(space, explained("en"))
        calls = []
        def fake_analyse(pages, lang, reviewed=()):
            calls.append(lang)
            return explained(lang)
        with patch.object(ui, "ai_ready", return_value=True), patch.object(analysis, "analyse", fake_analyse):
            self.open_settings()
            self.app.radio(key="lang_settings").set_value(ui.LANG_LABELS["zh"]).run()
            self.app.switch_page("views/dashboard.py").run()
            self.assertFalse(self.app.exception)
            self.assertEqual(storage.get_letter(space, letter)["result"]["lang"], "zh")
            self.app.session_state["letter"] = letter
            self.app.switch_page("views/analysis.py").run()
            self.assertFalse(self.app.exception)
        self.assertEqual(calls, ["zh"])          # explained again once, not on every visit

    def test_todo_page_translates_an_uploaded_letter(self):
        from letterlens import analysis, samples
        space = self.app.session_state["space"]
        def explained(lang):
            r = samples.sample_result("scam", lang); r["source"] = "upload"; r.pop("sample", None)
            return r
        letter = storage.save_letter(space, explained("en"))
        with patch.object(ui, "ai_ready", return_value=True), \
             patch.object(analysis, "analyse", lambda pages, lang, reviewed=(): explained(lang)):
            self.open_settings()
            self.app.radio(key="lang_settings").set_value(ui.LANG_LABELS["zh"]).run()
            self.app.session_state["letter"] = letter
            self.app.switch_page("views/plan.py").run()     # straight to To-do, not via Home
            self.assertFalse(self.app.exception)
        self.assertEqual(storage.get_letter(space, letter)["result"]["lang"], "zh")

    def test_failed_translation_waits_for_a_tap(self):
        from letterlens import analysis, samples
        space = self.app.session_state["space"]
        r = samples.sample_result("scam", "en"); r["source"] = "upload"; r.pop("sample", None)
        letter = storage.save_letter(space, r)
        calls = []
        def failing(pages, lang, reviewed=()):
            calls.append(lang)
            raise analysis.AnalysisError("Try again later.")
        with patch.object(ui, "ai_ready", return_value=True), patch.object(analysis, "analyse", failing):
            self.open_settings()
            self.app.radio(key="lang_settings").set_value(ui.LANG_LABELS["zh"]).run()
            self.app.switch_page("views/dashboard.py").run()
            self.app.switch_page("views/dashboard.py").run()
            self.assertFalse(self.app.exception)
            self.app.session_state["letter"] = letter
            self.app.switch_page("views/analysis.py").run()
            self.assertFalse(self.app.exception)
            self.assertEqual(calls, ["zh"])      # not retried on every visit after a failure
            self.assertIn("Try again later.", [e.value for e in self.app.error])

    def test_home_letter_navigation(self):
        space = self.app.session_state["space"]
        self.assertIsNone(storage.navigation_letter(space, None))
        first = storage.save_letter(space, {})
        latest = storage.save_letter(space, {})
        other = storage.ensure_space(None)
        foreign = storage.save_letter(other, {})
        self.assertEqual(storage.navigation_letter(space, None), latest)
        self.assertEqual(storage.navigation_letter(space, first), first)
        self.assertEqual(storage.navigation_letter(space, foreign), latest)
        storage.delete_letter(space, latest)
        self.assertEqual(storage.navigation_letter(space, latest), first)

    def test_windows_date(self):
        with patch.object(ui, "lang", return_value="en"):
            self.assertEqual(ui.fmt_date("2027-01-08"), date(2027, 1, 8).strftime("8 %b %Y"))
