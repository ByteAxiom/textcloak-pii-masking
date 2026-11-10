#------------------------------------------------------------#
# TextCloak settings: supported PII types, modes, and Ollama
#------------------------------------------------------------#

from dataclasses import dataclass

@dataclass(frozen=True)
class PiiType:
    """One kind of PII the app can find and mask."""

    label: str            # Placeholder label, e.g. EMAIL_ADDRESS gives [EMAIL_ADDRESS_1]
    presidio_entity: str  # Name Presidio uses for the same thing
    name: str             # Short display name, e.g. Email
    plural: str           # Plural display name, e.g. Emails


# The one place to add a new PII type
PII_TYPES = (
    PiiType("NAME", "PERSON", "Name", "Names"),
    PiiType("EMAIL_ADDRESS", "EMAIL_ADDRESS", "Email", "Emails"),
    PiiType("PHONE_NUMBER", "PHONE_NUMBER", "Phone", "Phones"),
    PiiType("ADDRESS", "ADDRESS", "Address", "Addresses"),
    PiiType("SSN", "SSN", "SSN", "SSNs"),
)

PII_TYPES_BY_LABEL = {pii_type.label: pii_type for pii_type in PII_TYPES}

NORMAL_MODE = "normal"
STRICT_MODE = "strict"

OLLAMA_HOST = "http://127.0.0.1:11434"
DEFAULT_LLM_MODEL = "llama3.2:latest"
