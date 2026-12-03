#----------------------------------------#
# Family, health, and school clue finders
#----------------------------------------#

import unittest

from textcloak.review.risk_check import find_education_clues, find_family_clues, find_health_clues


def phrases(guesses: list[dict]) -> list[str]:
    return [guess["cue_phrase"] for guess in guesses]


class NewClueTests(unittest.TestCase):
    def test_family(self):
        self.assertEqual(phrases(find_family_clues("My wife and our twin daughters came")),
                         ["wife", "twin daughters"])
        self.assertIn("lives alone", phrases(find_family_clues("[NAME_1] lives alone now")))

    def test_health(self):
        found = phrases(find_health_clues("I am 7 months pregnant and have type 1 diabetes"))
        self.assertIn("7 months pregnant", found)
        self.assertIn("type 1 diabetes", found)
        self.assertEqual(phrases(find_health_clues("Teaching aids are in room 4")), [])

    def test_education(self):
        self.assertIn("Plant High School", phrases(find_education_clues("My son goes to Plant High School")))
        self.assertIn("aerospace engineering",
                      phrases(find_education_clues("I am majoring in aerospace engineering.")))

    def test_plain_request_has_no_new_clues(self):
        text = "Write a Python function that sorts a list of numbers."
        self.assertEqual(find_family_clues(text) + find_health_clues(text) + find_education_clues(text), [])


if __name__ == "__main__":
    unittest.main()