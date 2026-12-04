"""Dashboard overview page showing portfolio KPIs, charts, and recent curricula."""

from __future__ import annotations

import streamlit as st

from ui_helpers import (
    DIFFICULTY_BADGE_COLORS,
    get_generator,
    load_curricula_cached,
    to_table,
)

st.title("Curriculum intelligence dashboard", icon=":material/dashboard:")
st.caption(
    "Overview of generated academic and industry curricula, Bloom's coverage, and quick actions."
)

curricula = load_curricula_cached()
gen = get_generator()

# Top action banner
with st.container(border=True):
    col_info, col_btn = st.columns([3, 1], vertical_alignment="center")
    with col_info:
        st.markdown("**Design structured, Bloom-aligned syllabi in seconds**")
        st.caption(
            "Local NLP keyword extraction, exact week scheduling, 100% balanced assessments, "
            "and one-click PDF, Word, Markdown, and JSON exports."
        )
    with col_btn:
        if st.button(
            "New curriculum",
            type="primary",
            icon=":material/add_circle:",
            width="stretch",
            key="dash_new_curr",
        ):
            st.switch_page("app_pages/generate.py")

if not curricula:
    st.info(
        "No curricula in the library yet. Click 'New curriculum' above to generate your first course.",
        icon=":material/info:",
    )
    st.stop()

# Aggregate KPIs
total_courses = len(curricula)
total_modules = sum(c["statistics"]["total_modules"] for c in curricula)
total_outcomes = sum(c["statistics"]["total_learning_outcomes"] for c in curricula)
total_weeks = sum(c["statistics"]["total_duration_weeks"] for c in curricula)
avg_weeks = round(total_weeks / total_courses, 1) if total_courses else 0

with st.grid(4, gap="medium"):
    st.metric(
        "Saved curricula",
        str(total_courses),
        f"{len({c['course']['category'] for c in curricula})} categories",
        border=True,
        height="stretch",
    )
    st.metric(
        "Total modules",
        str(total_modules),
        f"{round(total_modules / total_courses, 1)} avg/course",
        border=True,
        height="stretch",
    )
    st.metric(
        "Learning outcomes",
        str(total_outcomes),
        "Bloom's 6-level mapped",
        border=True,
        height="stretch",
    )
    st.metric(
        "Avg duration",
        f"{avg_weeks} wks",
        f"{total_weeks} total wks",
        border=True,
        height="stretch",
    )

# Charts Row
col_cat, col_bloom = st.columns(2, gap="medium")

with col_cat:
    with st.container(border=True):
        st.subheader("Courses by category", icon=":material/category:")
        cat_counts = {}
        for c in curricula:
            cat = c["course"]["category"]
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
        cat_rows = [{"category": k, "courses": v} for k, v in cat_counts.items()]
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis"},
                "dataset": {"source": to_table(cat_rows)},
                "xAxis": {"type": "category", "axisLabel": {"rotate": 18}},
                "yAxis": {"type": "value", "minInterval": 1},
                "series": [
                    {
                        "type": "bar",
                        "name": "Courses",
                        "encode": {"x": "category", "y": "courses"},
                    }
                ],
            },
            height=290,
            alt="Bar chart showing saved curriculum counts across course categories",
        )

with col_bloom:
    with st.container(border=True):
        st.subheader("Portfolio Bloom's distribution", icon=":material/psychology:")
        bloom_agg = {
            lvl: 0
            for lvl in ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
        }
        for c in curricula:
            for item in c["statistics"].get("bloom_distribution", []):
                bloom_agg[item["bloom_level"]] += item["count"]
        bloom_rows = [{"level": k, "outcomes": v} for k, v in bloom_agg.items()]
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis"},
                "dataset": {"source": to_table(bloom_rows)},
                "xAxis": {"type": "category"},
                "yAxis": {"type": "value"},
                "series": [
                    {
                        "type": "line",
                        "smooth": True,
                        "areaStyle": {"opacity": 0.2},
                        "name": "Outcomes",
                        "encode": {"x": "level", "y": "outcomes"},
                    }
                ],
            },
            height=290,
            alt="Area line chart of total learning outcomes across Bloom's Taxonomy levels",
        )

# Recent Curricula Table + Quick Open
with st.container(border=True):
    st.subheader("Recent generated curricula", icon=":material/history:")
    recent_rows = []
    for c in curricula[:8]:
        course = c["course"]
        stats = c["statistics"]
        recent_rows.append(
            {
                "Course Name": course["course_name"],
                "Category": course["category"],
                "Difficulty": course["difficulty"],
                "Duration (wks)": course["duration_weeks"],
                "Modules": stats["total_modules"],
                "Topics": stats["total_topics"],
                "Outcomes": stats["total_learning_outcomes"],
                "Industry": course["industry_domain"],
                "Created": course.get("created_at", ""),
            }
        )
    st.dataframe(
        to_table(recent_rows),
        hide_index=True,
        alt="Table of recently generated course curricula with duration, modules, and industry domain",
    )

    with st.container(horizontal=True, vertical_alignment="center"):
        st.caption("Jump straight into the curriculum library or analytics:")
        if st.button(
            "Open generated curricula",
            icon=":material/folder_managed:",
            key="dash_goto_library",
        ):
            st.switch_page("app_pages/saved_curricula.py")
        if st.button(
            "Explore curriculum analytics",
            icon=":material/analytics:",
            key="dash_goto_analytics",
        ):
            st.switch_page("app_pages/analytics.py")
