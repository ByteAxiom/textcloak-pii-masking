#----------------------------------------------#
# Placeholders that were already in the input
#----------------------------------------------#

import unittest

from textcloak.detection.detector import detect_pii
from textcloak.detection.placeholders import mask_pii_with_placeholders, restore_from_placeholders
from textcloak.ui.review_items import build_items, render_output


class PlaceholderCollisionTests(unittest.TestCase):
    def test_existing_placeholder_is_skipped_and_restored(self):
        text = "Keep [NAME_1] as written. Maya Torres wrote it."
        spans = detect_pii(text)
        masked = mask_pii_with_placeholders(text, spans)

        self.assertEqual(masked, "Keep [NAME_1] as written. [NAME_2] wrote it.")
        self.assertEqual(restore_from_placeholders(masked, spans), text)

    def test_web_page_uses_the_same_numbers(self):
        text = "Fill [EMAIL_ADDRESS_1] with maya@example.com"
        items, segments = build_items(text, detect_pii(text))
        self.assertEqual(render_output(items, segments), "Fill [EMAIL_ADDRESS_1] with [EMAIL_ADDRESS_2]")

    def test_normal_text_still_starts_at_one(self):
        text = "Call Maya Torres at 813-555-1234"
        self.assertEqual(mask_pii_with_placeholders(text, detect_pii(text)),
                         "Call [NAME_1] at [PHONE_NUMBER_1]")


if __name__ == "__main__":
    unittest.main()