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

    def test_logout(self):
        self.press("demo")
        previous = self.app.session_state["space"]
        self.press("logout")
        self.assertFalse(self.app.session_state["started"])
        self.assertNotEqual(previous, self.app.session_state["space"])
        self.assertNotIn("letter", self.app.session_state)
        self.assertEqual(self.app.text_input[0].value, "")

    def test_personal_settings(self):
        self.app.text_input(key="name_field").set_value("Maya").run()
        self.app.toggle(key="reduce_motion").set_value(True).run()
        self.press("demo")
        self.assertEqual(self.app.session_state["display_name"], "Maya")
        self.assertTrue(self.app.session_state["reduced"])
        self.assertTrue(self.app.session_state["started"])

    def test_languages_and_scale(self):
        self.app.radio(key="size_0").set_value("Extra large").run()
        for label, code in ui.LANG_LABELS.items():
            self.app.radio(key="language").set_value(code).run()
            self.assertFalse(self.app.exception)
            saved = storage.get_settings(self.app.session_state["space"])
            self.assertEqual(saved["lang"], label)
            self.assertEqual(saved["size"], "xl")

    def test_sample_and_plan(self):
        self.press("demo")
        s = self.app.session_state
        letter = storage.get_letter(s["space"], s["letter"])
        self.assertEqual(letter["result"]["sample"], "payment")
        self.assertTrue(letter["result"]["privacy"]["photo_deleted"])
        self.press("to_plan")
        self.assertTrue(self.app.checkbox)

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
