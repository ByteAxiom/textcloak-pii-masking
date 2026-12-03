#----------------------------------#
# Strict local US phone recognizer
#----------------------------------#

from presidio_analyzer import Pattern, PatternRecognizer

# Optional +1 or 1 country code before a US number
US_COUNTRY_CODE = r"(?:\+1[-. ]?|1[-. ])?"

# Optional extension after the number, so it is masked too
EXTENSION = r"(?:,?\s*(?:ext\.?|extension|x)\s*\d{1,5})?"


def create_phone_recognizer() -> PatternRecognizer:
    """Create the strict phone recognizer."""
    return PatternRecognizer(
        supported_entity="PHONE_NUMBER",
        patterns=[
            Pattern(
                name="us_phone_number",
                regex=(
                    r"(?<![\w#+])"
                    + US_COUNTRY_CODE
                    + r"(?:"
                    r"[2-9]\d{2}-[2-9]\d{2}-(?!0000)\d{4}"
                    r"|[2-9]\d{2} [2-9]\d{2} (?!0000)\d{4}"
                    r"|[2-9]\d{2}\.[2-9]\d{2}\.(?!0000)\d{4}"
                    r"|\([2-9]\d{2}\)\s?[2-9]\d{2}[-. ](?!0000)\d{4}"
                    r"|[2-9]\d{2}[2-9]\d{2}(?!0000)\d{4}"
                    r")"
                    + EXTENSION
                    + r"(?!\w)"
                ),
                score=0.85,
            ),
            # Non-US numbers only count when they start with + and a country code
            Pattern(
                name="international_phone_number",
                regex=(
                    r"(?<![\w#+])"
                    r"\+[2-9]\d{0,2}[ .-]\d{1,4}(?:[ .-]\d{2,4}){2,4}"
                    r"(?!\w)"
                ),
                score=0.75,
            ),
        ],
    )