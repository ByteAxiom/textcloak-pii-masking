#--------------------------------#
# Strict local US SSN recognizer
#--------------------------------#

from presidio_analyzer import Pattern, PatternRecognizer


def create_ssn_recognizer() -> PatternRecognizer:
    """Create the strict SSN recognizer."""
    return PatternRecognizer(
        supported_entity="SSN",
        patterns=[
            Pattern(
                name="ssn",
                regex=(
                    r"(?<!\w)"
                    r"(?!000|666|9\d\d)"
                    r"(?:"
                    r"\d{3}-(?!00)\d{2}-(?!0000)\d{4}"
                    r"|\d{3} (?!00)\d{2} (?!0000)\d{4}"
                    r"|\d{3}\.(?!00)\d{2}\.(?!0000)\d{4}"
                    r"|\d{3}(?!00)\d{2}(?!0000)\d{4}"
                    r")"
                    r"(?!\w)"
                ),
                score=0.85,
            )
        ],
    )
