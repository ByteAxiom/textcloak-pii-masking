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
from .placeholders import assign_placeholders

LABELS_BY_PRESIDIO_ENTITY = {pii_type.presidio_entity: pii_type.label for pii_type in PII_TYPES}

# Names come from the spaCy model (NER); everything else comes from pattern rules
NER_ENTITIES = ["PERSON"]
RULE_ENTITIES = [entity for entity in LABELS_BY_PRESIDIO_ENTITY if entity not in NER_ENTITIES]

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
    detected_spans = run_ner_detection(prompt_text) + run_rule_detection(prompt_text)
    return assign_placeholders(prompt_text, remove_overlapping_spans(detected_spans))


def run_ner_detection(prompt_text: str) -> list[dict]:
    """Find names with the spaCy model, without command words like "Email"."""
    name_spans = []
    for name_span in analyze_with_presidio(prompt_text, NER_ENTITIES):
        start = skip_command_words(prompt_text, name_span["start"], name_span["end"])
        if start < name_span["end"]:
            name_spans.append({**name_span, "text": prompt_text[start:name_span["end"]], "start": start})
    return name_spans


def run_rule_detection(prompt_text: str) -> list[dict]:
    """Find emails, phones, addresses, and SSNs with pattern rules."""
    return analyze_with_presidio(prompt_text, RULE_ENTITIES)


def analyze_with_presidio(prompt_text: str, presidio_entities: list[str]) -> list[dict]:
    """Run Presidio for some entity types and return plain spans with scores."""
    detection_results = presidio_analyzer().analyze(
        text=prompt_text,
        language="en",
        entities=presidio_entities,
    )
    return [
        {
            "label": LABELS_BY_PRESIDIO_ENTITY[result.entity_type],
            "text": prompt_text[result.start:result.end],
            "start": result.start,
            "end": result.end,
            "score": result.score,
        }
        for result in detection_results
    ]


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
