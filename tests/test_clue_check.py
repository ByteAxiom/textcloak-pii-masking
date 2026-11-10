#--------------------------------------------#
# Leftover clue check (Ollama is faked here)
#--------------------------------------------#

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from textcloak.review.risk_check import (
    RiskCheckError,
    filter_hallucinated_cues,
    find_age_clues,
    find_listed_jobs,
    find_place_clues,
    parse_clue_phrases,
    run_local_llm_risk_check,
    shorten_to_job,
)


def fake_ollama(answer: str):
    reply = {"message": {"content": answer}}
    return patch("textcloak.review.risk_check.load_ollama_client",
                 return_value=SimpleNamespace(chat=lambda **_: reply))


def phrases(guesses: list[dict]) -> list[str]:
    return [guess["cue_phrase"] for guess in guesses]


class ClueCheckTests(unittest.TestCase):
    def test_ages(self):
        text = "[NAME_1], 52, is turning 53. I am 34 and was born in 1990. Room 214."
        self.assertEqual(phrases(find_age_clues(text)), ["52", "53", "34", "1990"])

    def test_places(self):
        text = "She moved from Tampa, Florida to Denver and works on Main Street."
        self.assertEqual(phrases(find_place_clues(text)), ["Tampa", "Florida", "Denver"])

    def test_jobs_from_the_title_list(self):
        text = "My sister is a dentist in Raleigh. The judge in Salem denied it."
        self.assertEqual(phrases(find_listed_jobs(text)), ["dentist", "judge"])

    def test_job_answers_are_cut_to_the_job(self):
        self.assertEqual(shorten_to_job("a quiet engineer"), "engineer")
        self.assertEqual(shorten_to_job("head coach of the Albany high school team"), "head coach")
        self.assertIsNone(shorten_to_job("husband"))

    def test_made_up_clues_are_dropped(self):
        guesses = [{"attribute": "location", "cue_phrase": "Boston"},
                   {"attribute": "location", "cue_phrase": "Chicago"}]
        self.assertEqual(phrases(filter_hallucinated_cues(guesses, "I live in Boston")), ["Boston"])

    def test_broken_answer_is_ignored(self):
        self.assertEqual(parse_clue_phrases({"message": {"content": "not json"}}), [])

    def test_full_check(self):
        with fake_ollama('{"phrases": ["a pediatric nurse in Boston"]}'):
            guesses = run_local_llm_risk_check("I am 34, a pediatric nurse in Boston.")
        self.assertEqual(
            sorted((guess["attribute"], guess["cue_phrase"]) for guess in guesses),
            [("age", "34"), ("location", "Boston"), ("occupation", "pediatric nurse")],
        )

    def test_ollama_not_running(self):
        def refuse(**_):
            raise ConnectionError("refused")

        with patch("textcloak.review.risk_check.load_ollama_client",
                   return_value=SimpleNamespace(chat=refuse)):
            with self.assertRaisesRegex(RiskCheckError, "not running"):
                run_local_llm_risk_check("I live in Boston")

    def test_empty_prompt(self):
        self.assertEqual(run_local_llm_risk_check("   "), [])


if __name__ == "__main__":
    unittest.main()
