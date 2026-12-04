"""Curriculum Analytics page with interactive ECharts visualizations and workload tables."""

from __future__ import annotations

import streamlit as st

from ui_helpers import load_curricula_cached, to_table

st.title("Curriculum analytics", icon=":material/analytics:")
st.caption(
    "Deep-dive cognitive balance, module pacing, assessment rigor, and NLP concept density."
)

curricula = load_curricula_cached()
if not curricula:
    st.info(
        "Generate at least one curriculum to explore analytics.",
        icon=":material/info:",
    )
    st.stop()

scope = st.segmented_control(
    "Analysis scope",
    ["Single curriculum", "Portfolio comparison"],
    default="Single curriculum",
    required=True,
    key="analytics_scope",
)

if scope == "Single curriculum":
    labels = [
        f"{c['course']['course_name']} ({c['course']['difficulty']} · {c['course']['duration_weeks']}w)"
        for c in curricula
    ]
    idx = st.selectbox(
        "Select curriculum",
        options=list(range(len(curricula))),
        format_func=lambda i: labels[i],
        key="analytics_single_idx",
    )
    curr = curricula[idx]
    course = curr["course"]
    stats = curr["statistics"]
    nlp_m = stats.get("nlp_metrics", {})

    with st.grid(4, gap="medium"):
        st.metric(
            "Total study hours",
            f"{stats['total_estimated_hours']} hrs",
            f"{course.get('hours_per_week', 6)} hrs/wk",
            border=True,
            height="stretch",
        )
        st.metric(
            "Unique NLP concepts",
            str(nlp_m.get("unique_concepts", 0)),
            f"Diversity: {nlp_m.get('lexical_diversity', 0.0)}",
            border=True,
            height="stretch",
        )
        st.metric(
            "Avg topics / module",
            str(stats["avg_topics_per_module"]),
            f"{stats['total_topics']} total",
            border=True,
            height="stretch",
        )
        st.metric(
            "Assessment sum",
            f"{stats['total_assessment_weight']}%",
            f"{stats['total_assessments']} items",
            border=True,
            height="stretch",
        )

    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        with st.container(border=True):
            st.subheader("Module workload & pacing", icon=":material/schedule:")
            mod_rows = stats["module_breakdown"]
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis"},
                    "legend": {"top": 0},
                    "dataset": {"source": to_table(mod_rows)},
                    "xAxis": {"type": "category", "name": "Module"},
                    "yAxis": [
                        {"type": "value", "name": "Hours"},
                        {"type": "value", "name": "Weight (%)"},
                    ],
                    "series": [
                        {
                            "type": "bar",
                            "name": "Estimated Hours",
                            "encode": {"x": "module_number", "y": "estimated_hours"},
                        },
                        {
                            "type": "line",
                            "name": "Assessment Weight (%)",
                            "yAxisIndex": 1,
                            "encode": {"x": "module_number", "y": "assessment_weight"},
                        },
                    ],
                },
                height=320,
                alt="Dual-axis chart comparing estimated hours and assessment weight across modules",
            )

    with col_b:
        with st.container(border=True):
            st.subheader("Bloom's cognitive profile", icon=":material/psychology:")
            bloom_rows = stats["bloom_distribution"]
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "item"},
                    "radar": {
                        "indicator": [
                            {"name": r["bloom_level"], "max": max(1, max(x["count"] for x in bloom_rows) + 2)}
                            for r in bloom_rows
                        ]
                    },
                    "series": [
                        {
                            "type": "radar",
                            "data": [
                                {
                                    "value": [r["count"] for r in bloom_rows],
                                    "name": course["course_name"],
                                    "areaStyle": {"opacity": 0.25},
                                }
                            ],
                        }
                    ],
                },
                height=320,
                alt="Radar chart showing outcome coverage across the six Bloom's Taxonomy levels",
            )

    with st.container(border=True):
        st.subheader("Module metrics table", icon=":material/table_chart:")
        st.dataframe(
            to_table(stats["module_breakdown"]),
            hide_index=True,
            alt="Detailed per-module statistics for the selected curriculum",
        )

else:
    # Portfolio Comparison
    comp_rows = []
    for c in curricula:
        course = c["course"]
        st_data = c["statistics"]
        comp_rows.append(
            {
                "Course": course["course_name"],
                "Difficulty": course["difficulty"],
                "Weeks": st_data["total_duration_weeks"],
                "Hours": st_data["total_estimated_hours"],
                "Modules": st_data["total_modules"],
                "Topics": st_data["total_topics"],
                "Outcomes": st_data["total_learning_outcomes"],
                "Unique Concepts": st_data["nlp_metrics"]["unique_concepts"],
            }
        )

    with st.container(border=True):
        st.subheader("Cross-course comparison", icon=":material/compare:")
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis"},
                "legend": {"top": 0},
                "dataset": {"source": to_table(comp_rows)},
                "xAxis": {"type": "category", "axisLabel": {"rotate": 15}},
                "yAxis": {"type": "value"},
                "series": [
                    {"type": "bar", "name": "Topics", "encode": {"x": "Course", "y": "Topics"}},
                    {"type": "bar", "name": "Outcomes", "encode": {"x": "Course", "y": "Outcomes"}},
                    {"type": "bar", "name": "Unique Concepts", "encode": {"x": "Course", "y": "Unique Concepts"}},
                ],
            },
            height=340,
            alt="Grouped bar chart comparing topics, outcomes, and unique NLP concepts across all saved curricula",
        )

    with st.container(border=True):
        st.subheader("Portfolio summary ledger", icon=":material/table_view:")
        st.dataframe(
            to_table(comp_rows),
            hide_index=True,
            alt="Portfolio-wide comparison table of all saved curricula",
        )
