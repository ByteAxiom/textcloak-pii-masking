#-------------------------------------------#
# Strict local US street address recognizer
#-------------------------------------------#

from presidio_analyzer import Pattern, PatternRecognizer


def create_address_recognizer() -> PatternRecognizer:
    """Create the strict street address recognizer."""
    street_suffix = (
        r"(?:Avenue|Ave|Boulevard|Blvd|Circle|Cir|Court|Ct|Drive|Dr|"
        r"Lane|Ln|Parkway|Pkwy|Place|Pl|Road|Rd|Street|St|Terrace|Ter|"
        r"Trail|Trl|Way)"
    )
    direction = r"(?:N|S|E|W|North|South|East|West)"
    street_word = r"(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]+"
    state = (
        r"(?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|IA|ID|IL|IN|KS|KY|LA|"
        r"MA|MD|ME|MI|MN|MO|MS|MT|NC|ND|NE|NH|NJ|NM|NV|NY|OH|OK|OR|"
        r"PA|RI|SC|SD|TN|TX|UT|VA|VT|WA|WI|WV|WY)"
    )

    return PatternRecognizer(
        supported_entity="ADDRESS",
        patterns=[
            Pattern(
                name="us_street_address",
                regex=(
                    r"(?<!\w)"
                    r"\d{1,5}(?:-\d*[A-Za-z][A-Za-z0-9]*)?\s+"
                    rf"(?:{direction}\s+)?"
                    rf"{street_word}(?:\s+{street_word}){{0,4}}\s+"
                    rf"{street_suffix}\.?(?:,?\s+"
                    r"(?:Apt|Apartment|Unit|Suite|Ste)\.?\s*[A-Za-z0-9-]+)?"
                    r"(?:,\s+[A-Za-z]+(?:\s+[A-Za-z]+){0,2}"
                    rf",\s+{state}\s+\d{{5}}(?:-\d{{4}})?)?"
                    r"(?!\w)"
                ),
                score=0.9,
            )
        ],
    )
