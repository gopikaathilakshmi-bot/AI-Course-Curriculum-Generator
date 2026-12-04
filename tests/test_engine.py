"""Unit and integration tests for CurriculumGenerator, NLPProcessor, and export_utils."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from curriculum_generator import CurriculumGenerator, CurriculumValidationError
from export_utils import (
    delete_saved_curriculum,
    export_curriculum_docx_bytes,
    export_curriculum_json_bytes,
    export_curriculum_markdown_bytes,
    export_curriculum_pdf_bytes,
    load_saved_curricula,
    save_curriculum_json,
)
from nlp_processor import NLPProcessor


@pytest.fixture(scope="module")
def generator() -> CurriculumGenerator:
    return CurriculumGenerator()


REQUIRED_SAMPLE_COURSES = [
    {
        "course_name": "Python Programming",
        "category": "Programming",
        "difficulty": "Beginner",
        "duration_weeks": 12,
        "target_audience": "First-year engineering students and aspiring developers",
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
        "num_modules": 7,  # Non-divisible: 16 weeks / 7 modules
    },
    {
        "course_name": "Machine Learning",
        "category": "Artificial Intelligence and Machine Learning",
        "difficulty": "Advanced",
        "duration_weeks": 20,
        "target_audience": "Data scientists and ML engineers building production AI systems",
        "learning_objectives": "Engineer gradient boosting ensembles, deep neural networks in PyTorch, NLP transformers, RAG pipelines, and MLOps monitoring.",
        "industry_domain": "Healthcare & Life Sciences",
        "num_modules": 8,  # Non-divisible: 20 weeks / 8 modules
    },
    {
        "course_name": "Web Development",
        "category": "Web Development",
        "difficulty": "Beginner",
        "duration_weeks": 12,
        "target_audience": "Aspiring full-stack web developers and UI builders",
        "learning_objectives": "Build accessible HTML5/CSS3 layouts, interactive JavaScript apps, React components, REST APIs, and production deployments.",
        "industry_domain": "E-Commerce & Retail",
        "num_modules": 5,  # Non-divisible: 12 weeks / 5 modules
    },
]


@pytest.mark.parametrize("params", REQUIRED_SAMPLE_COURSES)
def test_required_sample_courses(generator: CurriculumGenerator, params: dict, tmp_path: Path):
    curriculum = generator.generate_curriculum(**params)

    # Core structure
    assert curriculum["course"]["course_name"] == params["course_name"]
    assert len(curriculum["modules"]) == params["num_modules"]

    # Duration sum exactness (including non-divisible cases 16/7, 20/8, 12/5)
    total_weeks = sum(m["duration_weeks"] for m in curriculum["modules"])
    assert total_weeks == pytest.approx(params["duration_weeks"], abs=1e-6)

    # No duplicate or empty topics
    all_topics = [t for m in curriculum["modules"] for t in m["topics"]]
    assert all(isinstance(t, str) and len(t.strip()) > 0 for t in all_topics)
    assert len(all_topics) == len({t.lower() for t in all_topics})

    # Measurable Bloom's outcomes
    valid_bloom = {"Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"}
    for mod in curriculum["modules"]:
        assert len(mod["learning_outcomes"]) >= 3
        for outcome in mod["learning_outcomes"]:
            assert outcome["bloom_level"] in valid_bloom
            assert outcome["action_verb"]
            assert outcome["statement"].startswith("By the end of this module")

    # Assessments sum to exactly 100%
    all_assessments = curriculum["all_assessments"]
    assert len(all_assessments) > 0
    assert sum(a["weight"] for a in all_assessments) == 100

    # Statistics
    stats = generator.get_curriculum_statistics(curriculum)
    assert stats["total_modules"] == params["num_modules"]
    assert stats["total_topics"] == len(all_topics)
    assert stats["total_assessment_weight"] == 100
    assert len(stats["bloom_distribution"]) == 6

    # Export formats & JSON save/load
    md = generator.export_to_markdown(curriculum)
    assert params["course_name"] in md
    assert "Bloom's Taxonomy" in md

    json_bytes = export_curriculum_json_bytes(curriculum)
    parsed = json.loads(json_bytes.decode("utf-8"))
    assert parsed["course"]["course_name"] == params["course_name"]

    md_bytes = export_curriculum_markdown_bytes(curriculum, generator)
    assert len(md_bytes) > 500

    pdf_bytes = export_curriculum_pdf_bytes(curriculum)
    assert pdf_bytes.startswith(b"%PDF")

    docx_bytes = export_curriculum_docx_bytes(curriculum)
    assert docx_bytes[:2] == b"PK"  # DOCX is a ZIP archive

    saved_path = save_curriculum_json(curriculum, storage_dir=tmp_path)
    assert saved_path.exists()
    loaded = load_saved_curricula(storage_dir=tmp_path)
    assert len(loaded) == 1
    assert delete_saved_curriculum(saved_path, storage_dir=tmp_path) is True


def test_custom_course_and_empty_objectives(generator: CurriculumGenerator):
    curriculum = generator.generate_curriculum(
        course_name="Quantum Financial Risk Analytics",
        category="Custom Course",
        difficulty="Intermediate",
        duration_weeks=10,
        target_audience="",
        learning_objectives="",
        industry_domain="FinTech & Banking",
        num_modules=4,
    )
    assert curriculum["course"]["objectives_inferred"] is True
    assert len(curriculum["modules"]) == 4
    assert sum(m["duration_weeks"] for m in curriculum["modules"]) == 10
    assert sum(a["weight"] for a in curriculum["all_assessments"]) == 100


def test_compressed_duration_more_modules_than_weeks(generator: CurriculumGenerator):
    curriculum = generator.generate_curriculum(
        course_name="Cloud Security Bootcamp",
        category="Cybersecurity",
        difficulty="Intermediate",
        duration_weeks=4,
        target_audience="Cloud engineers",
        learning_objectives="Secure IAM, Kubernetes, and SIEM alerts.",
        industry_domain="Cybersecurity & Defense",
        num_modules=6,
    )
    assert sum(m["duration_weeks"] for m in curriculum["modules"]) == pytest.approx(4, abs=1e-6)
    assert sum(a["weight"] for a in curriculum["all_assessments"]) == 100


def test_validation_errors(generator: CurriculumGenerator):
    with pytest.raises(CurriculumValidationError):
        generator.generate_curriculum("", "Programming", "Beginner", 12)
    with pytest.raises(CurriculumValidationError):
        generator.generate_curriculum("Valid Course", "InvalidCat", "Beginner", 12)
    with pytest.raises(CurriculumValidationError):
        generator.generate_curriculum("Valid Course", "Programming", "Expert", 12)
    with pytest.raises(CurriculumValidationError):
        generator.generate_curriculum("Valid Course", "Programming", "Beginner", 0)
    with pytest.raises(CurriculumValidationError):
        generator.generate_curriculum("Valid Course", "Programming", "Beginner", 12, num_modules=0)


def test_nlp_processor():
    nlp = NLPProcessor()
    kws = nlp.extract_keywords("Build machine learning models with Python, scikit-learn, and NLP pipelines.")
    assert len(kws) > 0
    deduped = nlp.deduplicate_topics(["Intro to Python", "Intro to Python", "Introduction to Python", "Functions & Scope"])
    assert len(deduped) == 2
