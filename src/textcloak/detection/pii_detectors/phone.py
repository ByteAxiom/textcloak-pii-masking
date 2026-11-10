#----------------------------------#
# Strict local US phone recognizer
#----------------------------------#

from presidio_analyzer import Pattern, PatternRecognizer


def create_phone_recognizer() -> PatternRecognizer:
    """Create the strict US phone recognizer."""
    return PatternRecognizer(
        supported_entity="PHONE_NUMBER",
        patterns=[
            Pattern(
                name="us_phone_number",
                regex=(
                    r"(?<!\w)"
                    r"(?:"
                    r"[2-9]\d{2}-[2-9]\d{2}-(?!0000)\d{4}"
                    r"|[2-9]\d{2} [2-9]\d{2} (?!0000)\d{4}"
                    r"|[2-9]\d{2}\.[2-9]\d{2}\.(?!0000)\d{4}"
                    r"|\([2-9]\d{2}\)\s?[2-9]\d{2}[-. ](?!0000)\d{4}"
                    r"|[2-9]\d{2}[2-9]\d{2}(?!0000)\d{4}"
                    r")"
                    r"(?!\w)"
                ),
                score=0.85,
            )
        ],
    )
