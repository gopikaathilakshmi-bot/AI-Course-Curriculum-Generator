# AI Course Curriculum Generator

> **Data Alcott Systems — AI & Data Science Internship Project**  
> **Task ID:** `AI-EI-007` · **Student Code:** `DAS014256` · **Student Name:** Gopika V.  
> **Domain:** Educational Institution Solutions – Generative AI

---

## 1. Project Overview

The **AI Course Curriculum Generator** is a local, zero-API-cost EdTech SaaS application built with Python, Streamlit, NLTK, Jinja2, and Pandas. It empowers educators, instructional designers, and training teams to automatically generate comprehensive, academically rigorous, and industry-oriented course curricula from structured user requirements.

Unlike tools that depend on paid external LLM APIs, the system uses **intelligent template synthesis combined with NLTK natural language processing** (tokenization, POS tagging, lemmatization, keyword extraction, and cosine similarity deduplication), while exposing a clean `BaseLLMEnhancer` interface for optional future LLM integration.

---

## 2. Objectives

- Automate end-to-end syllabus design including course metadata, module breakdowns, topics, prerequisites, and recommended resources.
- Map every module's learning outcomes across all **6 Bloom's Taxonomy levels** (*Remember, Understand, Apply, Analyze, Evaluate, Create*) using measurable action verbs.
- Guarantee exact mathematical consistency:
  - Module durations always sum to the exact total course duration (even when not evenly divisible).
  - Assessment weights always sum to **100%** at the course level.
- Provide rich analytics dashboards and one-click exports in **Markdown (`.md`)**, **PDF (`.pdf`)**, **Word (`.docx`)**, and **JSON (`.json`)**.

---

## 3. Features

### Core Capabilities
- **Validated Course Input Form:** Course name, 8 categories (*Programming, Data Science, Web Development, Artificial Intelligence and Machine Learning, Cybersecurity, Cloud Computing, Database Management, Custom Course*), 3 difficulty levels (*Beginner, Intermediate, Advanced*), week duration, target audience, learning objectives, industry domain, and module count.
- **CurriculumGenerator Engine:** Separate modular class implementing `load_templates()`, `load_bloom_taxonomy()`, `load_assessment_types()`, `generate_topics()`, `generate_learning_outcomes()`, `generate_assessments()`, `generate_curriculum()`, `format_curriculum()`, `export_to_markdown()`, and `get_curriculum_statistics()`.
- **NLTK NLP Processor:** Extracts technical keyphrases from user objectives, matches `Custom Course` inputs to semantic blueprints via cosine similarity, and prevents duplicate or near-duplicate topics.
- **Bloom's Taxonomy Progression:** Generates measurable outcomes tailored to course difficulty and module progression across all six cognitive levels.
- **Balanced Assessment Engine:** Generates module-level Quizzes, Practical Assignments, Case Studies, and Mini Projects plus course-level Final Examinations and Capstone Projects totaling exactly 100%.
- **Multi-Page Streamlit SaaS UI:** Five dedicated views (`Dashboard`, `Generate Curriculum`, `Generated Curricula`, `Curriculum Analytics`, `About Project`) with Apache ECharts visualizations and light/dark theme support.

### Bonus Features
- Industry-specific contextualization (Healthcare, FinTech, E-Commerce, EdTech, Manufacturing/IoT, Cybersecurity, Media/Telecom, General Tech, or custom domains).
- Prerequisite mapping (entry requirements + module-to-module dependencies + tools).
- Curated recommended learning resources per domain and difficulty.
- Live curriculum preview with expandable modules and Markdown source preview.
- Persistent JSON library with full-text search, category/difficulty filters, and safe deletion.
- Professional multi-format exports: **Markdown**, **ReportLab PDF**, **python-docx Word**, and **JSON**.

---

## 4. Technologies Used

| Layer | Technologies |
| :--- | :--- |
| **Language** | Python 3.10+ |
| **Frontend & Visualization** | Streamlit (`st.navigation`, `st.Page`, `st.echarts_chart`) |
| **NLP Processing** | NLTK (`word_tokenize`, `pos_tag`, `WordNetLemmatizer`, stopwords) + Cosine Similarity |
| **Templating** | Jinja2 |
| **Data Processing** | Pandas & PyArrow |
| **Document Exports** | ReportLab (PDF), `python-docx` (Word), JSON, Markdown |
| **Testing** | `pytest` & Streamlit `AppTest` |

---

## 5. Project Folder Structure

```text
AI-Course-Curriculum-Generator/
├── .streamlit/
│   └── config.toml                # Dual light/dark EdTech SaaS theme
├── app.py                         # Main Streamlit multipage entrypoint
├── app_pages/
│   ├── dashboard.py               # 1. Dashboard overview & KPIs
│   ├── generate.py                # 2. Course input form & live generator
│   ├── saved_curricula.py         # 3. Searchable curriculum history & exports
│   ├── analytics.py               # 4. Bloom's, workload & portfolio ECharts analytics
│   └── about.py                   # 5. Internship metadata & architecture
├── curriculum_generator.py        # CurriculumGenerator core engine
├── nlp_processor.py               # NLTK keyword extraction & semantic deduplication
├── templates.py                   # Jinja2 templates for Markdown & summaries
├── export_utils.py                # JSON library, PDF, Word, and Markdown exporters
├── ui_helpers.py                  # Shared UI components & caching helpers
├── data/
│   └── curriculum_templates.json  # Curated domain, Bloom & assessment knowledge base
├── generated_curriculum/          # Saved JSON curricula
├── assets/
│   └── logo.svg                   # Brand vector logo
├── screenshots/                   # Captured application screenshots
├── reports/
│   └── Project_Report.docx        # Internship 1–2 page summary report
├── tests/
│   ├── test_engine.py             # Backend unit & sample course tests
│   └── test_app.py                # Streamlit AppTest multipage UI tests
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 6. Installation & Execution Instructions

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/AI-Course-Curriculum-Generator.git
cd AI-Course-Curriculum-Generator
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

*(Optional first-time NLTK corpora download — the app also includes offline fallbacks):*
```bash
python -c "import nltk; [nltk.download(p) for p in ['punkt', 'punkt_tab', 'stopwords', 'wordnet', 'averaged_perceptron_tagger_eng']]"
```

### 4. Run the Streamlit application
```bash
streamlit run app.py
```

### 5. Run the automated test suite
```bash
python -m pytest tests/ -v
```

---

## 7. Sample Inputs & Verified Outputs

The engine has been verified against the four core benchmark courses:

| Sample Course | Category | Difficulty | Duration | Modules | Schedule Split | Total Assessment Weight |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Python Programming** | Programming | Beginner | 12 weeks | 6 | 2w per module (sum = 12w) | 100% |
| **Data Science with Python** | Data Science | Intermediate | 16 weeks | 7 | `[2, 2, 2, 2, 2, 3, 3]` (sum = 16w) | 100% |
| **Machine Learning** | AI & Machine Learning | Advanced | 20 weeks | 8 | `[2, 2, 2, 2, 3, 3, 3, 3]` (sum = 20w) | 100% |
| **Web Development** | Web Development | Beginner | 12 weeks | 5 | `[2, 2, 2, 3, 3]` (sum = 12w) | 100% |

---

## 8. Screenshots

Save captured screenshots in the [`screenshots/`](screenshots/) directory following this checklist:
1. `screenshots/01_dashboard.png` — Portfolio KPIs, category distribution, and recent curricula
2. `screenshots/02_generate_form.png` — Course specification form and quick-start presets
3. `screenshots/03_curriculum_preview.png` — Expandable modules, Bloom's Taxonomy badges, and export toolbar
4. `screenshots/04_saved_curricula.png` — Searchable curriculum library with filters and export controls
5. `screenshots/05_curriculum_analytics.png` — Module workload dual-axis chart and Bloom's radar chart

---

## 9. Future Enhancements

- **Optional LLM Adapter (`BaseLLMEnhancer`):** Plug in local (Ollama) or cloud LLMs to rewrite case studies and generate custom quiz questions.
- **LMS Export Formats:** Add SCORM / Canvas Common Cartridge / Google Classroom syllabus exports.
- **Multi-Language Localization:** Support regional and international academic standards (ECTS credits, NBA/ABET outcome mapping).
- **Collaborative Review Mode:** Instructor annotation, version diffing, and peer approval workflows.

---

## 10. Author & Internship Information

- **Author:** Gopika V.
- **Student Code:** `DAS014256`
- **Internship Organization:** Data Alcott Systems
- **Task ID:** `AI-EI-007`
- **Task Reference:** Data Alcott Systems Internship Portal — Task `AI-EI-007` (*AI Course Curriculum Generator*)
