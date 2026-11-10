#----------------------------------------------------------#
# Strict mode Ollama review and choice in the command line
#----------------------------------------------------------#

from ..review.risk_check import (
    RiskCheckError,
    format_risk_summary_for_display,
    run_local_llm_risk_check,
)

EDIT_PROMPT_ACTION = "edit"
KEEP_STRICT_MASK_ACTION = "keep"

REVIEW_INDENT = "         "


def strict_action_from_choice(choice: str) -> str | None:
    actions = {
        "1": EDIT_PROMPT_ACTION,
        "2": KEEP_STRICT_MASK_ACTION,
    }
    return actions.get(choice.strip())


def run_strict_review(masked_prompt: str) -> bool:
    """Show local risks and return whether to keep the strict mask."""
    try:
        risk_guesses = run_local_llm_risk_check(masked_prompt)
    except RiskCheckError as error:
        print(f"\n{REVIEW_INDENT}[Strict] {error}\n")
        return False

    risk_summary = format_risk_summary_for_display(risk_guesses)
    print(f"\n{REVIEW_INDENT}[Strict] " + risk_summary.replace("\n", f"\n{REVIEW_INDENT}"))
    print()

    if not risk_guesses:
        return True

    while True:
        print("  1  Edit prompt")
        print("  2  Keep strict mask")
        print()
        action = strict_action_from_choice(input("> Choose: "))
        if action:
            print()
            return action != EDIT_PROMPT_ACTION

        print("\n  Choose 1 or 2\n")
