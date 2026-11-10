#-------------------------#
# Finding PII in a prompt
#-------------------------#

import unittest

from textcloak.detection.detector import detect_pii


def found(text: str) -> list[tuple[str, str]]:
    return [(span["label"], span["text"]) for span in detect_pii(text)]


class DetectionTests(unittest.TestCase):
    def test_ssn(self):
        self.assertEqual(found("SSN 123-45-6789"), [("SSN", "123-45-6789")])
        self.assertEqual(found("SSN 123456789"), [("SSN", "123456789")])

    def test_fake_ssns_are_left_alone(self):
        for fake in ["000-12-3456", "666-12-3456", "900-11-2222", "123-00-4567", "123-45-0000"]:
            with self.subTest(fake=fake):
                self.assertEqual(found(f"Code {fake}"), [])

    def test_phone(self):
        for phone in ["813-555-1234", "(813) 555-1234", "813.555.1234", "8135551234"]:
            with self.subTest(phone=phone):
                self.assertEqual(found(f"Call {phone} today"), [("PHONE_NUMBER", phone)])

    def test_not_a_phone(self):
        self.assertEqual(found("Numbers 123-456-7890 and 813-055-1234"), [])

    def test_address(self):
        address = "42 W Oak St Apt 7B, Albany, NY 12207"
        self.assertEqual(found(f"I live at {address}."), [("ADDRESS", address)])

    def test_name_and_email(self):
        self.assertEqual(
            found("Maya Torres wrote from maya@example.com"),
            [("NAME", "Maya Torres"), ("EMAIL_ADDRESS", "maya@example.com")],
        )

    def test_command_word_is_not_part_of_the_name(self):
        self.assertIn(("NAME", "Maya Torres"), found("Email Maya Torres at maya@example.com"))

    def test_plain_text_has_no_pii(self):
        self.assertEqual(found("Order 4521, version 3.12.1, meeting moved to May 5."), [])
        self.assertEqual(found(""), [])


if __name__ == "__main__":
    unittest.main()
