#---------------------------------------------------#
# Numbered PII placeholder creation and restoration
#---------------------------------------------------#

import re
from collections import defaultdict

# A placeholder in an AI reply, in any case and with optional spaces inside
REPLY_PLACEHOLDER_PATTERN = re.compile(r"\[\s*([A-Za-z_]+_\d+)\s*\]")


def mask_pii_with_placeholders(prompt_text: str, detected_spans: list[dict]) -> str:
    """Replace detected PII with numbered placeholders."""
    masked_prompt = prompt_text
    placeholders_by_start = build_placeholders_by_start(detected_spans, prompt_text)

    for pii_span in sorted(detected_spans, key=lambda item: item["start"], reverse=True):
        pii_placeholder = placeholders_by_start[pii_span["start"]]
        masked_prompt = (
            masked_prompt[:pii_span["start"]]
            + pii_placeholder
            + masked_prompt[pii_span["end"]:]
        )
    return masked_prompt


def restore_from_placeholders(reply_text: str, original_pii_spans: list[dict]) -> str:
    """Restore PII values in a reply, even if the AI wrote [name_1] or [ NAME_1 ]."""
    values_by_key = {
        pii_placeholder.strip("[]").upper(): original_value
        for pii_placeholder, original_value in build_placeholder_values(original_pii_spans).items()
    }

    def original_value_or_same(match: re.Match) -> str:
        return values_by_key.get(match.group(1).upper(), match.group(0))

    return REPLY_PLACEHOLDER_PATTERN.sub(original_value_or_same, reply_text)


def build_placeholder_values(detected_spans: list[dict]) -> dict[str, str]:
    """Return one original value for every numbered placeholder."""
    placeholder_values: dict[str, str] = {}
    placeholders_by_start = build_placeholders_by_start(detected_spans)

    for pii_span in sorted(detected_spans, key=lambda item: item["start"]):
        pii_placeholder = placeholders_by_start[pii_span["start"]]
        placeholder_values.setdefault(pii_placeholder, pii_span["text"])

    return placeholder_values


def group_placeholder_values(detected_spans: list[dict]) -> dict[str, list[tuple[str, str]]]:
    """Group unique placeholders and values by PII label."""
    grouped_values: dict[str, list[tuple[str, str]]] = {}
    placeholders_by_start = build_placeholders_by_start(detected_spans)
    seen_placeholders: set[str] = set()

    for pii_span in sorted(detected_spans, key=lambda item: item["start"]):
        pii_placeholder = placeholders_by_start[pii_span["start"]]
        if pii_placeholder in seen_placeholders:
            continue

        seen_placeholders.add(pii_placeholder)
        grouped_values.setdefault(pii_span["label"], []).append(
            (pii_placeholder, pii_span["text"])
        )

    return grouped_values


def assign_placeholders(prompt_text: str, detected_spans: list[dict]) -> list[dict]:
    """Store a placeholder on each span, skipping numbers already written in the text."""
    placeholders_by_start = build_placeholders_by_start(detected_spans, prompt_text)
    return [
        {**pii_span, "placeholder": placeholders_by_start[pii_span["start"]]}
        for pii_span in detected_spans
    ]


def build_placeholders_by_start(detected_spans: list[dict], prompt_text: str = "") -> dict[int, str]:
    """Assign one numbered placeholder to each unique PII value."""
    # Spans from detect_pii already carry their placeholder
    if detected_spans and all("placeholder" in pii_span for pii_span in detected_spans):
        return {pii_span["start"]: pii_span["placeholder"] for pii_span in detected_spans}

    placeholders_by_start: dict[int, str] = {}
    placeholder_by_value: dict[tuple[str, str], str] = {}
    placeholder_counts: defaultdict[str, int] = defaultdict(int)

    for pii_span in sorted(detected_spans, key=lambda item: item["start"]):
        pii_label = pii_span["label"]
        normalized_value = normalize_pii_value(pii_label, pii_span["text"])
        placeholder_key = (pii_label, normalized_value)

        if placeholder_key not in placeholder_by_value:
            placeholder_counts[pii_label] += 1

            # Skip numbers the user already typed, such as a literal [NAME_1]
            while f"[{pii_label}_{placeholder_counts[pii_label]}]" in prompt_text:
                placeholder_counts[pii_label] += 1
                
            placeholder_by_value[placeholder_key] = (
                f"[{pii_label}_{placeholder_counts[pii_label]}]"
            )

        placeholders_by_start[pii_span["start"]] = placeholder_by_value[placeholder_key]

    return placeholders_by_start


def normalize_pii_value(pii_label: str, pii_value: str) -> str:
    """Normalize values only enough to reuse a placeholder safely."""
    if pii_label in ("SSN", "PHONE_NUMBER"):
        digits = "".join(character for character in pii_value if character.isdigit())
        
        # +1 813-555-1234 and 813-555-1234 are the same US number
        if pii_label == "PHONE_NUMBER" and len(digits) == 11 and digits.startswith("1"):
            return digits[1:]
        return digits

    return " ".join(pii_value.casefold().split())
