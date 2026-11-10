#------------------------------------------#
# TextCloak command names and command text
#------------------------------------------#

import os

from ..config import PII_TYPES, PII_TYPES_BY_LABEL
from ..detection.placeholders import group_placeholder_values

EXIT_COMMAND = "/exit"
PII_COMMAND = "/pii"
RESTORE_COMMAND = "/restore"
COMMANDS_COMMAND = "/cmd"
CLEAR_SCREEN_COMMAND = "/clear"
CLEAR_VARIABLES_COMMAND = "/clearvars"
VARIABLES_COMMAND = "/vars"
MODE_COMMAND = "/mode"

# Shown by /cmd in this order
COMMAND_HELP = {
    COMMANDS_COMMAND: "Show this list",
    PII_COMMAND: "Show covered PII types",
    RESTORE_COMMAND: "Restore PII in a reply",
    CLEAR_SCREEN_COMMAND: "Clear terminal screen",
    CLEAR_VARIABLES_COMMAND: "Clear saved local values",
    VARIABLES_COMMAND: "Show saved values",
    MODE_COMMAND: "Select Normal, Strict, or Dev",
    EXIT_COMMAND: "Close app",
}

AVAILABLE_COMMANDS = tuple(COMMAND_HELP)


def format_pii_coverage() -> str:
    """Return the list of PII types the app covers."""
    plurals = [pii_type.plural for pii_type in PII_TYPES]
    return f"  Covered PII: {', '.join(plurals[:-1])}, and {plurals[-1]}"


def format_available_commands() -> str:
    lines = ["  Available commands:"]
    lines.extend(
        f"    {command:<10} {description}" for command, description in COMMAND_HELP.items()
    )
    return "\n".join(lines)


def is_unknown_command(prompt_text: str) -> bool:
    """Return whether slash-prefixed input is not an available command."""
    if not prompt_text.startswith("/"):
        return False
    return prompt_text.lower().split(maxsplit=1)[0] not in AVAILABLE_COMMANDS


def clear_terminal_screen() -> None:
    if os.name == "nt":
        os.system("cls")
        return

    print("\033[2J\033[H", end="")


def label_for_category(category: str) -> str | None:
    """Return the PII label for a typed word like 'phone' or 'phones'."""
    for pii_type in PII_TYPES:
        if category in (pii_type.name.lower(), pii_type.plural.lower()):
            return pii_type.label
    return None


def format_saved_values(detected_spans: list[dict], category: str = "") -> str:
    """Return saved placeholder values grouped by PII category."""
    grouped_values = group_placeholder_values(detected_spans)
    if not grouped_values:
        return "  No saved local values"

    category_label = label_for_category(category)
    if category and not category_label:
        return "  Unknown value type"

    labels_to_show = [category_label] if category_label else list(PII_TYPES_BY_LABEL)
    output_lines = []

    for pii_label in labels_to_show:
        values = grouped_values.get(pii_label, [])
        if not values:
            continue

        if output_lines:
            output_lines.append("")
        output_lines.append(f"  {PII_TYPES_BY_LABEL[pii_label].plural}:")
        output_lines.extend(
            f"    {placeholder} = {original_value}"
            for placeholder, original_value in values
        )

    return "\n".join(output_lines) or "  No saved values for that type"
