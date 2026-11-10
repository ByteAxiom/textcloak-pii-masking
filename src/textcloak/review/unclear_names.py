#------------------------------------------------------------#
# Find detected names that need a closer look in Strict mode
#------------------------------------------------------------#


def find_ambiguous_spans(detected_spans: list[dict]) -> list[dict]:
    """Return spans needing Strict mode review"""
    return [
        pii_span
        for pii_span in detected_spans
        if pii_span["label"] == "NAME" and not is_clear_name(pii_span["text"])
    ]


def is_clear_name(name_text: str) -> bool:
    """Return whether a name has clear multi-word name formatting."""
    name_parts = name_text.split()
    if len(name_parts) < 2:
        return False

    return all(
        name_part.replace("-", "").replace("'", "").isalpha()
        for name_part in name_parts
    )
