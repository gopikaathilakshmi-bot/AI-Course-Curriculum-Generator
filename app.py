"""Main Streamlit entrypoint for the AI Course Curriculum Generator.

Configures multi-page navigation via st.navigation / st.Page, initializes shared
session state, seeds reference curricula on first launch, and renders sidebar metadata.
"""

from __future__ import annotations

import streamlit as st

from ui_helpers import ensure_sample_curricula

st.set_page_config(
    page_icon=":material/school:",
    layout="wide",
)

# Initialize shared session state once per user session
if "active_curriculum" not in st.session_state:
    st.session_state.active_curriculum = None
if "samples_seeded" not in st.session_state:
    ensure_sample_curricula()
    st.session_state.samples_seeded = True

st.logo("assets/logo.svg")

pages = [
    st.Page(
        "app_pages/dashboard.py",
        title="Dashboard",
        icon=":material/dashboard:",
        default=True,
        help=(
            "Executive overview of generated curricula, key portfolio metrics, "
            "category distribution, and quick-launch sample templates."
        ),
    ),
    st.Page(
        "app_pages/generate.py",
        title="Generate curriculum",
        icon=":material/auto_awesome:",
        help=(
            "Create a customized academic or industry curriculum using NLP keyword "
            "extraction, Bloom's Taxonomy mapping, and automated assessment balancing."
        ),
    ),
    st.Page(
        "app_pages/saved_curricula.py",
        title="Generated curricula",
        icon=":material/folder_managed:",
        help=(
            "Search, filter, preview, export (Markdown, PDF, Word, JSON), and manage "
            "all saved course curricula."
        ),
    ),
    st.Page(
        "app_pages/analytics.py",
        title="Curriculum analytics",
        icon=":material/analytics:",
        help=(
            "Analyze Bloom's Taxonomy coverage, module duration pacing, assessment weights, "
            "and NLP lexical richness across curricula."
        ),
    ),
]

page = st.navigation(pages, position="sidebar")

with st.sidebar:
    with st.container(border=True):
        st.markdown("**Data Alcott Systems**")
        st.caption("Task ID: `AI-EI-007`")
        st.caption("Student: Gopika V. (`DAS014256`)")
        st.caption("Mode: Local NLP + Jinja2 Engine (Zero API keys required)")

page.run()
