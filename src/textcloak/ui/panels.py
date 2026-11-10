#------------------------------------------------------------#
# Masks and Flagged clues side panels for the Streamlit page
#------------------------------------------------------------#

from html import escape

import streamlit as st

from .review_items import flagged_items

state = st.session_state

# Button text for each step of editing a saved value
EDIT_STEP_LABELS = ["Save", "Confirm", "Confirm"]

# Rough size of the placeholder box, so the value box gets the rest of the row
TOKEN_CHAR_PX = 7.3
TOKEN_PADDING_PX = 34
FLAG_LABEL_WIDTH = 84


def token_box_width(items: list[dict]) -> int:
    """Width that fits the longest placeholder."""
    longest = max((len(item["token"]) for item in items), default=10)
    return int(longest * TOKEN_CHAR_PX + TOKEN_PADDING_PX)


def update_item(item: dict, field: str, new_value) -> None:
    """Save a panel change and redraw the output."""
    if item[field] != new_value:
        item[field] = new_value
        st.rerun()


def show_masks_panel(run: int) -> None:
    """Show every placeholder with filter, grouping, and a confirmed value edit."""
    st.markdown('<div class="panel-title">Masks</div>', unsafe_allow_html=True)
    masks = [(index, item) for index, item in enumerate(state.mask_items) if item["located"]]
    if not masks:
        st.caption("No PII detected")
        return

    kinds = ["All"] + sorted({item["kind"] for _, item in masks})
    filter_column, group_column = st.columns(2)
    state.filter = filter_column.selectbox(
        "Filter", kinds, index=kinds.index(state.filter) if state.filter in kinds else 0
    )
    state.group = group_column.radio(
        "Group by", ["Type", "Source"], horizontal=True, index=["Type", "Source"].index(state.group)
    )

    visible_masks = [(index, item) for index, item in masks if state.filter in ("All", item["kind"])]
    group_field = "kind" if state.group == "Type" else "source"

    token_width = token_box_width([item for _, item in visible_masks])
    for group_name in sorted({item[group_field] for _, item in visible_masks}):
        group_rows = [(index, item) for index, item in visible_masks if item[group_field] == group_name]
        with st.expander(f"{group_name} ({len(group_rows)})", expanded=True):
            for index, item in group_rows:
                show_mask_row(run, index, item, token_width)


def show_mask_row(run: int, index: int, item: dict, token_width: int) -> None:
    """Show one placeholder row: editable token, value, and Edit button."""
    row = st.container(horizontal=True, vertical_alignment="center", gap="small",
                       key=f"mask_row_{run}_{index}")
    update_item(item, "token", row.text_input(
        "mask", item["token"], key=f"mask_token_{run}_{index}", label_visibility="collapsed",
        width=token_width))

    is_editing = state.edit and state.edit["index"] == index
    if not is_editing:
        row.text_input("value", item["value"], key=f"value_{run}_{index}", disabled=True,
                       label_visibility="collapsed")
        if row.button("Edit", key=f"edit_{run}_{index}", width="content"):
            state.edit = {"index": index, "step": 1}
            st.rerun()
        return

    # Changing a real value takes Save then two Confirm clicks
    draft_value = row.text_input("value", item["value"], key=f"draft_{run}_{index}",
                                 label_visibility="collapsed")
    step = state.edit["step"]
    if row.button(EDIT_STEP_LABELS[step - 1], key=f"save_{run}_{index}_{step}", width="content"):
        if step < len(EDIT_STEP_LABELS):
            state.edit["step"] += 1
        else:
            item["value"] = draft_value
            state.edit = None
        st.rerun()
    if step > 1:
        st.caption(f"Confirm {step - 1} of 2")


def show_flags_panel(run: int) -> None:
    """Show flagged clues with a Mask or Keep choice for each one."""
    st.markdown('<div class="panel-title">Flagged clues</div>', unsafe_allow_html=True)
    st.caption("Review possible sensitive info")

    flags = flagged_items(state.mask_items)
    token_width = token_box_width([item for _, item in flags if item["located"]])
    for index, item in flags:
        row = st.container(horizontal=True, vertical_alignment="center", gap="small",
                           key=f"flag_row_{run}_{index}")
        row.markdown(f"<span class='fit flag-label'>{escape(item['flag'])}</span>",
                     unsafe_allow_html=True, width=FLAG_LABEL_WIDTH)
        if not item["located"]:
            row.caption("Not maskable alone", width="content")
            row.text(item["value"])
            row.caption("Edit the input", width="content")
            continue

        update_item(item, "token", row.text_input(
            "mask", item["token"], key=f"flag_token_{run}_{index}", label_visibility="collapsed",
            width=token_width))

        update_item(item, "value", row.text_input(
            "value", item["value"], key=f"flag_value_{run}_{index}", label_visibility="collapsed"))

        choice = row.segmented_control(
            "choice", ["Mask", "Keep"], default="Mask" if item["masked"] else "Keep",
            key=f"flag_choice_{run}_{index}", label_visibility="collapsed", width="content")
            
        # Clicking the selected option again clears it, so keep the old choice then
        if choice:
            update_item(item, "masked", choice == "Mask")
