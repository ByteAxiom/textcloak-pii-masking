#----------------------------------------------------------#
# PII detection with Presidio and strict local recognizers
#----------------------------------------------------------#

import os
import tempfile
from functools import lru_cache

# These must be set before Presidio is imported
# Keep Presidio's cache outside the user home folder
os.environ.setdefault("XDG_CACHE_HOME", os.path.join(tempfile.gettempdir(), "textcloak-cache"))
# Use Presidio's bundled suffix list instead of downloading one
os.environ.setdefault("TLDEXTRACT_PUBLIC_SUFFIX_LIST_URLS", "")

from presidio_analyzer import AnalyzerEngine

from ..config import PII_TYPES
from .pii_detectors.address import create_address_recognizer
from .pii_detectors.phone import create_phone_recognizer
from .pii_detectors.ssn import create_ssn_recognizer

LABELS_BY_PRESIDIO_ENTITY = {pii_type.presidio_entity: pii_type.label for pii_type in PII_TYPES}

# spaCy sometimes reads "Email Maya Torres" as one name, so these words are
# removed from the front of a name. Names like Will or Mark are not listed.
COMMAND_WORDS = {
    "email", "e-mail", "call", "text", "message", "send", "please", "tell",
    "ask", "remind", "forward", "draft", "write", "reply", "contact", "hi",
    "hello", "dear", "thanks",
}


@lru_cache(maxsize=1)
def presidio_analyzer() -> AnalyzerEngine:
    """Build the analyzer once, on first use, because loading spaCy is slow."""
    analyzer = AnalyzerEngine()

    # Use only strict local rules instead of Presidio's permissive defaults
    analyzer.registry.remove_recognizer("UsSsnRecognizer")
    analyzer.registry.remove_recognizer("PhoneRecognizer")
    analyzer.registry.add_recognizer(create_ssn_recognizer())
    analyzer.registry.add_recognizer(create_phone_recognizer())
    analyzer.registry.add_recognizer(create_address_recognizer())
    return analyzer


def detect_pii(prompt_text: str) -> list[dict]:
    """Find PII in prompt_text"""
    detection_results = presidio_analyzer().analyze(
        text=prompt_text,
        language="en",
        entities=list(LABELS_BY_PRESIDIO_ENTITY),
    )
    detected_spans_with_scores = []

    for detection_result in detection_results:
        label = LABELS_BY_PRESIDIO_ENTITY[detection_result.entity_type]
        start = detection_result.start
        if label == "NAME":
            start = skip_command_words(prompt_text, start, detection_result.end)
            if start >= detection_result.end:
                continue

        detected_spans_with_scores.append(
            {
                "label": label,
                "text": prompt_text[start:detection_result.end],
                "start": start,
                "end": detection_result.end,
                "score": detection_result.score,
            }
        )
    return remove_overlapping_spans(detected_spans_with_scores)


def skip_command_words(prompt_text: str, start: int, end: int) -> int:
    """Move start past command words like "Email" at the front of a name."""
    while start < end:
        first_word = prompt_text[start:end].split(maxsplit=1)[0]
        if first_word.casefold().strip(",:") not in COMMAND_WORDS:
            break
        start += len(first_word)
        while start < end and prompt_text[start].isspace():
            start += 1
    return start


def remove_overlapping_spans(detected_spans: list[dict]) -> list[dict]:
    """Keep the highest-confidence span when detections overlap."""
    selected_spans = []
    ordered_spans = sorted(
        detected_spans,
        key=lambda span: (-span["score"], -(span["end"] - span["start"]), span["start"]),
    )

    for pii_span in ordered_spans:
        overlaps_selected_span = any(
            pii_span["start"] < selected_span["end"]
            and pii_span["end"] > selected_span["start"]
            for selected_span in selected_spans
        )
        if not overlaps_selected_span:
            selected_spans.append(pii_span)

    return [
        {key: value for key, value in pii_span.items() if key != "score"}
        for pii_span in sorted(selected_spans, key=lambda span: span["start"])
    ]
