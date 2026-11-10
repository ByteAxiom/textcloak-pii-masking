#--------------------------------------#
# Streamlit page for local PII masking
#--------------------------------------#

import threading
import time
from html import escape
from pathlib import Path

import streamlit as st

from ..config import DEFAULT_LLM_MODEL, OLLAMA_HOST
from ..detection.detector import detect_pii
from ..detection.placeholders import mask_pii_with_placeholders
from ..review.risk_check import (
    RiskCheckError,
    local_ollama_status,
    run_local_llm_risk_check,
    warm_up_model,
)
from ..review.unclear_names import find_ambiguous_spans
from .panels import show_flags_panel, show_masks_panel
from .review_items import (
    REVIEW_SOURCE,
    add_review_clues,
    build_items,
    flag_unclear_names,
    flagged_items,
    render_output,
)

state = st.session_state

STYLES_FILE = Path(__file__).parent / "static" / "styles.css"

STATUS_COLORS = {"ready": "#2e9e5b", "slow": "#e8710a", "model missing": "#d4a017", "not running": "#b3261e"}
SLOW_REVIEW_SECONDS = 15

# Main area and side panel widths when a panel is open
MAIN_WIDTH, PANEL_WIDTH = 5, 4

# "items" clashes with session_state.items(), so the list is called mask_items
DEFAULT_STATE = {
    "mask_items": [],
    "segments": None,
    "panel": None,
    "font": 14,
    "strict": "Normal",
    "use_review": False,
    "ollama_slow": False,
    "filter": "All",
    "group": "Type",
    "edit": None,
    "note": "",
    "run": 0,
}


def ollama_status_label(status: str, slow: bool) -> tuple[str, str]:
    """Dot color and text for the Ollama status in the header."""
    host = OLLAMA_HOST.removeprefix("http://")
    if status == "ready" and slow:
        return STATUS_COLORS["slow"], f"slow. Reset it with: ollama stop {DEFAULT_LLM_MODEL}"
    text = {
        "ready": f"{host} | {DEFAULT_LLM_MODEL}",
        "model missing": f"running, but {DEFAULT_LLM_MODEL} is not installed",
        "not running": "not running",
    }[status]
    return STATUS_COLORS[status], text


def check_was_slow(result: dict) -> bool:
    seconds = result.get("review_seconds") or 0
    return "too long" in result["risk_error"] or seconds > SLOW_REVIEW_SECONDS


def warm_up_in_background() -> None:
    """Load the model while the user types, so the first check is faster."""
    threading.Thread(target=warm_up_model, daemon=True).start()


def warm_up_if_ticked() -> None:
    if state.use_review:
        warm_up_in_background()


def review_default(strictness: str, ollama_ready: bool) -> bool:
    """Strict turns the clue check on, like Strict in the terminal app."""
    return strictness == "Strict" and ollama_ready


def match_clue_check_to_strictness() -> None:
    ollama_ready, _ = local_ollama_status()
    state.use_review = review_default(state.strict, ollama_ready)
    if state.use_review:
        warm_up_in_background()
    if state.strict == "Strict" and not ollama_ready:
        state.note = "Ollama is not running, so the clue check stays off. Start it with: ollama serve"


def run_redaction(prompt_text: str, run_risk_review: bool) -> dict:
    """Mask the prompt, then run the clue check if asked."""
    detected_spans = detect_pii(prompt_text)
    masked_prompt = mask_pii_with_placeholders(prompt_text, detected_spans)
    result = {
        "masked_prompt": masked_prompt,
        "detected_spans": detected_spans,
        "ambiguous_spans": find_ambiguous_spans(detected_spans),
        "risk_guesses": None,
        "risk_error": "",
        "review_seconds": None,
    }

    if not run_risk_review:
        return result

    started = time.perf_counter()
    try:
        result["risk_guesses"] = run_local_llm_risk_check(masked_prompt)
    except RiskCheckError as error:
        result["risk_error"] = str(error)
    result["review_seconds"] = time.perf_counter() - started
    return result


def redact(prompt_text: str, use_review: bool, strict: bool) -> None:
    if not prompt_text.strip():
        state.note = "Paste or type some text first"
        return

    result = run_redaction(prompt_text, use_review)
    items, segments = build_items(prompt_text, result["detected_spans"])
    if strict:
        flag_unclear_names(items, result["detected_spans"], result["ambiguous_spans"])

    state.note = ""
    if use_review:
        state.ollama_slow = check_was_slow(result)
    if result["risk_error"]:
        state.note = result["risk_error"]
    elif result["risk_guesses"] is not None:
        segments = add_review_clues(items, segments, result["risk_guesses"])
        clue_count = sum(1 for item in items if item["source"] == REVIEW_SOURCE)
        state.note = (f"Clue check: {clue_count} clue(s) flagged" if clue_count
                      else "Clue check: nothing else found")

    state.mask_items, state.segments, state.edit = items, segments, None
    state.run += 1  # new widget keys so old panel values don't carry over
    if flagged_items(items):
        state.panel = "flag"


@st.fragment(run_every="5s")
def show_ollama_status() -> None:
    _, status = local_ollama_status()
    color, status_text = ollama_status_label(status, state.get("ollama_slow", False))
    st.markdown(
        f"<div class='ollama-status'>"
        f"<span class='ollama-dot' style='background:{color}'></span>"
        f"Ollama: {escape(status_text)}</div>", unsafe_allow_html=True)


def show_styles() -> None:
    st.markdown(
        f"<style>{STYLES_FILE.read_text(encoding='utf-8')}"
        f"textarea {{font-size:{state.font}px !important}}</style>",
        unsafe_allow_html=True,
    )


def show_toolbar() -> None:
    flagged_count = len(flagged_items(state.mask_items))
    with st.container(border=True, horizontal=True, vertical_alignment="center",
                      gap="small", key="toolbar"):
        st.markdown('<span class="bar-label">Strictness</span>', unsafe_allow_html=True,
                    width="content", help="Strict also flags unclear names for review")
        st.radio("Strictness", ["Normal", "Strict"], key="strict", horizontal=True,
                 on_change=match_clue_check_to_strictness,
                 label_visibility="collapsed", width="content")
        st.markdown('<div class="bar-divider"></div>', unsafe_allow_html=True, width="content")
        st.markdown('<span class="bar-label">Text size</span>', unsafe_allow_html=True, width="content")
        state.font = st.number_input("Text size", 8, 40, state.font, label_visibility="collapsed", width=150)
        st.markdown('<div class="bar-divider"></div>', unsafe_allow_html=True, width="content")
        if st.button("Hide mask" if state.panel == "mask" else "Show mask", width="content"):
            state.panel = None if state.panel == "mask" else "mask"
            st.rerun()
        if st.button("Flagged clues", disabled=flagged_count == 0, width="content"):
            state.panel = None if state.panel == "flag" else "flag"
            st.rerun()


def show_input_and_output() -> None:
    text = st.text_area("Input text", height=220, key="input")
    use_review = st.checkbox("Check leftover clues (local Ollama)", key="use_review",
                             help="Flags clues like a job or city that masking leaves behind",
                             on_change=warm_up_if_ticked)
    if st.button("Redact", type="primary"):
        with st.spinner("Ollama: reviewing..." if use_review else "Redacting"):
            redact(text, use_review, state.strict == "Strict")
        st.rerun()
    if state.segments is not None:
        st.divider()
        with st.container(key="output_area"):
            st.text_area("Redacted output", render_output(state.mask_items, state.segments),
                         height=220, disabled=True)
    if state.note:
        st.caption(state.note)


def main() -> None:
    st.set_page_config(page_title="TextCloak", layout="wide")
    for key, value in DEFAULT_STATE.items():
        state.setdefault(key, value)

    show_styles()

    with st.container(horizontal=True, vertical_alignment="center",
                      horizontal_alignment="distribute", key="header"):
        st.title("TextCloak", anchor=False, width="content")
        show_ollama_status()

    show_toolbar()

    if not state.panel:
        show_input_and_output()
        return

    main_column, side_column = st.columns([MAIN_WIDTH, PANEL_WIDTH], gap="medium")
    with main_column:
        show_input_and_output()
    with side_column:
        if state.panel == "mask":
            show_masks_panel(state.run)
        else:
            show_flags_panel(state.run)


if __name__ == "__main__":
    main()
