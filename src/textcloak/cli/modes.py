#-------------------------------------#
# Command-line masking mode selection
#-------------------------------------#

from ..config import NORMAL_MODE, STRICT_MODE

DEVELOPER_MODE = "dev"

MODE_CHOICES = {
    "1": NORMAL_MODE,
    "2": STRICT_MODE,
    "3": DEVELOPER_MODE,
}

MODE_NAMES = {
    NORMAL_MODE: "Normal",
    STRICT_MODE: "Strict",
    DEVELOPER_MODE: "Dev",
}


def selected_mode(choice: str) -> str | None:
    return MODE_CHOICES.get(choice.strip())


def mode_from_value(value: str) -> str | None:
    normalized_value = value.strip().casefold()
    return selected_mode(normalized_value) or (
        normalized_value if normalized_value in MODE_NAMES else None
    )


def format_mode_name(mode: str) -> str:
    return MODE_NAMES[mode]


def format_mode_menu() -> str:
    return "\n".join(
        [
            "  Select mode:",
            "    1  Normal",
            "    2  Strict",
            "    3  Dev",
        ]
    )
