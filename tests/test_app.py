"""Streamlit AppTest end-to-end UI tests for all 4 pages and interactive flows."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_dashboard_loads_and_seeds_samples():
    at = AppTest.from_file(APP_PATH, default_timeout=20).run()
    assert not at.exception
    assert len(at.metric) >= 4
    assert len(at.dataframe) >= 1
    assert len(at.echarts_chart) >= 2


def test_generate_curriculum_page_submission():
    at = AppTest.from_file(APP_PATH, default_timeout=20).run()
    at.switch_page("app_pages/generate.py").run()
    assert not at.exception

    # Update form fields and submit
    at.text_input(key="gen_course_name").set_value("Applied Python for FinTech")
    at.number_input(key="gen_duration_weeks").set_value(10)
    at.number_input(key="gen_num_modules").set_value(4)
    at.checkbox(key="gen_auto_save").set_value(False)
    at.form_submit_button[0].click().run(timeout=20)

    assert not at.exception
    assert at.success
    assert at.session_state["active_curriculum"] is not None
    curr = at.session_state["active_curriculum"]
    assert curr["course"]["course_name"] == "Applied Python for FinTech"
    assert sum(m["duration_weeks"] for m in curr["modules"]) == 10
    assert sum(a["weight"] for a in curr["all_assessments"]) == 100


def test_generate_curriculum_validation_error():
    at = AppTest.from_file(APP_PATH, default_timeout=20).run()
    at.switch_page("app_pages/generate.py").run()
    at.text_input(key="gen_course_name").set_value(" ")
    at.form_submit_button[0].click().run(timeout=20)

    assert not at.exception
    assert at.error


def test_generated_curricula_search_and_filter():
    at = AppTest.from_file(APP_PATH, default_timeout=20).run()
    at.switch_page("app_pages/saved_curricula.py").run()
    assert not at.exception
    assert len(at.dataframe) >= 1

    at.text_input(key="lib_search").set_value("Machine Learning").run(timeout=20)
    assert not at.exception
    assert len(at.dataframe) >= 1


def test_analytics_page():
    at = AppTest.from_file(APP_PATH, default_timeout=20).run()
    at.switch_page("app_pages/analytics.py").run()
    assert not at.exception
    assert len(at.echarts_chart) >= 2

    at.segmented_control(key="analytics_scope").set_value("Portfolio comparison").run(timeout=20)
    assert not at.exception
    assert len(at.echarts_chart) >= 1
