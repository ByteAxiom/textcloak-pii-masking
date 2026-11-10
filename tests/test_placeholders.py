#---------------------------------------#
# Placeholders and restoring AI replies
#---------------------------------------#

import unittest

from textcloak.detection.detector import detect_pii
from textcloak.detection.placeholders import mask_pii_with_placeholders, restore_from_placeholders


def mask(text: str) -> str:
    return mask_pii_with_placeholders(text, detect_pii(text))


class PlaceholderTests(unittest.TestCase):
    def test_masking(self):
        self.assertEqual(
            mask("Call Maya Torres at 813-555-1234, SSN 123-45-6789."),
            "Call [NAME_1] at [PHONE_NUMBER_1], SSN [SSN_1].",
        )

    def test_same_value_gets_the_same_placeholder(self):
        self.assertEqual(
            mask("Call 813-555-1234 or (813) 555-1234 or 813-555-9876."),
            "Call [PHONE_NUMBER_1] or [PHONE_NUMBER_1] or [PHONE_NUMBER_2].",
        )
        self.assertEqual(mask("Maya Torres signed. Later maya torres called."),
                         "[NAME_1] signed. Later [NAME_1] called.")

    def test_restore_reply(self):
        spans = detect_pii("Maya Torres, 813-555-1234")
        self.assertEqual(restore_from_placeholders("Hi [NAME_1], I will call [PHONE_NUMBER_1].", spans),
                         "Hi Maya Torres, I will call 813-555-1234.")

    def test_restore_any_case_or_spacing(self):
        spans = detect_pii("Maya Torres, 813-555-1234")
        self.assertEqual(restore_from_placeholders("Hi [name_1] and [ NAME_1 ].", spans),
                         "Hi Maya Torres and Maya Torres.")

    def test_unknown_placeholder_stays(self):
        spans = detect_pii("Maya Torres")
        self.assertEqual(restore_from_placeholders("Hi [NAME_2].", spans), "Hi [NAME_2].")


if __name__ == "__main__":
    unittest.main()
