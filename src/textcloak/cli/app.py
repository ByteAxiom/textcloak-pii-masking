#------------------------------------------------#
# Type a prompt and review its local PII masking
#------------------------------------------------#

from dataclasses import dataclass, field

from ..config import STRICT_MODE
from ..detection.detector import detect_pii
from ..detection.placeholders import mask_pii_with_placeholders, restore_from_placeholders
from ..review.unclear_names import find_ambiguous_spans
from .commands import (
    CLEAR_SCREEN_COMMAND,
    CLEAR_VARIABLES_COMMAND,
    COMMANDS_COMMAND,
    EXIT_COMMAND,
    MODE_COMMAND,
    PII_COMMAND,
    RESTORE_COMMAND,
    VARIABLES_COMMAND,
    clear_terminal_screen,
    format_available_commands,
    format_pii_coverage,
    format_saved_values,
    is_unknown_command,
)
from .modes import (
    DEVELOPER_MODE,
    format_mode_menu,
    format_mode_name,
    mode_from_value,
    selected_mode,
)
from .strict_review import REVIEW_INDENT, run_strict_review

PROMPT_LABEL = "Enter a prompt"
REVISED_PROMPT_LABEL = "Enter a revised prompt"


@dataclass
class CliSession:
    """What the command-line app remembers between prompts."""

    masking_mode: str
    last_detected_spans: list[dict] = field(default_factory=list)
    prompt_label: str = PROMPT_LABEL


def choose_masking_mode() -> str:
    while True:
        print(f"\n{format_mode_menu()}")
        mode = selected_mode(input("> Select mode: "))
        if mode:
            print()
            return mode

        print("  Choose 1, 2, or 3")


def show_pii_coverage(session: CliSession, argument: str) -> None:
    print(format_pii_coverage())
    print()


def show_commands(session: CliSession, argument: str) -> None:
    print(f"\n{format_available_commands()}")
    print()


def change_mode(session: CliSession, argument: str) -> None:
    if not argument:
        print(f"\n  Current mode: {format_mode_name(session.masking_mode)}")
        session.masking_mode = choose_masking_mode()
        return

    new_mode = mode_from_value(argument)
    if new_mode:
        session.masking_mode = new_mode
        print(f"  Mode: {format_mode_name(new_mode)}")
    else:
        print("  Mode options: normal, strict, dev")
    print()


def clear_screen(session: CliSession, argument: str) -> None:
    clear_terminal_screen()


def clear_saved_values(session: CliSession, argument: str) -> None:
    session.last_detected_spans = []
    print("  Saved local values cleared")
    print()


def show_saved_values(session: CliSession, argument: str) -> None:
    print(f"\n{format_saved_values(session.last_detected_spans, argument)}")
    print()


def restore_reply(session: CliSession, argument: str) -> None:
    if not session.last_detected_spans:
        print("  Mask a prompt before restoring a reply")
        print()
        return

    reply_text = input("\n> Enter a reply with placeholders: ").strip()
    if not reply_text:
        print("  Please enter some text")
        print()
        return

    restored_reply = restore_from_placeholders(reply_text, session.last_detected_spans)
    print(f"\n  Restored reply:  {restored_reply}\n")


# Each slash command and the function that runs it (/exit is handled in main)
COMMAND_HANDLERS = {
    PII_COMMAND: show_pii_coverage,
    COMMANDS_COMMAND: show_commands,
    MODE_COMMAND: change_mode,
    CLEAR_SCREEN_COMMAND: clear_screen,
    CLEAR_VARIABLES_COMMAND: clear_saved_values,
    VARIABLES_COMMAND: show_saved_values,
    RESTORE_COMMAND: restore_reply,
}


def mask_prompt(session: CliSession, prompt_text: str) -> None:
    """Mask one prompt and show the result for the current mode."""
    detected_spans = detect_pii(prompt_text)
    session.last_detected_spans = detected_spans
    masked_prompt = mask_pii_with_placeholders(prompt_text, detected_spans)

    print(f"\n  Original:        {prompt_text}")
    print()
    print(f"  Masked:          {masked_prompt}")

    if session.masking_mode not in (STRICT_MODE, DEVELOPER_MODE):
        print()
        return

    ambiguous_spans = find_ambiguous_spans(detected_spans)
    if ambiguous_spans:
        print(f"\n{REVIEW_INDENT}[Strict] Ambiguous name spans flagged: {len(ambiguous_spans)}")
    else:
        print(f"\n{REVIEW_INDENT}[Strict] No unclear names found")

    # Dev mode skips the Ollama review
    if session.masking_mode == DEVELOPER_MODE:
        print()
        return

    if not run_strict_review(masked_prompt):
        session.last_detected_spans = []
        session.prompt_label = REVISED_PROMPT_LABEL


def main():
    print("=" * 46)
    print("\t\tTextCloak")
    print("=" * 46)
    print()
    
    session = CliSession(masking_mode=choose_masking_mode())

    while True:
        prompt_text = input(f"> {session.prompt_label}: ").strip()
        session.prompt_label = PROMPT_LABEL
        command_name, _, command_argument = prompt_text.lower().partition(" ")

        if command_name == EXIT_COMMAND:
            break

        if command_name in COMMAND_HANDLERS:
            COMMAND_HANDLERS[command_name](session, command_argument)
            continue

        if is_unknown_command(prompt_text):
            print("  Unknown command")
            print(f"  Use {COMMANDS_COMMAND} to view available commands")
            print()
            continue

        if not prompt_text:
            print("  Please enter some text")
            continue

        mask_prompt(session, prompt_text)


if __name__ == "__main__":
    main()
