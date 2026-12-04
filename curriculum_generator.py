"""Core Curriculum Generation Engine for the AI Course Curriculum Generator.

Implements the CurriculumGenerator class with template loading, Bloom's Taxonomy
mapping, NLTK-driven topic synthesis, exact duration & 100% assessment weight
allocation, curriculum statistics, Markdown export via Jinja2, and an extensible
hook for optional future LLM enrichment.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

try:
    import pandas as pd
except Exception:  # pragma: no cover - fallback if pandas binary is restricted
    pd = None

from nlp_processor import NLPProcessor
from templates import CurriculumTemplateRenderer

VALID_CATEGORIES = [
    "Programming",
    "Data Science",
    "Web Development",
    "Artificial Intelligence and Machine Learning",
    "Cybersecurity",
    "Cloud Computing",
    "Database Management",
    "Custom Course",
]

VALID_DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]

HOURS_PER_WEEK_BY_DIFFICULTY = {
    "Beginner": 5,
    "Intermediate": 7,
    "Advanced": 9,
}


class BaseLLMEnhancer(Protocol):
    """Optional interface for future LLM-powered curriculum enrichment."""

    def enhance_curriculum(self, curriculum: Dict[str, Any]) -> Dict[str, Any]:
        """Return an enriched copy of the generated curriculum dictionary."""
        ...


class CurriculumValidationError(ValueError):
    """Raised when user inputs fail validation prior to curriculum generation."""


class CurriculumGenerator:
    """Intelligent local curriculum generator powered by templates, Pandas, Jinja2, and NLTK."""

    def __init__(
        self,
        template_path: Optional[str | Path] = None,
        nlp_processor: Optional[NLPProcessor] = None,
        llm_enhancer: Optional[BaseLLMEnhancer] = None,
    ) -> None:
        base_dir = Path(__file__).resolve().parent
        self.template_path = (
            Path(template_path)
            if template_path
            else base_dir / "data" / "curriculum_templates.json"
        )
        self.nlp = nlp_processor or NLPProcessor()
        self.renderer = CurriculumTemplateRenderer()
        self.llm_enhancer = llm_enhancer

        self._templates: Dict[str, Any] = {}
        self._bloom_taxonomy: Dict[str, Any] = {}
        self._assessment_types: Dict[str, Any] = {}

        self.load_templates()
        self.load_bloom_taxonomy()
        self.load_assessment_types()

    # ------------------------------------------------------------------
    # Required Loader Methods
    # ------------------------------------------------------------------
    def load_templates(self) -> Dict[str, Any]:
        """Load domain, industry, and module blueprints from curriculum_templates.json."""
        if not self.template_path.exists():
            raise FileNotFoundError(
                f"Curriculum templates file not found at: {self.template_path}"
            )
        try:
            with self.template_path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Invalid JSON in curriculum templates file ({self.template_path}): {exc}"
            ) from exc

        if "categories" not in data or "bloom_taxonomy" not in data:
            raise ValueError(
                "Curriculum templates JSON is missing required 'categories' or 'bloom_taxonomy' keys."
            )
        self._templates = data
        return self._templates

    def load_bloom_taxonomy(self) -> Dict[str, Any]:
        """Load all six Bloom's Taxonomy levels, action verbs, and difficulty weights."""
        if not self._templates:
            self.load_templates()
        self._bloom_taxonomy = self._templates.get("bloom_taxonomy", {})
        expected_levels = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
        missing = [lvl for lvl in expected_levels if lvl not in self._bloom_taxonomy]
        if missing:
            raise ValueError(f"Bloom's Taxonomy missing required levels: {missing}")
        return self._bloom_taxonomy

    def load_assessment_types(self) -> Dict[str, Any]:
        """Load assessment type definitions, durations, and templates."""
        if not self._templates:
            self.load_templates()
        self._assessment_types = self._templates.get("assessment_types", {})
        return self._assessment_types

    # ------------------------------------------------------------------
    # Validation Helpers
    # ------------------------------------------------------------------
    def validate_inputs(
        self,
        course_name: str,
        category: str,
        difficulty: str,
        duration_weeks: int,
        target_audience: str,
        learning_objectives: str,
        industry_domain: str,
        num_modules: int,
    ) -> Dict[str, Any]:
        """Validate and normalize all curriculum generation inputs."""
        clean_name = re.sub(r"\s+", " ", (course_name or "").strip())
        if len(clean_name) < 2:
            raise CurriculumValidationError(
                "Course Name must contain at least 2 non-whitespace characters."
            )
        if len(clean_name) > 150:
            raise CurriculumValidationError(
                "Course Name must be 150 characters or fewer."
            )

        clean_category = (category or "").strip()
        if clean_category not in VALID_CATEGORIES:
            raise CurriculumValidationError(
                f"Invalid Course Category '{category}'. Choose one of: {', '.join(VALID_CATEGORIES)}."
            )

        clean_difficulty = (difficulty or "").strip().title()
        if clean_difficulty not in VALID_DIFFICULTIES:
            raise CurriculumValidationError(
                f"Invalid Difficulty '{difficulty}'. Choose one of: {', '.join(VALID_DIFFICULTIES)}."
            )

        try:
            weeks = int(duration_weeks)
        except (TypeError, ValueError) as exc:
            raise CurriculumValidationError("Duration (weeks) must be a valid integer.") from exc
        if weeks < 1 or weeks > 104:
            raise CurriculumValidationError(
                "Duration (weeks) must be between 1 and 104 weeks."
            )

        try:
            modules_count = int(num_modules)
        except (TypeError, ValueError) as exc:
            raise CurriculumValidationError("Number of modules must be a valid integer.") from exc
        if modules_count < 1 or modules_count > 24:
            raise CurriculumValidationError(
                "Number of modules must be between 1 and 24."
            )

        clean_audience = re.sub(r"\s+", " ", (target_audience or "").strip())
        if not clean_audience:
            clean_audience = f"{clean_difficulty} learners and aspiring practitioners"

        clean_industry = re.sub(r"\s+", " ", (industry_domain or "").strip())
        if not clean_industry:
            clean_industry = "General Technology & Software"

        clean_objectives = (learning_objectives or "").strip()
        objectives_were_inferred = False
        if not clean_objectives:
            objectives_were_inferred = True
            clean_objectives = (
                f"Build {clean_difficulty.lower()}-level mastery in {clean_name} "
                f"for {clean_industry} applications, progressing from core concepts "
                f"to hands-on implementation and evaluation."
            )

        return {
            "course_name": clean_name,
            "category": clean_category,
            "difficulty": clean_difficulty,
            "duration_weeks": weeks,
            "target_audience": clean_audience,
            "learning_objectives": clean_objectives,
            "objectives_inferred": objectives_were_inferred,
            "industry_domain": clean_industry,
            "num_modules": modules_count,
        }

    # ------------------------------------------------------------------
    # Core Generation Methods
    # ------------------------------------------------------------------
    def _resolve_category_profile(
        self,
        course_name: str,
        category: str,
        learning_objectives: str,
        industry_domain: str,
    ) -> Dict[str, Any]:
        """Resolve the category template data, using NLP similarity for Custom Course."""
        categories = self._templates["categories"]
        if category != "Custom Course":
            return {
                "effective_category": category,
                "matched_similarity": 1.0,
                "data": categories[category],
            }

        query = f"{course_name} {learning_objectives} {industry_domain}"
        keyword_map = {
            cat: cfg.get("keywords", [])
            for cat, cfg in categories.items()
        }
        best_cat, score = self.nlp.rank_best_category(query, keyword_map)
        if score >= 0.12 and best_cat in categories:
            return {
                "effective_category": best_cat,
                "matched_similarity": score,
                "data": categories[best_cat],
            }
        return {
            "effective_category": "Custom Course",
            "matched_similarity": score,
            "data": categories["Custom Course"],
        }

    def _select_module_blueprints(
        self,
        category_data: Dict[str, Any],
        difficulty: str,
        num_modules: int,
        course_name: str,
        extracted_keywords: List[str],
        objective_clauses: List[str],
    ) -> List[Dict[str, Any]]:
        """Select and order module blueprints matching difficulty and requested count."""
        pool = list(category_data.get("module_blueprints", []))

        # Score blueprints by difficulty fit + keyword alignment while preserving natural progression
        scored: List[tuple[int, int, Dict[str, Any]]] = []
        course_text = f"{course_name} {' '.join(extracted_keywords)} {' '.join(objective_clauses)}"
        for idx, bp in enumerate(pool):
            fits = bp.get("difficulty_fit", VALID_DIFFICULTIES)
            fit_bonus = 2 if difficulty in fits else 0
            # For Beginner, prioritize earlier foundational modules; for Advanced, later ones
            if difficulty == "Beginner":
                pos_score = max(0, len(pool) - idx)
            elif difficulty == "Advanced":
                pos_score = idx + (2 if "Advanced" in fits else 0)
            else:
                pos_score = 1
            nlp_bonus = int(
                round(
                    self.nlp.compute_cosine_similarity(
                        course_text, f"{bp['title']} {bp['focus']} {' '.join(bp['topics'])}"
                    )
                    * 10
                )
            )
            scored.append((fit_bonus + nlp_bonus, idx, bp))

        if num_modules <= len(pool):
            # Pick top-N by score, then sort back into pedagogical order (original index)
            chosen_indices = {
                idx
                for _, idx, _ in sorted(
                    scored, key=lambda item: (-item[0], item[1])
                )[:num_modules]
            }
            selected = [dict(pool[i]) for i in range(len(pool)) if i in chosen_indices]
        else:
            # Start with all blueprints in pedagogical order, then synthesize specialized extension modules
            selected = [dict(bp) for bp in pool]
            extra_needed = num_modules - len(selected)
            kw_cycle = extracted_keywords or [course_name]
            for extra_i in range(extra_needed):
                kw = kw_cycle[extra_i % len(kw_cycle)]
                clause = (
                    objective_clauses[extra_i % len(objective_clauses)]
                    if objective_clauses
                    else f"{kw} architectures and workflows"
                )
                selected.append(
                    {
                        "title": f"Specialized {kw} Applications ({extra_i + 1})",
                        "focus": f"deep-dive application of {kw.lower()} in {course_name}",
                        "difficulty_fit": [difficulty],
                        "topics": [
                            f"Core Design Patterns for {kw}",
                            f"Integrating {kw} with Production Workflows",
                            f"Case Analysis: {clause[:65]}",
                            f"Performance Tuning and Quality Assurance for {kw}",
                            f"Applied Lab: End-to-End {kw} Deliverable",
                        ],
                    }
                )

        # Personalize first or capstone module titles subtly with course keywords if Custom Course
        return selected

    def generate_topics(
        self,
        module_blueprint: Dict[str, Any],
        course_name: str,
        category: str,
        difficulty: str,
        industry_domain: str,
        extracted_keywords: Optional[List[str]] = None,
        used_topics_global: Optional[set[str]] = None,
        module_index: int = 0,
        num_modules: int = 1,
    ) -> List[str]:
        """Generate meaningful, non-repetitive, industry-relevant topics for a module."""
        keywords = extracted_keywords or self.nlp.extract_keywords(course_name, top_n=8)
        used_global = used_topics_global if used_topics_global is not None else set()

        candidate_topics = list(module_blueprint.get("topics", []))

        # Inject a tailored NLP/industry topic when helpful so every curriculum feels bespoke
        industry_short = industry_domain.split("&")[0].strip()
        if keywords:
            kw = keywords[module_index % len(keywords)]
            if category == "Custom Course" or module_index == num_modules - 1:
                candidate_topics.append(
                    f"Applied {kw} for {industry_short} Scenarios"
                )
            elif difficulty == "Advanced":
                candidate_topics.append(
                    f"Advanced {kw} Optimization in {industry_short} Systems"
                )
            elif module_index % 2 == 1:
                candidate_topics.append(
                    f"{industry_short} Case Walkthrough: {kw}"
                )

        # Deduplicate locally and against topics already used in earlier modules
        clean_local = self.nlp.deduplicate_topics(candidate_topics, similarity_threshold=0.72)
        final_topics: List[str] = []
        for topic in clean_local:
            norm = topic.lower()
            if norm in used_global:
                continue
            # Also verify no high similarity with globally used topics
            if any(
                self.nlp.compute_cosine_similarity(topic, prev) >= 0.78
                for prev in used_global
            ):
                continue
            final_topics.append(topic)
            used_global.add(norm)
            if len(final_topics) >= 6:
                break

        # Guarantee at least 4 topics even under heavy deduplication
        fallback_idx = 1
        while len(final_topics) < 4:
            candidate = (
                f"{module_blueprint.get('title', course_name)} — "
                f"{difficulty} Practice Lab {fallback_idx}"
            )
            if candidate.lower() not in used_global:
                final_topics.append(candidate)
                used_global.add(candidate.lower())
            fallback_idx += 1

        return final_topics

    def generate_learning_outcomes(
        self,
        module_title: str,
        topics: List[str],
        difficulty: str,
        industry_domain: str,
        module_index: int = 0,
        num_modules: int = 1,
        outcomes_per_module: int = 3,
    ) -> List[Dict[str, str]]:
        """Generate measurable Bloom's Taxonomy learning outcomes for a module."""
        if not self._bloom_taxonomy:
            self.load_bloom_taxonomy()

        ordered_levels = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]

        # Map pedagogical progression from early modules to late modules, shifted by difficulty
        progress = module_index / max(1, num_modules - 1)
        if difficulty == "Beginner":
            if progress < 0.35:
                level_sequence = ["Remember", "Understand", "Apply"]
            elif progress < 0.75:
                level_sequence = ["Understand", "Apply", "Analyze"]
            else:
                level_sequence = ["Apply", "Analyze", "Evaluate", "Create"]
        elif difficulty == "Intermediate":
            if progress < 0.35:
                level_sequence = ["Understand", "Apply", "Analyze"]
            elif progress < 0.75:
                level_sequence = ["Apply", "Analyze", "Evaluate"]
            else:
                level_sequence = ["Analyze", "Evaluate", "Create"]
        else:  # Advanced
            if progress < 0.35:
                level_sequence = ["Apply", "Analyze", "Evaluate"]
            else:
                level_sequence = ["Analyze", "Evaluate", "Create"]

        # Ensure all 6 levels stay accessible across the course
        if num_modules >= 4 and module_index == 0 and "Remember" not in level_sequence:
            level_sequence[0] = "Remember" if difficulty != "Advanced" else "Understand"
        if module_index == num_modules - 1 and "Create" not in level_sequence:
            level_sequence[-1] = "Create"

        outcomes: List[Dict[str, str]] = []
        used_verbs: set[str] = set()
        industry_short = industry_domain.split("&")[0].strip()

        for i in range(outcomes_per_module):
            level = level_sequence[i % len(level_sequence)]
            if level not in ordered_levels:
                level = "Apply"
            bloom_cfg = self._bloom_taxonomy[level]
            verbs = bloom_cfg["action_verbs"]
            verb = next(
                (v for j, v in enumerate(verbs) if verbs[(j + module_index + i) % len(verbs)] not in used_verbs),
                verbs[(module_index + i) % len(verbs)],
            )
            # Deterministic varied selection
            for offset in range(len(verbs)):
                candidate_verb = verbs[(module_index + i + offset) % len(verbs)]
                if candidate_verb not in used_verbs:
                    verb = candidate_verb
                    break
            used_verbs.add(verb)

            topic_focus = topics[i % len(topics)] if topics else module_title
            topic_clean = re.sub(r"\s*\([^)]*\)", "", topic_focus).strip()
            patterns = bloom_cfg["outcome_patterns"]
            pattern = patterns[(module_index + i) % len(patterns)]

            statement = pattern.format(
                verb=verb,
                topic=topic_clean,
                context=industry_short,
            )
            outcomes.append(
                {
                    "bloom_level": level,
                    "bloom_order": bloom_cfg["order"],
                    "action_verb": verb,
                    "statement": statement,
                }
            )

        return outcomes

    def generate_assessments(
        self,
        modules: List[Dict[str, Any]],
        course_name: str,
        difficulty: str,
        industry_domain: str,
    ) -> Dict[str, Any]:
        """Generate module-level and culminating course assessments summing to exactly 100%."""
        if not self._assessment_types:
            self.load_assessment_types()

        industry_short = industry_domain.split("&")[0].strip()
        num_modules = len(modules)

        # Allocate culminating assessments (25% or 30% depending on difficulty/length)
        culminating_specs: List[Dict[str, Any]] = []
        if num_modules >= 3:
            final_exam_weight = 15 if difficulty != "Advanced" else 12
            capstone_weight = 15 if difficulty != "Beginner" else 10
            culminating_specs = [
                {
                    "title": f"{course_name} — Comprehensive Final Examination",
                    "type": "Final Examination",
                    "scope": "course",
                    "scope_label": "Course Final",
                    "module_number": None,
                    "raw_weight": final_exam_weight,
                },
                {
                    "title": f"{industry_short} Industry Capstone Project",
                    "type": "Capstone Project",
                    "scope": "course",
                    "scope_label": "Capstone",
                    "module_number": None,
                    "raw_weight": capstone_weight,
                },
            ]
        else:
            culminating_specs = [
                {
                    "title": f"{course_name} — Capstone Project & Final Evaluation",
                    "type": "Capstone Project",
                    "scope": "course",
                    "scope_label": "Capstone",
                    "module_number": None,
                    "raw_weight": 30,
                }
            ]

        culminating_total = sum(c["raw_weight"] for c in culminating_specs)
        module_pool_total = 100 - culminating_total

        # Build module assessments (1-2 per module depending on module count so every weight >= 1%)
        module_assessment_entries: List[Dict[str, Any]] = []
        # Use 2 assessments per module when total assessments fit comfortably in module_pool_total
        assessments_per_module = 2 if num_modules <= 12 else 1

        for idx, mod in enumerate(modules):
            mod_num = mod["module_number"]
            mod_title = mod["title"]
            topics_summary = ", ".join(mod["topics"][:2])

            if assessments_per_module == 2:
                # Alternate Quiz + Practical Assignment / Case Study / Mini Project
                first_type = "Quiz" if idx % 2 == 0 else "Case Study"
                if idx == num_modules - 1 or (idx + 1) % 3 == 0:
                    second_type = "Mini Project"
                else:
                    second_type = "Practical Assignment"
                chosen_types = [
                    (first_type, 0.38 if first_type == "Quiz" else 0.45),
                    (second_type, 0.62 if first_type == "Quiz" else 0.55),
                ]
            else:
                cycle = ["Quiz", "Practical Assignment", "Case Study", "Mini Project"]
                chosen_type = cycle[idx % len(cycle)]
                chosen_types = [(chosen_type, 1.0)]

            for a_idx, (a_type, relative_share) in enumerate(chosen_types):
                cfg = self._assessment_types[a_type]
                duration = cfg["duration_by_difficulty"].get(difficulty, "2 hours")
                description = cfg["description_template"].format(
                    module_title=mod_title,
                    topics_summary=topics_summary,
                    industry=industry_short,
                    course_name=course_name,
                )
                # Slightly higher weight for Mini Projects and later modules
                progression_factor = 1.0 + (0.15 * (idx / max(1, num_modules - 1)))
                project_bonus = 1.35 if a_type == "Mini Project" else 1.0
                module_assessment_entries.append(
                    {
                        "title": f"Module {mod_num} {a_type}: {mod_title}",
                        "type": a_type,
                        "scope": "module",
                        "scope_label": f"Module {mod_num}",
                        "module_number": mod_num,
                        "duration": duration,
                        "description": description,
                        "raw_score": relative_share * progression_factor * project_bonus,
                    }
                )

        # Distribute module_pool_total using largest-remainder integer apportionment (exact sum!)
        total_raw = sum(item["raw_score"] for item in module_assessment_entries)
        exact_shares = [
            (item["raw_score"] / total_raw) * module_pool_total
            for item in module_assessment_entries
        ]
        int_weights = [max(1, int(share)) for share in exact_shares]

        # Adjust diff so sum(int_weights) == module_pool_total exactly
        diff = module_pool_total - sum(int_weights)
        remainders = sorted(
            range(len(exact_shares)),
            key=lambda i: exact_shares[i] - int(exact_shares[i]),
            reverse=(diff > 0),
        )
        ptr = 0
        while diff != 0:
            i = remainders[ptr % len(remainders)]
            if diff > 0:
                int_weights[i] += 1
                diff -= 1
            elif int_weights[i] > 1:
                int_weights[i] -= 1
                diff += 1
            ptr += 1

        # Attach weights to module assessments and populate modules
        for mod in modules:
            mod["assessments"] = []

        mod_lookup = {m["module_number"]: m for m in modules}
        all_assessments: List[Dict[str, Any]] = []

        for item, weight in zip(module_assessment_entries, int_weights):
            assessment_obj = {
                "title": item["title"],
                "type": item["type"],
                "scope": item["scope"],
                "scope_label": item["scope_label"],
                "module_number": item["module_number"],
                "duration": item["duration"],
                "weight": weight,
                "description": item["description"],
            }
            mod_lookup[item["module_number"]]["assessments"].append(assessment_obj)
            all_assessments.append(assessment_obj)

        # Build culminating assessments
        culminating_assessments: List[Dict[str, Any]] = []
        for spec in culminating_specs:
            cfg = self._assessment_types[spec["type"]]
            duration = cfg["duration_by_difficulty"].get(difficulty, "2 hours")
            description = cfg["description_template"].format(
                course_name=course_name,
                industry=industry_short,
                module_title=course_name,
                topics_summary=course_name,
            )
            c_obj = {
                "title": spec["title"],
                "type": spec["type"],
                "scope": spec["scope"],
                "scope_label": spec["scope_label"],
                "module_number": None,
                "duration": duration,
                "weight": spec["raw_weight"],
                "description": description,
            }
            culminating_assessments.append(c_obj)
            all_assessments.append(c_obj)

        return {
            "modules": modules,
            "culminating_assessments": culminating_assessments,
            "all_assessments": all_assessments,
            "total_weight": sum(a["weight"] for a in all_assessments),
        }

    @staticmethod
    def _allocate_module_durations(
        total_weeks: int, num_modules: int
    ) -> List[Dict[str, Any]]:
        """Allocate module durations so they sum exactly to total_weeks."""
        if total_weeks >= num_modules:
            base = total_weeks // num_modules
            remainder = total_weeks % num_modules
            # Place extra weeks on practical middle/capstone modules for natural pacing
            durations = [base] * num_modules
            for r in range(remainder):
                # Distribute from the back (project/applied modules) or evenly
                idx = num_modules - 1 - r
                durations[idx] += 1
        else:
            # Handle compressed courses where num_modules > total_weeks cleanly
            raw = round(total_weeks / num_modules, 2)
            durations = [raw] * num_modules
            diff = round(total_weeks - sum(durations), 2)
            durations[-1] = round(durations[-1] + diff, 2)

        schedule: List[Dict[str, Any]] = []
        cursor = 0.0
        for i, dur in enumerate(durations):
            start_w = cursor
            end_w = round(cursor + dur, 2)
            if total_weeks >= num_modules:
                s_int = int(start_w) + 1
                e_int = int(end_w)
                week_label = f"Week {s_int}" if s_int == e_int else f"Weeks {s_int}–{e_int}"
            else:
                week_label = f"Weeks {round(start_w + 0.01, 1)}–{end_w} ({dur} wk)"
            schedule.append(
                {
                    "duration_weeks": dur,
                    "start_week": round(start_w + (1 if total_weeks >= num_modules else 0), 2),
                    "end_week": end_w,
                    "week_label": week_label,
                }
            )
            cursor = end_w

        return schedule

    def generate_curriculum(
        self,
        course_name: str,
        category: str,
        difficulty: str,
        duration_weeks: int,
        target_audience: str = "",
        learning_objectives: str = "",
        industry_domain: str = "General Technology & Software",
        num_modules: int = 6,
    ) -> Dict[str, Any]:
        """Generate a complete, validated course curriculum dictionary."""
        validated = self.validate_inputs(
            course_name=course_name,
            category=category,
            difficulty=difficulty,
            duration_weeks=duration_weeks,
            target_audience=target_audience,
            learning_objectives=learning_objectives,
            industry_domain=industry_domain,
            num_modules=num_modules,
        )

        # Resolve templates & NLP keywords
        profile = self._resolve_category_profile(
            course_name=validated["course_name"],
            category=validated["category"],
            learning_objectives=validated["learning_objectives"],
            industry_domain=validated["industry_domain"],
        )
        cat_data = profile["data"]

        nlp_input = (
            f"{validated['course_name']}. "
            f"{validated['learning_objectives']}. "
            f"{validated['industry_domain']}"
        )
        extracted_keywords = self.nlp.extract_keywords(nlp_input, top_n=10)
        objective_clauses = self.nlp.extract_objective_clauses(
            validated["learning_objectives"]
        )

        # Select blueprints and distribute durations
        blueprints = self._select_module_blueprints(
            category_data=cat_data,
            difficulty=validated["difficulty"],
            num_modules=validated["num_modules"],
            course_name=validated["course_name"],
            extracted_keywords=extracted_keywords,
            objective_clauses=objective_clauses,
        )
        schedule = self._allocate_module_durations(
            total_weeks=validated["duration_weeks"],
            num_modules=validated["num_modules"],
        )
        hours_per_week = HOURS_PER_WEEK_BY_DIFFICULTY[validated["difficulty"]]

        # Build modules with topics & Bloom's learning outcomes
        modules: List[Dict[str, Any]] = []
        used_topics_global: set[str] = set()
        outcomes_per_module = 3 if validated["difficulty"] == "Beginner" else 4

        for idx, (bp, sched) in enumerate(zip(blueprints, schedule)):
            mod_num = idx + 1
            topics = self.generate_topics(
                module_blueprint=bp,
                course_name=validated["course_name"],
                category=validated["category"],
                difficulty=validated["difficulty"],
                industry_domain=validated["industry_domain"],
                extracted_keywords=extracted_keywords,
                used_topics_global=used_topics_global,
                module_index=idx,
                num_modules=validated["num_modules"],
            )
            outcomes = self.generate_learning_outcomes(
                module_title=bp["title"],
                topics=topics,
                difficulty=validated["difficulty"],
                industry_domain=validated["industry_domain"],
                module_index=idx,
                num_modules=validated["num_modules"],
                outcomes_per_module=outcomes_per_module,
            )
            prereq_mods = [f"Module {mod_num - 1}"] if mod_num > 1 else []
            est_hours = round(sched["duration_weeks"] * hours_per_week, 1)
            if isinstance(sched["duration_weeks"], int):
                est_hours = int(round(est_hours))

            modules.append(
                {
                    "module_number": mod_num,
                    "title": bp["title"],
                    "focus": bp["focus"],
                    "duration_weeks": sched["duration_weeks"],
                    "week_label": sched["week_label"],
                    "estimated_hours": est_hours,
                    "prerequisite_modules": prereq_mods,
                    "topics": topics,
                    "learning_outcomes": outcomes,
                    "assessments": [],
                }
            )

        # Generate assessments summing to 100%
        assessment_bundle = self.generate_assessments(
            modules=modules,
            course_name=validated["course_name"],
            difficulty=validated["difficulty"],
            industry_domain=validated["industry_domain"],
        )

        # Industry context & prerequisites & resources
        industry_map = self._templates.get("industry_contexts", {})
        industry_info = industry_map.get(
            validated["industry_domain"],
            {
                "use_case": f"real-world {validated['industry_domain']} applications",
                "sample_dataset": f"{validated['industry_domain']} operational datasets",
                "project_angle": f"production-ready {validated['industry_domain']} solution",
            },
        )

        course_description = (
            f"A {validated['difficulty'].lower()}-level, {validated['duration_weeks']}-week "
            f"curriculum on {validated['course_name']} designed for {validated['target_audience']}. "
            f"Aligned with {validated['industry_domain']} standards, the program emphasizes "
            f"{industry_info['use_case']} through structured modules, measurable Bloom's Taxonomy "
            f"learning outcomes, and hands-on assessments."
        )

        curriculum_id = f"CUR-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        total_hours = sum(m["estimated_hours"] for m in assessment_bundle["modules"])

        curriculum: Dict[str, Any] = {
            "course": {
                "curriculum_id": curriculum_id,
                "course_name": validated["course_name"],
                "category": validated["category"],
                "effective_template_category": profile["effective_category"],
                "semantic_match_score": profile["matched_similarity"],
                "difficulty": validated["difficulty"],
                "duration_weeks": validated["duration_weeks"],
                "total_estimated_hours": total_hours,
                "hours_per_week": hours_per_week,
                "num_modules": validated["num_modules"],
                "target_audience": validated["target_audience"],
                "learning_objectives": validated["learning_objectives"],
                "objectives_inferred": validated["objectives_inferred"],
                "industry_domain": validated["industry_domain"],
                "industry_context": industry_info,
                "course_description": course_description,
                "extracted_keywords": extracted_keywords,
                "prerequisites": cat_data.get("prerequisites", {}).get(
                    validated["difficulty"], []
                ),
                "tools_and_technologies": cat_data.get("tools", []),
                "recommended_resources": cat_data.get("resources", []),
                "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            },
            "modules": assessment_bundle["modules"],
            "culminating_assessments": assessment_bundle["culminating_assessments"],
            "all_assessments": assessment_bundle["all_assessments"],
        }

        curriculum["statistics"] = self.get_curriculum_statistics(curriculum)

        # Optional future LLM enhancement hook
        if self.llm_enhancer is not None:
            curriculum = self.llm_enhancer.enhance_curriculum(curriculum)
            curriculum["statistics"] = self.get_curriculum_statistics(curriculum)

        return self.format_curriculum(curriculum)

    def format_curriculum(self, curriculum: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize and enrich a curriculum payload for UI display and export."""
        if "statistics" not in curriculum:
            curriculum["statistics"] = self.get_curriculum_statistics(curriculum)

        # Ensure all_assessments is synchronized
        if "all_assessments" not in curriculum:
            all_a: List[Dict[str, Any]] = []
            for mod in curriculum.get("modules", []):
                all_a.extend(mod.get("assessments", []))
            all_a.extend(curriculum.get("culminating_assessments", []))
            curriculum["all_assessments"] = all_a

        return curriculum

    def export_to_markdown(self, curriculum: Dict[str, Any]) -> str:
        """Render the curriculum into a formatted Markdown syllabus using Jinja2."""
        formatted = self.format_curriculum(curriculum)
        return self.renderer.render_markdown(formatted)

    def get_curriculum_statistics(self, curriculum: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate comprehensive Pandas-backed curriculum metrics and distributions."""
        course = curriculum["course"]
        modules = curriculum.get("modules", [])
        all_assessments = curriculum.get("all_assessments")
        if all_assessments is None:
            all_assessments = [
                a for m in modules for a in m.get("assessments", [])
            ] + curriculum.get("culminating_assessments", [])

        total_modules = len(modules)
        all_topics = [t for m in modules for t in m.get("topics", [])]
        all_outcomes = [o for m in modules for o in m.get("learning_outcomes", [])]

        total_topics = len(all_topics)
        total_outcomes = len(all_outcomes)
        total_assessments = len(all_assessments)
        total_duration_weeks = round(sum(m.get("duration_weeks", 0) for m in modules), 2)
        if total_duration_weeks == int(total_duration_weeks):
            total_duration_weeks = int(total_duration_weeks)
        total_hours = sum(m.get("estimated_hours", 0) for m in modules)

        # Bloom's Taxonomy distribution via Pandas (with pure-Python fallback)
        bloom_levels = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
        if all_outcomes and pd is not None:
            outcomes_df = pd.DataFrame(all_outcomes)
            counts = outcomes_df["bloom_level"].value_counts().to_dict()
        elif all_outcomes:
            counts = {}
            for o in all_outcomes:
                lvl = o.get("bloom_level", "")
                counts[lvl] = counts.get(lvl, 0) + 1
        else:
            counts = {}

        bloom_distribution = []
        for lvl in bloom_levels:
            c = int(counts.get(lvl, 0))
            pct = round((c / total_outcomes) * 100, 1) if total_outcomes > 0 else 0.0
            bloom_distribution.append(
                {"bloom_level": lvl, "count": c, "percentage": pct}
            )

        # Assessment distribution via Pandas (with pure-Python fallback)
        if all_assessments and pd is not None:
            assess_df = pd.DataFrame(all_assessments)
            grouped_a = (
                assess_df.groupby("type", as_index=False)
                .agg(count=("title", "count"), total_weight=("weight", "sum"))
                .sort_values("total_weight", ascending=False)
            )
            assessment_distribution = grouped_a.to_dict(orient="records")
            total_weight = round(float(assess_df["weight"].sum()), 2)
            if total_weight == int(total_weight):
                total_weight = int(total_weight)
        elif all_assessments:
            by_type: Dict[str, Dict[str, Any]] = {}
            for a in all_assessments:
                t = a.get("type", "Other")
                if t not in by_type:
                    by_type[t] = {"type": t, "count": 0, "total_weight": 0}
                by_type[t]["count"] += 1
                by_type[t]["total_weight"] += a.get("weight", 0)
            assessment_distribution = sorted(
                by_type.values(), key=lambda r: r["total_weight"], reverse=True
            )
            total_weight = round(sum(float(a.get("weight", 0)) for a in all_assessments), 2)
            if total_weight == int(total_weight):
                total_weight = int(total_weight)
        else:
            assessment_distribution = []
            total_weight = 0

        # Module breakdown table
        module_breakdown = []
        for m in modules:
            mod_weight = sum(a.get("weight", 0) for a in m.get("assessments", []))
            module_breakdown.append(
                {
                    "module_number": m["module_number"],
                    "title": m["title"],
                    "week_label": m["week_label"],
                    "duration_weeks": m["duration_weeks"],
                    "estimated_hours": m["estimated_hours"],
                    "topic_count": len(m.get("topics", [])),
                    "outcome_count": len(m.get("learning_outcomes", [])),
                    "assessment_weight": mod_weight,
                }
            )

        # NLP lexical metrics
        text_corpus = (
            [course.get("course_description", "")]
            + all_topics
            + [o.get("statement", "") for o in all_outcomes]
        )
        nlp_metrics = self.nlp.analyze_curriculum_text(text_corpus)

        return {
            "total_modules": total_modules,
            "total_topics": total_topics,
            "total_learning_outcomes": total_outcomes,
            "total_assessments": total_assessments,
            "total_duration_weeks": total_duration_weeks,
            "total_estimated_hours": total_hours,
            "total_assessment_weight": total_weight,
            "avg_topics_per_module": round(total_topics / total_modules, 2) if total_modules else 0.0,
            "avg_outcomes_per_module": round(total_outcomes / total_modules, 2) if total_modules else 0.0,
            "bloom_distribution": bloom_distribution,
            "assessment_distribution": assessment_distribution,
            "module_breakdown": module_breakdown,
            "nlp_metrics": nlp_metrics,
        }
