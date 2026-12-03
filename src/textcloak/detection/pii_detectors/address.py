#-------------------------------------------#
# Strict local US street address recognizer
#-------------------------------------------#

from presidio_analyzer import Pattern, PatternRecognizer

STREET_SUFFIX = (
    r"(?:Avenue|Ave|Boulevard|Blvd|Circle|Cir|Court|Ct|Drive|Dr|"
    r"Highway|Hwy|Lane|Ln|Parkway|Pkwy|Place|Pl|Road|Rd|Street|St|"
    r"Terrace|Ter|Trail|Trl|Way)"
)
DIRECTION = r"(?:N|S|E|W|NE|NW|SE|SW|North|South|East|West)"
STREET_WORD = r"(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]+"
STATE = (
    r"(?:AL|AK|AZ|AR|CA|CO|CT|DC|DE|FL|GA|HI|IA|ID|IL|IN|KS|KY|LA|"
    r"MA|MD|ME|MI|MN|MO|MS|MT|NC|ND|NE|NH|NJ|NM|NV|NY|OH|OK|OR|"
    r"PA|RI|SC|SD|TN|TX|UT|VA|VT|WA|WI|WV|WY)"
)
UNIT = r"(?:,?\s+(?:Apt|Apartment|Unit|Suite|Ste|#)\.?\s*[A-Za-z0-9-]+)"
CITY_STATE_ZIP = (
    r"(?:,?\s+[A-Za-z]+(?:\s+[A-Za-z]+){0,2},?\s+"
    + STATE
    + r"\s+\d{5}(?:-\d{4})?)"
)


def create_address_recognizer() -> PatternRecognizer:
    """Create the strict street address recognizer."""
    return PatternRecognizer(
        supported_entity="ADDRESS",
        patterns=[
            # 123 Main St, Apt 4B, Tampa, FL 33620
            Pattern(
                name="us_street_address",
                regex=(
                    r"(?<!\w)"
                    r"\d{1,5}(?:-\d*[A-Za-z][A-Za-z0-9]*)?\s+"
                    rf"(?:{DIRECTION}\.?\s+)?"
                    rf"{STREET_WORD}(?:\s+{STREET_WORD}){{0,4}}\s+"
                    rf"{STREET_SUFFIX}\.?"
                    rf"(?:\s+{DIRECTION}\.?)?"
                    rf"{UNIT}?{CITY_STATE_ZIP}?"
                    r"(?!\w)"
                ),
                score=0.9,
            ),
            # PO Box 1234, Tampa, FL 33601
            Pattern(
                name="po_box",
                regex=(
                    r"(?<!\w)"
                    r"(?:P\.?\s?O\.?\s?Box|Post\s+Office\s+Box)\s+\d{1,6}"
                    rf"{CITY_STATE_ZIP}?"
                    r"(?!\w)"
                ),
                score=0.95,
            ),
            # 123 Main, Tampa FL 33620 (no street suffix, but ZIP makes it clear)
            Pattern(
                name="street_without_suffix",
                regex=(
                    r"(?<!\w)"
                    rf"\d{{1,5}}\s+{STREET_WORD}(?:\s+{STREET_WORD}){{0,3}}"
                    rf"{UNIT}?,\s+[A-Za-z]+(?:\s+[A-Za-z]+){{0,2}},?\s+"
                    rf"{STATE}\s+\d{{5}}(?:-\d{{4}})?"
                    r"(?!\w)"
                ),
                score=0.85,
            ),
            # Tampa, FL 33620 on its own (city words must be capitalized)
            Pattern(
                name="city_state_zip",
                regex=(
                    r"(?<!\w)"
                    r"(?-i:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})"
                    rf",?\s+{STATE}\s+\d{{5}}(?:-\d{{4}})?"
                    r"(?!\w)"
                ),
                score=0.85,
            ),
        ],
    )