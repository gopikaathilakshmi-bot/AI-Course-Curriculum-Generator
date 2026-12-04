"""Generate Curriculum page with validated input form, quick presets, and live preview."""

from __future__ import annotations

import streamlit as st

from curriculum_generator import (
    VALID_CATEGORIES,
    VALID_DIFFICULTIES,
    CurriculumValidationError,
)
from export_utils import save_curriculum_json
from ui_helpers import get_generator, render_curriculum_view

INDUSTRY_OPTIONS = [
    "General Technology & Software",
    "Healthcare & Life Sciences",
    "FinTech & Banking",
    "E-Commerce & Retail",
    "Education & EdTech",
    "Manufacturing & IoT",
    "Cybersecurity & Defense",
    "Media, Entertainment & Telecom",
]

SAMPLE_PRESETS = {
    "Python Programming (Beginner · 12w)": {
        "course_name": "Python Programming",
        "category": "Programming",
        "difficulty": "Beginner",
        "duration_weeks": 12,
        "target_audience": "First-year engineering students and aspiring software developers",
        "learning_objectives": "Master Python syntax, control flow, functions, data structures, OOP, file handling, and automated testing with pytest.",
        "industry_domain": "General Technology & Software",
        "num_modules": 6,
    },
    "Data Science with Python (Intermediate · 16w)": {
        "course_name": "Data Science with Python",
        "category": "Data Science",
        "difficulty": "Intermediate",
        "duration_weeks": 16,
        "target_audience": "Junior analysts and developers transitioning into applied data science",
        "learning_objectives": "Build vectorized NumPy workflows, Pandas data pipelines, hypothesis tests, A/B experiments, and executive BI dashboards.",
        "industry_domain": "FinTech & Banking",
        "num_modules": 7,
    },
    "Machine Learning (Advanced · 20w)": {
        "course_name": "Machine Learning",
        "category": "Artificial Intelligence and Machine Learning",
        "difficulty": "Advanced",
        "duration_weeks": 20,
        "target_audience": "Practicing data scientists and ML engineers building production AI systems",
        "learning_objectives": "Architect gradient boosting ensembles, deep neural networks in PyTorch, NLP transformers, RAG systems, and MLOps drift monitoring.",
        "industry_domain": "Healthcare & Life Sciences",
        "num_modules": 8,
    },
    "Web Development (Beginner · 12w)": {
        "course_name": "Web Development",
        "category": "Web Development",
        "difficulty": "Beginner",
        "duration_weeks": 12,
        "target_audience": "Aspiring full-stack web developers and UI/UX builders",
        "learning_objectives": "Build semantic accessible HTML5/CSS3 layouts, modern JavaScript apps, React components, REST APIs, and production deployments.",
        "industry_domain": "E-Commerce & Retail",
        "num_modules": 5,
    },
}

st.title("Generate course curriculum", icon=":material/auto_awesome:")
st.caption(
    "Configure course parameters below. Our local NLP + template engine validates inputs, "
    "aligns Bloom's Taxonomy outcomes, balances assessment weights to 100%, and produces export-ready syllabi."
)

# Initialize form state defaults once
form_defaults = {
    "gen_course_name": "Python Programming",
    "gen_category": "Programming",
    "gen_difficulty": "Beginner",
    "gen_duration_weeks": 12,
    "gen_num_modules": 6,
    "gen_target_audience": "First-year engineering students and aspiring developers",
    "gen_industry": "General Technology & Software",
    "gen_objectives": "Master Python syntax, control flow, functions, data structures, OOP, file handling, and unit testing.",
    "gen_auto_save": True,
}
for k, v in form_defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# Quick-load preset pills
with st.container(border=True):
    st.markdown("**Quick-start sample templates** *(optional)*")
    chosen_preset = st.pills(
        "Sample course presets",
        list(SAMPLE_PRESETS.keys()),
        label_visibility="collapsed",
        key="sample_preset_pills",
    )
    if chosen_preset and st.button(
        f"Load '{chosen_preset}' into form",
        icon=":material/bolt:",
        key="load_preset_btn",
    ):
        preset = SAMPLE_PRESETS[chosen_preset]
        st.session_state.gen_course_name = preset["course_name"]
        st.session_state.gen_category = preset["category"]
        st.session_state.gen_difficulty = preset["difficulty"]
        st.session_state.gen_duration_weeks = preset["duration_weeks"]
        st.session_state.gen_num_modules = preset["num_modules"]
        st.session_state.gen_target_audience = preset["target_audience"]
        st.session_state.gen_industry = preset["industry_domain"]
        st.session_state.gen_objectives = preset["learning_objectives"]
        st.rerun()

# Main Curriculum Input Form
with st.form("curriculum_generator_form"):
    st.subheader("Course specification", icon=":material/edit_note:")

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        course_name = st.text_input(
            "Course name",
            key="gen_course_name",
            max_chars=150,
            placeholder="e.g., Applied Natural Language Processing",
            help="Required. Enter a clear academic or industry course title.",
        )
        category = st.selectbox(
            "Course category",
            options=VALID_CATEGORIES,
            key="gen_category",
            help="Select a core domain or 'Custom Course' for NLP-guided semantic synthesis.",
        )
        difficulty = st.segmented_control(
            "Difficulty level",
            options=VALID_DIFFICULTIES,
            key="gen_difficulty",
            required=True,
        )
        target_audience = st.text_input(
            "Target audience",
            key="gen_target_audience",
            placeholder="e.g., Computer science undergraduates, working data analysts",
        )

    with col2:
        duration_weeks = st.number_input(
            "Course duration (weeks)",
            min_value=1,
            max_value=104,
            step=1,
            key="gen_duration_weeks",
            help="Total weeks (1–104). Module schedules automatically sum to this exact duration.",
        )
        num_modules = st.number_input(
            "Number of modules",
            min_value=1,
            max_value=24,
            step=1,
            key="gen_num_modules",
            help="Between 1 and 24 modules.",
        )
        industry_domain = st.selectbox(
            "Industry domain",
            options=INDUSTRY_OPTIONS,
            accept_new_options=True,
            key="gen_industry",
            help="Choose an industry or type your own domain for tailored projects & case studies.",
        )
        auto_save = st.checkbox(
            "Automatically save generated curriculum to library (JSON)",
            key="gen_auto_save",
        )

    learning_objectives = st.text_area(
        "Learning objectives",
        key="gen_objectives",
        height=110,
        placeholder="Describe key skills, tools, or outcomes learners should achieve (one per line or comma-separated). Leave blank to auto-infer via NLP.",
    )

    submitted = st.form_submit_button(
        "Generate curriculum",
        type="primary",
        icon=":material/auto_awesome:",
        width="stretch",
    )

if submitted:
    gen = get_generator()
    try:
        with st.status("Generating curriculum...", expanded=True) as status:
            st.write("Validating course parameters and schedule constraints...")
            st.write("Extracting NLP keywords and mapping Bloom's Taxonomy levels...")
            curriculum = gen.generate_curriculum(
                course_name=course_name,
                category=category,
                difficulty=difficulty or "Beginner",
                duration_weeks=int(duration_weeks),
                target_audience=target_audience,
                learning_objectives=learning_objectives,
                industry_domain=industry_domain or "General Technology & Software",
                num_modules=int(num_modules),
            )
            if auto_save:
                st.write("Saving validated JSON to curriculum library...")
                saved_path = save_curriculum_json(curriculum)
                curriculum["_file_path"] = str(saved_path)
                curriculum["_file_name"] = saved_path.name
            st.session_state.active_curriculum = curriculum
            status.update(
                label="Curriculum generated successfully!",
                state="complete",
                expanded=False,
            )
        st.success(
            f"Generated **{curriculum['course']['course_name']}** "
            f"({curriculum['statistics']['total_modules']} modules · "
            f"{curriculum['statistics']['total_topics']} topics · "
            f"{curriculum['statistics']['total_assessment_weight']}% balanced assessments).",
            icon=":material/check_circle:",
        )
    except CurriculumValidationError as exc:
        st.error(f"Input validation error: {exc}", icon=":material/warning:")
    except Exception as exc:
        st.error(f"Unexpected generation error: {exc}", icon=":material/error:")

# Render Active Generated Curriculum
if st.session_state.active_curriculum is not None:
    st.space("small")
    render_curriculum_view(
        st.session_state.active_curriculum,
        key_prefix="gen_preview",
        show_save=True,
    )
