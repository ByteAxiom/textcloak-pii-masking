#--------------------------------------------------#
# TextCloak: find and mask PII locally in a prompt
#--------------------------------------------------#

from .config import DEFAULT_LLM_MODEL, NORMAL_MODE, PII_TYPES, STRICT_MODE
from .detection.detector import detect_pii
from .detection.placeholders import mask_pii_with_placeholders, restore_from_placeholders
from .review.unclear_names import find_ambiguous_spans

__all__ = [
    "PII_TYPES",
    "NORMAL_MODE",
    "STRICT_MODE",
    "DEFAULT_LLM_MODEL",
    "detect_pii",
    "mask_pii_with_placeholders",
    "restore_from_placeholders",
    "find_ambiguous_spans",
]
