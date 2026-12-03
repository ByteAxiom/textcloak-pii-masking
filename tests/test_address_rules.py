#-----------------------------------------------#
# Addresses with units, PO boxes, and city-ZIP
#-----------------------------------------------#

import unittest

from textcloak.detection.detector import detect_pii
from textcloak.detection.placeholders import mask_pii_with_placeholders


def mask(text: str) -> str:
    return mask_pii_with_placeholders(text, detect_pii(text))


class AddressTests(unittest.TestCase):
    def test_whole_address_is_masked(self):
        for text in [
            "Ship to 123 Main St, Apt 4B, Tampa, FL 33620",
            "Ship to 123 Main St Apt 4B, Tampa, FL 33620",
            "Ship to 4202 E Fowler Ave, Suite 200, Tampa, FL 33620-1234",
            "Ship to PO Box 1234, Tampa, FL 33601",
            "Ship to P.O. Box 77",
            "Ship to 123 Main, Tampa FL 33620",
        ]:
            with self.subTest(text=text):
                self.assertEqual(mask(text), "Ship to [ADDRESS_1]")

    def test_city_state_zip_alone(self):
        self.assertEqual(mask("I moved to Tampa, FL 33620 last year"), "I moved to [ADDRESS_1] last year")

    def test_po_box_is_not_a_name(self):
        self.assertEqual(mask("Write to Maya Torres at PO Box 1234, Tampa, FL 33601"),
                         "Write to [NAME_1] at [ADDRESS_1]")

    def test_not_addresses(self):
        for text in ["I walked 5 miles today", "Box 12 is in the closet", "Tampa is warm"]:
            with self.subTest(text=text):
                self.assertNotIn("ADDRESS", [span["label"] for span in detect_pii(text)])


if __name__ == "__main__":
    unittest.main()