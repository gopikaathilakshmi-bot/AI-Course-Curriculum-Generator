"""Generated Curricula Library: search, filter, inspect, export, and manage history."""

from __future__ import annotations

import streamlit as st

from curriculum_generator import VALID_CATEGORIES, VALID_DIFFICULTIES
from export_utils import delete_saved_curriculum
from ui_helpers import load_curricula_cached, render_curriculum_view, to_table

st.title("Generated curricula library", icon=":material/folder_managed:")
st.caption(
    "Search course history, filter by category or difficulty, inspect full syllabi, "
    "and download documents in Markdown, PDF, Word, or JSON."
)

curricula = load_curricula_cached()

if not curricula:
    st.info(
        "Your curriculum library is empty. Generate a course first to see it here.",
        icon=":material/info:",
    )
    if st.button("Go to Generate curriculum", type="primary", icon=":material/auto_awesome:"):
        st.switch_page("app_pages/generate.py")
    st.stop()

# Search & Filter Toolbar
with st.container(border=True):
    col_s, col_c, col_d = st.columns([2, 1.3, 1.2], vertical_alignment="bottom")
    with col_s:
        search_query = st.text_input(
            "Search curricula",
            type="search",
            live="300ms",
            placeholder="Search by course name, keyword, or industry...",
            key="lib_search",
        )
    with col_c:
        cat_filter = st.multiselect(
            "Filter by category",
            options=VALID_CATEGORIES,
            default=[],
            placeholder="All categories",
            key="lib_cat_filter",
        )
    with col_d:
        diff_filter = st.pills(
            "Difficulty",
            options=VALID_DIFFICULTIES,
            selection_mode="multi",
            key="lib_diff_filter",
        )

# Apply filters
filtered = []
q = (search_query or "").strip().lower()
for item in curricula:
    c = item["course"]
    if cat_filter and c["category"] not in cat_filter:
        continue
    if diff_filter and c["difficulty"] not in diff_filter:
        continue
    if q:
        haystack = " ".join(
            [
                c.get("course_name", ""),
                c.get("category", ""),
                c.get("industry_domain", ""),
                c.get("target_audience", ""),
                " ".join(c.get("extracted_keywords", [])),
            ]
        ).lower()
        if q not in haystack:
            continue
    filtered.append(item)

st.caption(f"Showing {len(filtered)} of {len(curricula)} saved curricula")

if not filtered:
    st.warning("No curricula match your current filters.", icon=":material/filter_alt_off:")
    st.stop()

# Summary table
table_rows = [
    {
        "Course": item["course"]["course_name"],
        "Category": item["course"]["category"],
        "Difficulty": item["course"]["difficulty"],
        "Weeks": item["course"]["duration_weeks"],
        "Modules": item["statistics"]["total_modules"],
        "Topics": item["statistics"]["total_topics"],
        "Industry": item["course"]["industry_domain"],
        "ID": item["course"]["curriculum_id"],
    }
    for item in filtered
]
st.dataframe(
    to_table(table_rows),
    hide_index=True,
    alt="Filtered list of saved course curricula",
)

# Curriculum Selector & Delete Dialog
options_labels = [
    f"{item['course']['course_name']} ({item['course']['difficulty']} · "
    f"{item['course']['duration_weeks']}w · {item['course']['curriculum_id']})"
    for item in filtered
]

@st.dialog("Confirm deletion")
def confirm_delete_dialog(file_path: str, course_title: str) -> None:
    st.write(f"Are you sure you want to permanently delete **{course_title}** from the library?")
    col_cancel, col_confirm = st.columns(2)
    with col_cancel:
        if st.button("Cancel", width="stretch", key="del_cancel_btn"):
            st.rerun()
    with col_confirm:
        if st.button("Delete", type="primary", width="stretch", key="del_confirm_btn"):
            try:
                delete_saved_curriculum(file_path)
                st.toast(f"Deleted {course_title}", icon=":material/delete:")
                st.rerun()
            except Exception as exc:
                st.error(f"Delete failed: {exc}", icon=":material/error:")

with st.container(horizontal=True, vertical_alignment="bottom"):
    selected_idx = st.selectbox(
        "Select a curriculum to inspect and export",
        options=list(range(len(filtered))),
        format_func=lambda i: options_labels[i],
        key="lib_selected_idx",
    )
    selected_curr = filtered[selected_idx]
    file_path = selected_curr.get("_file_path")
    if file_path and st.button(
        "Delete selected",
        icon=":material/delete:",
        key="lib_delete_btn",
    ):
        confirm_delete_dialog(file_path, selected_curr["course"]["course_name"])

render_curriculum_view(selected_curr, key_prefix=f"lib_{selected_idx}", show_save=False)
