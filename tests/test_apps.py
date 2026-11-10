#--------------------------------#
# Terminal commands and web page
#--------------------------------#

import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from textcloak.cli.commands import format_saved_values, is_unknown_command
from textcloak.cli.modes import mode_from_value
from textcloak.detection.detector import detect_pii
from textcloak.ui.review_items import add_review_clues, build_items, render_output

RUN_UI = str(Path(__file__).parent.parent / "run_ui.py")


class TerminalTests(unittest.TestCase):
    def test_commands(self):
        self.assertFalse(is_unknown_command("/restore"))
        self.assertTrue(is_unknown_command("/nope"))
        self.assertFalse(is_unknown_command("just text"))

    def test_modes(self):
        self.assertEqual(mode_from_value("2"), "strict")
        self.assertEqual(mode_from_value("Dev"), "dev")
        self.assertIsNone(mode_from_value("fast"))

    def test_saved_values(self):
        spans = detect_pii("Call 813-555-1234")
        self.assertIn("[PHONE_NUMBER_1] = 813-555-1234", format_saved_values(spans, "phones"))


class WebPageTests(unittest.TestCase):
    def test_mask_or_keep_a_clue(self):
        prompt = "Maya Torres lives in Boston."
        items, segments = build_items(prompt, detect_pii(prompt))
        segments = add_review_clues(items, segments, [{"attribute": "location", "cue_phrase": "Boston"}])
        self.assertEqual(render_output(items, segments), "[NAME_1] lives in [LOCATION_1].")

        items[-1]["masked"] = False
        self.assertEqual(render_output(items, segments), "[NAME_1] lives in Boston.")

    def test_page_masks_text(self):
        with patch("textcloak.ui.streamlit_app.local_ollama_status", return_value=(False, "not running")):
            page = AppTest.from_file(RUN_UI, default_timeout=60).run()
            page.text_area[0].set_value("Call Maya Torres at 813-555-1234").run()
            page.button[2].click().run()

        self.assertEqual(page.text_area[1].value, "Call [NAME_1] at [PHONE_NUMBER_1]")


if __name__ == "__main__":
    unittest.main()
