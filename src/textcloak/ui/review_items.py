#-----------------------------------------------------------#
# Mask and flagged-clue items for the Streamlit review page
#-----------------------------------------------------------#

import re

from ..config import PII_TYPES_BY_LABEL
from ..detection.placeholders import build_placeholders_by_start
from ..review.risk_check import is_only_filler, trim_cue, whole_words_pattern

DETECTOR_SOURCE = "Detector"
REVIEW_SOURCE = "Review"


def kind_name(pii_label: str) -> str:
    """Return the display name for a PII label, e.g. Phone for PHONE_NUMBER."""
    pii_type = PII_TYPES_BY_LABEL.get(pii_label)
    return pii_type.name if pii_type else pii_label.title()


def new_item(kind: str, token: str, value: str, source: str) -> dict:
    """Return one masked value shown in the review panels."""
    return {
        "kind": kind,
        "token": token,
        "value": value,
        "source": source,
        "masked": True,
        "flag": "",
        "located": True,
    }


def build_items(prompt_text: str, detected_spans: list[dict]) -> tuple[list[dict], list]:
    """Split the prompt into plain text pieces and placeholder items.

    A segment is either text or an item number, so editing an item
    changes every place it appears.
    """
    items: list[dict] = []
    segments: list = []
    item_by_token: dict[str, int] = {}
    placeholders_by_start = build_placeholders_by_start(detected_spans)
    last_end = 0

    for pii_span in sorted(detected_spans, key=lambda span: span["start"]):
        token = placeholders_by_start[pii_span["start"]]
        if token not in item_by_token:
            item_by_token[token] = len(items)
            kind = kind_name(pii_span["label"])
            items.append(new_item(kind, token, pii_span["text"], DETECTOR_SOURCE))

        segments.append(prompt_text[last_end:pii_span["start"]])
        segments.append(item_by_token[token])
        last_end = pii_span["end"]

    segments.append(prompt_text[last_end:])
    return items, segments


def flag_unclear_names(
    items: list[dict],
    detected_spans: list[dict],
    ambiguous_spans: list[dict],
) -> None:
    """Mark detected names that need a closer Strict review."""
    placeholders_by_start = build_placeholders_by_start(detected_spans)
    unclear_tokens = {placeholders_by_start[span["start"]] for span in ambiguous_spans}

    for item in items:
        if item["token"] in unclear_tokens:
            item["flag"] = "Unclear name"


def add_review_clues(
    items: list[dict],
    segments: list,
    risk_guesses: list[dict],
) -> list:
    """Add local Ollama clues as maskable items and return the new segments."""
    flagged_values: list[str] = []
    for guess in risk_guesses:
        kind = guess["attribute"].strip().title()
        cue_phrase = trim_cue(guess["cue_phrase"])
        # The model can return the same words under two clue types; keep the first
        if cue_phrase.casefold() in (value.casefold() for value in flagged_values):
            continue
        flagged_values.append(cue_phrase)
        cue_pattern = whole_words_pattern(cue_phrase)
        clue_index = None
        new_segments: list = []

        # Only plain text is searched, so placeholders are never split
        for segment in segments:
            if isinstance(segment, int):
                new_segments.append(segment)
                continue

            last_end = 0
            for match in cue_pattern.finditer(segment):
                if clue_index is None:
                    clue_index = len(items)
                    clue = new_item(kind, next_token(items, kind), match.group(0), REVIEW_SOURCE)
                    clue["flag"] = kind
                    items.append(clue)
                new_segments.extend([segment[last_end:match.start()], clue_index])
                last_end = match.end()
            new_segments.append(segment[last_end:])

        segments = new_segments

        # A cue that crosses a placeholder cannot be masked on its own. Skip it
        # when it only repeats clues already flagged ("live in Florida")
        if clue_index is None and only_repeats_flagged(cue_phrase, flagged_values[:-1]):
            continue
        if clue_index is None:
            clue = new_item(kind, "", cue_phrase, REVIEW_SOURCE)
            clue["flag"] = kind
            clue["located"] = False
            items.append(clue)

    return segments


def only_repeats_flagged(cue_phrase: str, flagged_values: list[str]) -> bool:
    """Return whether the cue adds nothing beyond earlier clues and filler words."""
    remaining = cue_phrase
    for value in flagged_values:
        remaining = whole_words_pattern(value).sub(" ", remaining)
    return remaining != cue_phrase and is_only_filler(remaining)


def next_token(items: list[dict], kind: str) -> str:
    """Return the next unused placeholder for a clue type."""
    label = re.sub(r"\W+", "_", kind.upper()).strip("_") or "CLUE"
    used_tokens = {item["token"] for item in items}
    number = 1
    while f"[{label}_{number}]" in used_tokens:
        number += 1
    return f"[{label}_{number}]"


def render_output(items: list[dict], segments: list) -> str:
    """Rebuild the redacted text from the current Mask and Keep choices."""
    return "".join(
        segment if isinstance(segment, str)
        else items[segment]["token"] if items[segment]["masked"]
        else items[segment]["value"]
        for segment in segments
    )


def flagged_items(items: list[dict]) -> list[tuple[int, dict]]:
    return [(index, item) for index, item in enumerate(items) if item["flag"]]
