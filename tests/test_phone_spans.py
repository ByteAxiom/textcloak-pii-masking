#----------------------------------------------------#
# Whole phone numbers: country codes and extensions
#----------------------------------------------------#

import unittest

from textcloak.detection.detector import detect_pii
from textcloak.detection.placeholders import mask_pii_with_placeholders


def mask(text: str) -> str:
    return mask_pii_with_placeholders(text, detect_pii(text))


class PhoneSpanTests(unittest.TestCase):
    def test_country_code_and_extension_are_masked(self):
        for text in [
            "Call +1 813-555-1234 today",
            "Call 1-813-555-1234 today",
            "Call +1 (813) 555-1234 today",
            "Call 813-555-1234 ext. 204 today",
            "Call 813-555-1234 x204 today",
            "Call 813.555.1234 extension 9 today",
        ]:
            with self.subTest(text=text):
                self.assertEqual(mask(text), "Call [PHONE_NUMBER_1] today")

    def test_same_number_with_country_code_reuses_placeholder(self):
        self.assertEqual(mask("Call +1 813-555-1234 or 813-555-1234"),
                         "Call [PHONE_NUMBER_1] or [PHONE_NUMBER_1]")

    def test_international_number_with_plus(self):
        self.assertEqual(mask("UK office: +44 20 7946 0958"), "UK office: [PHONE_NUMBER_1]")

    def test_not_phones(self):
        for text in ["Call 113-555-1234", "Call 813-555-0000", "Score was +5 to 3"]:
            with self.subTest(text=text):
                self.assertNotIn("PHONE_NUMBER", [span["label"] for span in detect_pii(text)])


if __name__ == "__main__":
    unittest.main()