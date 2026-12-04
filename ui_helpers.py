"""Shared UI helpers, cached loaders, and reusable curriculum display components."""

from __future__ import annotations

import os
from typing import Any, Dict, List

import pyarrow as pa
import streamlit as st

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None

from curriculum_generator import CurriculumGenerator
from export_utils import (
    export_curriculum_docx_bytes,
    export_curriculum_json_bytes,
    export_curriculum_markdown_bytes,
    export_curriculum_pdf_bytes,
    load_saved_curricula,
    save_curriculum_json,
    slugify_filename,
)

BLOOM_BADGE_COLORS = {
    "Remember": "gray",
    "Understand": "blue",
    "Apply": "green",
    "Analyze": "violet",
    "Evaluate": "orange",
    "Create": "red",
}

DIFFICULTY_BADGE_COLORS = {
    "Beginner": "green",
    "Intermediate": "blue",
    "Advanced": "violet",
}


@st.cache_resource
def get_generator() -> CurriculumGenerator:
    """Create and cache a single CurriculumGenerator instance across pages."""
    return CurriculumGenerator()


def to_table(rows: List[Dict[str, Any]]):
    """Convert a list of row dicts to a Pandas DataFrame or PyArrow Table fallback."""
    if pd is not None:
        return pd.DataFrame(rows)
    if not rows:
        return pa.table({})
    return pa.Table.from_pylist(rows)


def load_curricula_cached() -> List[Dict[str, Any]]:
    """Load saved curricula from disk (lightweight JSON reads)."""
    return load_saved_curricula()


def ensure_sample_curricula() -> None:
    """Seed the 4 reference sample curricula on first run if storage is empty."""
    existing = load_saved_curricula()
    if existing:
        return
    gen = get_generator()
    samples = [
        {
            "course_name": "Python Programming",
            "category": "Programming",
            "difficulty": "Beginner",
            "duration_weeks": 12,
            "target_audience": "First-year computer science students and aspiring developers",
            "learning_objectives": "Master Python syntax, control flow, functions, data structures, OOP, file handling, and unit testing.",
            "industry_domain": "General Technology & Software",
            "num_modules": 6,
        },
        {
            "course_name": "Data Science with Python",
            "category": "Data Science",
            "difficulty": "Intermediate",
            "duration_weeks": 16,
            "target_audience": "Junior analysts and software engineers transitioning into data science",
            "learning_objectives": "Perform NumPy numerical computing, Pandas wrangling, statistical hypothesis testing, A/B experimentation, and executive BI storytelling.",
            "industry_domain": "FinTech & Banking",
            "num_modules": 7,
        },
        {
            "course_name": "Machine Learning",
            "category": "Artificial Intelligence and Machine Learning",
            "difficulty": "Advanced",
            "duration_weeks": 20,
            "target_audience": "Data scientists and ML engineers building production AI systems",
            "learning_objectives": "Engineer gradient boosting ensembles, deep neural networks in PyTorch, NLP transformers, RAG pipelines, and MLOps monitoring.",
            "industry_domain": "Healthcare & Life Sciences",
            "num_modules": 8,
        },
        {
            "course_name": "Web Development",
            "category": "Web Development",
            "difficulty": "Beginner",
            "duration_weeks": 12,
            "target_audience": "Aspiring full-stack web developers and UI builders",
            "learning_objectives": "Build accessible HTML5/CSS3 layouts, interactive JavaScript apps, React components, REST APIs, and production deployments.",
            "industry_domain": "E-Commerce & Retail",
            "num_modules": 5,
        },
    ]
    for sample in samples:
        curr = gen.generate_curriculum(**sample)
        save_curriculum_json(curr)


def render_export_toolbar(
    curriculum: Dict[str, Any], key_prefix: str, show_save: bool = True
) -> None:
    """Render export download buttons (Markdown, PDF, Word, JSON) and optional Save button."""
    course = curriculum["course"]
    slug = slugify_filename(course["course_name"])
    gen = get_generator()

    col_count = 5 if show_save else 4
    cols = st.columns(col_count)

    with cols[0]:
        try:
            md_bytes = export_curriculum_markdown_bytes(curriculum, gen)
            st.download_button(
                "Markdown (.md)",
                data=md_bytes,
                file_name=f"{slug}.md",
                mime="text/markdown",
                icon=":material/markdown:",
                key=f"{key_prefix}_dl_md",
                width="stretch",
            )
        except Exception as exc:
            st.error(f"Markdown export error: {exc}", icon=":material/error:")

    with cols[1]:
        try:
            pdf_bytes = export_curriculum_pdf_bytes(curriculum)
            st.download_button(
                "PDF (.pdf)",
                data=pdf_bytes,
                file_name=f"{slug}.pdf",
                mime="application/pdf",
                icon=":material/picture_as_pdf:",
                key=f"{key_prefix}_dl_pdf",
                width="stretch",
            )
        except Exception as exc:
            st.error(f"PDF export error: {exc}", icon=":material/error:")

    with cols[2]:
        try:
            docx_bytes = export_curriculum_docx_bytes(curriculum)
            st.download_button(
                "Word (.docx)",
                data=docx_bytes,
                file_name=f"{slug}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                icon=":material/description:",
                key=f"{key_prefix}_dl_docx",
                width="stretch",
            )
        except Exception as exc:
            st.error(f"Word export error: {exc}", icon=":material/error:")

    with cols[3]:
        try:
            json_bytes = export_curriculum_json_bytes(curriculum)
            st.download_button(
                "JSON (.json)",
                data=json_bytes,
                file_name=f"{slug}.json",
                mime="application/json",
                icon=":material/data_object:",
                key=f"{key_prefix}_dl_json",
                width="stretch",
            )
        except Exception as exc:
            st.error(f"JSON export error: {exc}", icon=":material/error:")

    if show_save:
        with cols[4]:
            if st.button(
                "Save to library",
                type="primary",
                icon=":material/bookmark_add:",
                key=f"{key_prefix}_save_json",
                width="stretch",
            ):
                try:
                    saved_path = save_curriculum_json(curriculum)
                    curriculum["_file_path"] = str(saved_path)
                    curriculum["_file_name"] = saved_path.name
                    st.success(
                        f"Saved as {os.path.basename(saved_path)}",
                        icon=":material/check_circle:",
                    )
                except Exception as exc:
                    st.error(f"Save failed: {exc}", icon=":material/error:")


def render_curriculum_view(
    curriculum: Dict[str, Any], key_prefix: str = "preview", show_save: bool = True
) -> None:
    """Render the full structured SaaS preview for a generated or saved curriculum."""
    course = curriculum["course"]
    modules = curriculum.get("modules", [])
    stats = curriculum.get("statistics", {})
    culminating = curriculum.get("culminating_assessments", [])
    all_assessments = curriculum.get("all_assessments", [])

    # Course Header Card
    with st.container(border=True):
        diff = course["difficulty"]
        diff_color = DIFFICULTY_BADGE_COLORS.get(diff, "blue")
        st.markdown(
            f"### {course['course_name']}  "
            f":{diff_color}-badge[{diff}] "
            f":blue-badge[{course['category']}] "
            f":gray-badge[{course['industry_domain']}]"
        )
        st.markdown(course.get("course_description", ""))
        st.caption(
            f"ID: `{course.get('curriculum_id', 'N/A')}` · "
            f"Target audience: {course.get('target_audience', 'General')} · "
            f"Generated: {course.get('created_at', '')}"
        )
        if course.get("objectives_inferred"):
            st.info(
                "Learning objectives were left blank, so domain-aligned objectives were synthesized automatically via NLP.",
                icon=":material/auto_awesome:",
            )

    # Export Toolbar
    render_export_toolbar(curriculum, key_prefix=key_prefix, show_save=show_save)

    # Top KPI Metrics Row
    with st.grid(4, gap="medium"):
        st.metric(
            "Duration",
            f"{stats.get('total_duration_weeks', course['duration_weeks'])} wks",
            f"~{stats.get('total_estimated_hours', 0)} hrs total",
            border=True,
            height="stretch",
        )
        st.metric(
            "Modules",
            str(stats.get("total_modules", len(modules))),
            f"{stats.get('avg_topics_per_module', 0)} topics/mod",
            border=True,
            height="stretch",
        )
        st.metric(
            "Learning outcomes",
            str(stats.get("total_learning_outcomes", 0)),
            "6 Bloom levels",
            border=True,
            height="stretch",
        )
        st.metric(
            "Assessments",
            str(stats.get("total_assessments", len(all_assessments))),
            f"{stats.get('total_assessment_weight', 100)}% total weight",
            border=True,
            height="stretch",
        )

    # View Tabs (dynamic loading with on_change="rerun")
    tab_modules, tab_outcomes_assess, tab_prereqs, tab_markdown = st.tabs(
        [
            ":material/view_agenda: Syllabus & modules",
            ":material/assignment_turned_in: Assessments & Bloom's analytics",
            ":material/account_tree: Prerequisites & resources",
            ":material/code: Markdown preview",
        ],
        on_change="rerun",
    )

    if tab_modules.open:
        with tab_modules:
            expand_all = st.toggle(
                "Expand all modules",
                value=True,
                key=f"{key_prefix}_expand_all",
            )
            for mod in modules:
                header = (
                    f"Module {mod['module_number']}: {mod['title']} "
                    f"— {mod['week_label']} ({mod['estimated_hours']} hrs)"
                )
                with st.expander(header, expanded=expand_all):
                    st.caption(f"Focus: {mod.get('focus', '')}")
                    if mod.get("prerequisite_modules"):
                        st.markdown(
                            "**Prerequisite modules:** "
                            + ", ".join(mod["prerequisite_modules"])
                        )

                    col_topics, col_outcomes = st.columns([1, 1.35], gap="large")
                    with col_topics:
                        st.markdown("**Topics covered**")
                        for idx, topic in enumerate(mod.get("topics", []), start=1):
                            st.markdown(f"{idx}. {topic}")

                    with col_outcomes:
                        st.markdown("**Measurable learning outcomes**")
                        for out in mod.get("learning_outcomes", []):
                            b_lvl = out["bloom_level"]
                            b_col = BLOOM_BADGE_COLORS.get(b_lvl, "blue")
                            st.markdown(
                                f":{b_col}-badge[{b_lvl} · {out['action_verb'].capitalize()}] "
                                f"{out['statement']}"
                            )

                    if mod.get("assessments"):
                        st.markdown("**Module assessments**")
                        mod_a_rows = [
                            {
                                "Title": a["title"],
                                "Type": a["type"],
                                "Duration": a["duration"],
                                "Weight (%)": a["weight"],
                                "Description": a["description"],
                            }
                            for a in mod["assessments"]
                        ]
                        st.dataframe(
                            to_table(mod_a_rows),
                            hide_index=True,
                            column_config={
                                "Weight (%)": st.column_config.ProgressColumn(
                                    "Weight (%)",
                                    min_value=0,
                                    max_value=100,
                                    format="%d%%",
                                ),
                            },
                            alt=f"Assessments for Module {mod['module_number']}",
                        )

            if culminating:
                with st.container(border=True):
                    st.subheader(
                        "Culminating course assessments",
                        icon=":material/workspace_premium:",
                    )
                    for ca in culminating:
                        st.markdown(
                            f"**{ca['title']}** :violet-badge[{ca['type']}] "
                            f":blue-badge[{ca['duration']}] :green-badge[{ca['weight']}%]"
                        )
                        st.caption(ca["description"])

    if tab_outcomes_assess.open:
        with tab_outcomes_assess:
            col_left, col_right = st.columns(2, gap="medium")
            with col_left:
                with st.container(border=True):
                    st.markdown("**Bloom's Taxonomy distribution**")
                    bloom_rows = stats.get("bloom_distribution", [])
                    st.echarts_chart(
                        {
                            "tooltip": {"trigger": "axis"},
                            "dataset": {"source": to_table(bloom_rows)},
                            "xAxis": {"type": "category"},
                            "yAxis": {"type": "value", "name": "Outcomes"},
                            "series": [
                                {
                                    "type": "bar",
                                    "name": "Outcomes",
                                    "encode": {"x": "bloom_level", "y": "count"},
                                }
                            ],
                        },
                        height=300,
                        alt="Bar chart of learning outcomes across the six Bloom's Taxonomy cognitive levels",
                    )

            with col_right:
                with st.container(border=True):
                    st.markdown("**Assessment weight distribution (100% total)**")
                    assess_dist = stats.get("assessment_distribution", [])
                    st.echarts_chart(
                        {
                            "tooltip": {"trigger": "item", "formatter": "{b}: {c}% ({d}%)"},
                            "legend": {"bottom": 0},
                            "series": [
                                {
                                    "type": "pie",
                                    "radius": ["42%", "70%"],
                                    "data": [
                                        {"name": r["type"], "value": r["total_weight"]}
                                        for r in assess_dist
                                    ],
                                }
                            ],
                        },
                        height=300,
                        alt="Donut chart showing course assessment weight percentages adding up to 100%",
                    )

            with st.container(border=True):
                st.markdown("**Module schedule & workload breakdown**")
                breakdown_rows = stats.get("module_breakdown", [])
                st.dataframe(
                    to_table(breakdown_rows),
                    hide_index=True,
                    column_config={
                        "module_number": st.column_config.NumberColumn("Mod #", format="%d"),
                        "title": st.column_config.TextColumn("Module Title"),
                        "week_label": st.column_config.TextColumn("Schedule"),
                        "duration_weeks": st.column_config.NumberColumn("Weeks"),
                        "estimated_hours": st.column_config.NumberColumn("Hours"),
                        "topic_count": st.column_config.NumberColumn("Topics"),
                        "outcome_count": st.column_config.NumberColumn("Outcomes"),
                        "assessment_weight": st.column_config.ProgressColumn(
                            "Module Weight",
                            min_value=0,
                            max_value=100,
                            format="%d%%",
                        ),
                    },
                    alt="Module-by-module breakdown of duration, hours, topics, outcomes, and assessment weights",
                )

            with st.container(border=True):
                st.markdown("**Complete course assessment ledger**")
                ledger_rows = [
                    {
                        "Scope": a.get("scope_label", ""),
                        "Title": a["title"],
                        "Type": a["type"],
                        "Duration": a["duration"],
                        "Weight (%)": a["weight"],
                    }
                    for a in all_assessments
                ]
                st.dataframe(
                    to_table(ledger_rows),
                    hide_index=True,
                    column_config={
                        "Weight (%)": st.column_config.NumberColumn(
                            "Weight (%)", format="%d%%"
                        )
                    },
                    alt="Complete list of module and course assessments totaling 100%",
                )

    if tab_prereqs.open:
        with tab_prereqs:
            col_p, col_r = st.columns(2, gap="medium")
            with col_p:
                with st.container(border=True, height="stretch"):
                    st.markdown("**Prerequisites & entry expectations**")
                    for prereq in course.get("prerequisites", []):
                        st.markdown(f"- :material/check_circle: {prereq}")
                    st.markdown("**Core tools & technologies**")
                    st.markdown(
                        " ".join(
                            f":blue-badge[{tool}]"
                            for tool in course.get("tools_and_technologies", [])
                        )
                    )
                    st.markdown("**NLP-extracted key concepts**")
                    st.markdown(
                        " ".join(
                            f":violet-badge[{kw}]"
                            for kw in course.get("extracted_keywords", [])
                        )
                    )

            with col_r:
                with st.container(border=True, height="stretch"):
                    st.markdown("**Recommended learning resources**")
                    res_rows = course.get("recommended_resources", [])
                    if res_rows:
                        st.dataframe(
                            to_table(res_rows),
                            hide_index=True,
                            alt="Recommended books, documentation, and interactive labs for this course",
                        )
                    nlp_m = stats.get("nlp_metrics", {})
                    st.caption(
                        f"NLP Lexical Metrics — Unique concepts: {nlp_m.get('unique_concepts', 0)} · "
                        f"Total content tokens: {nlp_m.get('total_content_tokens', 0)} · "
                        f"Lexical diversity: {nlp_m.get('lexical_diversity', 0.0)}"
                    )

    if tab_markdown.open:
        with tab_markdown:
            gen = get_generator()
            md_content = gen.export_to_markdown(curriculum)
            st.code(md_content, language="markdown")
