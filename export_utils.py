"""Export and persistence utilities for AI Course Curriculum Generator.

Supports JSON persistence (save/load/delete/export), Jinja2 Markdown export,
ReportLab styled PDF export, and python-docx styled Word (.docx) export.
"""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from curriculum_generator import CurriculumGenerator

DEFAULT_STORAGE_DIR = Path(__file__).resolve().parent / "generated_curriculum"


def slugify_filename(text: str) -> str:
    """Create a filesystem-safe slug from a course title."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", (text or "curriculum").strip()).strip("_")
    return (cleaned[:60] or "curriculum").lower()


# ----------------------------------------------------------------------
# JSON Persistence & History
# ----------------------------------------------------------------------
def save_curriculum_json(
    curriculum: Dict[str, Any], storage_dir: Optional[Path | str] = None
) -> Path:
    """Persist a generated curriculum as a validated JSON file."""
    target_dir = Path(storage_dir) if storage_dir else DEFAULT_STORAGE_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    course = curriculum.get("course", {})
    slug = slugify_filename(course.get("course_name", "curriculum"))
    cid = course.get("curriculum_id", "CUR")
    file_path = target_dir / f"{slug}_{cid}.json"

    try:
        serialized = json.dumps(curriculum, indent=2, ensure_ascii=False)
        # Verify round-trip parse before writing
        json.loads(serialized)
        file_path.write_text(serialized, encoding="utf-8")
    except (TypeError, ValueError, OSError) as exc:
        raise RuntimeError(f"Failed to save curriculum JSON: {exc}") from exc

    return file_path


def load_saved_curricula(storage_dir: Optional[Path | str] = None) -> List[Dict[str, Any]]:
    """Load all valid saved curriculum JSON files sorted newest-first."""
    target_dir = Path(storage_dir) if storage_dir else DEFAULT_STORAGE_DIR
    if not target_dir.exists():
        return []

    records: List[Dict[str, Any]] = []
    json_files = sorted(
        target_dir.glob("*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for path in json_files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and "course" in payload and "modules" in payload:
                payload["_file_path"] = str(path)
                payload["_file_name"] = path.name
                records.append(payload)
        except (json.JSONDecodeError, OSError):
            continue
    return records


def delete_saved_curriculum(
    file_path: str | Path, storage_dir: Optional[Path | str] = None
) -> bool:
    """Safely delete a saved curriculum JSON inside the storage directory."""
    target_dir = (Path(storage_dir) if storage_dir else DEFAULT_STORAGE_DIR).resolve()
    candidate = Path(file_path).resolve()
    if candidate.parent != target_dir or candidate.suffix.lower() != ".json":
        raise ValueError("Refusing to delete file outside generated_curriculum directory.")
    if candidate.exists():
        candidate.unlink()
        return True
    return False


# ----------------------------------------------------------------------
# Downloadable Export Bytes Builders
# ----------------------------------------------------------------------
def export_curriculum_json_bytes(curriculum: Dict[str, Any]) -> bytes:
    """Return clean UTF-8 JSON bytes (excluding internal UI file keys)."""
    clean_payload = {
        k: v for k, v in curriculum.items() if not str(k).startswith("_")
    }
    try:
        return json.dumps(clean_payload, indent=2, ensure_ascii=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"Failed to serialize curriculum to JSON: {exc}") from exc


def export_curriculum_markdown_bytes(
    curriculum: Dict[str, Any], generator: Optional[CurriculumGenerator] = None
) -> bytes:
    """Return rendered Markdown syllabus bytes."""
    gen = generator or CurriculumGenerator()
    md_text = gen.export_to_markdown(curriculum)
    return md_text.encode("utf-8")


def export_curriculum_pdf_bytes(curriculum: Dict[str, Any]) -> bytes:
    """Generate a professionally styled PDF syllabus using ReportLab."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError as exc:
        raise RuntimeError(
            "ReportLab is required for PDF export. Install it with: pip install reportlab"
        ) from exc

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title=curriculum.get("course", {}).get("course_name", "Course Curriculum"),
        author="AI Course Curriculum Generator - Data Alcott Systems",
    )

    styles = getSampleStyleSheet()
    indigo = colors.HexColor("#4F46E5")
    slate_dark = colors.HexColor("#0F172A")
    slate_muted = colors.HexColor("#475569")
    bg_soft = colors.HexColor("#F5F7FB")
    border_col = colors.HexColor("#CBD5E1")

    title_style = ParagraphStyle(
        "CourseTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=indigo,
        spaceAfter=6,
        alignment=0,
    )
    subtitle_style = ParagraphStyle(
        "CourseSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=slate_muted,
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=slate_dark,
        spaceBefore=14,
        spaceAfter=6,
    )
    h3_style = ParagraphStyle(
        "ModuleH3",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=indigo,
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyClean",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=slate_dark,
        spaceAfter=4,
    )
    bullet_style = ParagraphStyle(
        "BulletClean",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-8,
        spaceAfter=2.5,
    )

    def esc(val: Any) -> str:
        text = str(val or "")
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    course = curriculum["course"]
    modules = curriculum.get("modules", [])
    stats = curriculum.get("statistics", {})
    all_assessments = curriculum.get("all_assessments", [])

    story: List[Any] = []
    story.append(Paragraph(esc(course["course_name"]), title_style))
    story.append(
        Paragraph(
            f"AI Course Curriculum Generator · Task AI-EI-007 · Data Alcott Systems | ID: {esc(course.get('curriculum_id', ''))}",
            subtitle_style,
        )
    )
    story.append(Paragraph(esc(course.get("course_description", "")), body_style))
    story.append(Spacer(1, 8))

    # Course Overview Table
    meta_rows = [
        ["Category", esc(course["category"]), "Difficulty", esc(course["difficulty"])],
        [
            "Duration",
            f"{course['duration_weeks']} weeks (~{course.get('total_estimated_hours', 0)} hrs)",
            "Modules",
            f"{course['num_modules']} modules",
        ],
        [
            "Industry Domain",
            esc(course["industry_domain"]),
            "Target Audience",
            esc(course["target_audience"]),
        ],
    ]
    meta_table = Table(meta_rows, colWidths=[1.15 * inch, 2.35 * inch, 1.15 * inch, 2.35 * inch])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), bg_soft),
                ("BACKGROUND", (2, 0), (2, -1), bg_soft),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("TEXTCOLOR", (0, 0), (-1, -1), slate_dark),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # Prerequisites & Tools
    story.append(Paragraph("Prerequisites & Key Focus Areas", h2_style))
    for prereq in course.get("prerequisites", []):
        story.append(Paragraph(f"• {esc(prereq)}", bullet_style))
    if course.get("tools_and_technologies"):
        story.append(
            Paragraph(
                f"<b>Core Tools:</b> {esc(', '.join(course['tools_and_technologies']))}",
                body_style,
            )
        )
    if course.get("extracted_keywords"):
        story.append(
            Paragraph(
                f"<b>NLP-Extracted Concepts:</b> {esc(', '.join(course['extracted_keywords']))}",
                body_style,
            )
        )

    # Modules
    story.append(Paragraph("Module-by-Module Curriculum", h2_style))
    for mod in modules:
        story.append(
            Paragraph(
                f"Module {mod['module_number']}: {esc(mod['title'])} ({esc(mod['week_label'])} · {mod['estimated_hours']} hrs)",
                h3_style,
            )
        )
        story.append(Paragraph("<b>Topics:</b>", body_style))
        for t in mod.get("topics", []):
            story.append(Paragraph(f"• {esc(t)}", bullet_style))

        story.append(Paragraph("<b>Measurable Learning Outcomes:</b>", body_style))
        for o in mod.get("learning_outcomes", []):
            story.append(
                Paragraph(
                    f"• <b>[{esc(o['bloom_level'])}]</b> {esc(o['statement'])}",
                    bullet_style,
                )
            )

        if mod.get("assessments"):
            story.append(Paragraph("<b>Module Assessments:</b>", body_style))
            for a in mod["assessments"]:
                story.append(
                    Paragraph(
                        f"• <b>{esc(a['title'])}</b> ({esc(a['type'])}, {esc(a['duration'])}, <b>{a['weight']}%</b>) — {esc(a['description'])}",
                        bullet_style,
                    )
                )

    # Assessment Summary Table
    story.append(
        Paragraph(
            f"Assessment Plan Summary (Total Weight: {stats.get('total_assessment_weight', 100)}%)",
            h2_style,
        )
    )
    a_rows = [["Scope", "Assessment Title", "Type", "Duration", "Weight"]]
    for a in all_assessments:
        a_rows.append(
            [
                Paragraph(esc(a.get("scope_label", "")), body_style),
                Paragraph(esc(a["title"]), body_style),
                Paragraph(esc(a["type"]), body_style),
                Paragraph(esc(a["duration"]), body_style),
                Paragraph(f"{a['weight']}%", body_style),
            ]
        )
    a_table = Table(
        a_rows,
        colWidths=[0.85 * inch, 2.75 * inch, 1.35 * inch, 1.15 * inch, 0.7 * inch],
        repeatRows=1,
    )
    a_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), indigo),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, bg_soft]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(a_table)

    # Bloom's Distribution & Resources
    story.append(Paragraph("Bloom's Taxonomy Coverage & Resources", h2_style))
    b_rows = [["Bloom's Level", "Outcomes", "Share (%)"]]
    for b in stats.get("bloom_distribution", []):
        b_rows.append([b["bloom_level"], str(b["count"]), f"{b['percentage']}%"])
    b_table = Table(b_rows, colWidths=[2.2 * inch, 1.2 * inch, 1.2 * inch], hAlign="LEFT")
    b_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), slate_dark),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(b_table)
    story.append(Spacer(1, 8))

    for res in course.get("recommended_resources", []):
        story.append(
            Paragraph(
                f"• <b>{esc(res['title'])}</b> ({esc(res['type'])} · {esc(res['level'])})",
                bullet_style,
            )
        )

    def _add_page_footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(slate_muted)
        canvas.drawString(
            0.65 * inch,
            0.4 * inch,
            "AI Course Curriculum Generator | Data Alcott Systems (AI-EI-007)",
        )
        canvas.drawRightString(
            A4[0] - 0.65 * inch,
            0.4 * inch,
            f"Page {doc_obj.page}",
        )
        canvas.restoreState()

    try:
        doc.build(story, onFirstPage=_add_page_footer, onLaterPages=_add_page_footer)
    except Exception as exc:
        raise RuntimeError(f"Failed to generate PDF document: {exc}") from exc

    return buffer.getvalue()


def export_curriculum_docx_bytes(curriculum: Dict[str, Any]) -> bytes:
    """Generate a professionally formatted Word (.docx) syllabus using python-docx."""
    try:
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
    except ImportError as exc:
        raise RuntimeError(
            "python-docx is required for Word export. Install it with: pip install python-docx"
        ) from exc

    doc = Document()
    indigo = RGBColor(0x4F, 0x46, 0xE5)
    slate = RGBColor(0x0F, 0x17, 0x2A)
    muted = RGBColor(0x47, 0x55, 0x69)

    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    course = curriculum["course"]
    modules = curriculum.get("modules", [])
    stats = curriculum.get("statistics", {})
    all_assessments = curriculum.get("all_assessments", [])

    # Title & Metadata
    title_p = doc.add_heading(course["course_name"], level=0)
    for run in title_p.runs:
        run.font.color.rgb = indigo

    sub_p = doc.add_paragraph(
        f"AI Course Curriculum Generator · Task ID: AI-EI-007 · Data Alcott Systems | ID: {course.get('curriculum_id', '')}"
    )
    for run in sub_p.runs:
        run.font.size = Pt(9.5)
        run.font.color.rgb = muted

    desc_p = doc.add_paragraph(course.get("course_description", ""))
    for run in desc_p.runs:
        run.font.color.rgb = slate

    doc.add_heading("1. Course Overview", level=1)
    overview_items = [
        ("Category", course["category"]),
        ("Difficulty Level", course["difficulty"]),
        ("Duration", f"{course['duration_weeks']} weeks (~{course.get('total_estimated_hours', 0)} hours)"),
        ("Total Modules", str(course["num_modules"])),
        ("Target Audience", course["target_audience"]),
        ("Industry Domain", course["industry_domain"]),
        ("NLP Key Concepts", ", ".join(course.get("extracted_keywords", []))),
    ]
    overview_table = doc.add_table(rows=len(overview_items), cols=2)
    overview_table.style = "Light Grid Accent 1"
    for row_idx, (label, val) in enumerate(overview_items):
        row = overview_table.rows[row_idx]
        row.cells[0].text = label
        row.cells[1].text = str(val)

    doc.add_heading("2. Prerequisites & Tools", level=1)
    for prereq in course.get("prerequisites", []):
        doc.add_paragraph(prereq, style="List Bullet")
    if course.get("tools_and_technologies"):
        p_tools = doc.add_paragraph()
        r_bold = p_tools.add_run("Core Tools & Technologies: ")
        r_bold.bold = True
        p_tools.add_run(", ".join(course["tools_and_technologies"]))

    doc.add_heading("3. Module Schedule & Syllabus", level=1)
    for mod in modules:
        doc.add_heading(
            f"Module {mod['module_number']}: {mod['title']} ({mod['week_label']})",
            level=2,
        )
        meta_line = doc.add_paragraph(
            f"Duration: {mod['duration_weeks']} week(s) (~{mod['estimated_hours']} hrs) | Focus: {mod['focus']}"
        )
        for run in meta_line.runs:
            run.italic = True
            run.font.size = Pt(9.5)
            run.font.color.rgb = muted

        p_t = doc.add_paragraph()
        p_t.add_run("Topics Covered").bold = True
        for topic in mod.get("topics", []):
            doc.add_paragraph(topic, style="List Bullet")

        p_o = doc.add_paragraph()
        p_o.add_run("Measurable Learning Outcomes (Bloom's Taxonomy)").bold = True
        for out in mod.get("learning_outcomes", []):
            p_item = doc.add_paragraph(style="List Bullet")
            tag = p_item.add_run(f"[{out['bloom_level']} · {out['action_verb'].capitalize()}] ")
            tag.bold = True
            p_item.add_run(out["statement"])

        if mod.get("assessments"):
            p_a = doc.add_paragraph()
            p_a.add_run("Module Assessments").bold = True
            for a in mod["assessments"]:
                p_item = doc.add_paragraph(style="List Bullet")
                r = p_item.add_run(f"{a['title']} ({a['type']} · {a['duration']} · {a['weight']}%) — ")
                r.bold = True
                p_item.add_run(a["description"])

    doc.add_heading(
        f"4. Complete Assessment Plan (Total: {stats.get('total_assessment_weight', 100)}%)",
        level=1,
    )
    a_table = doc.add_table(rows=1, cols=5)
    a_table.style = "Light Grid Accent 1"
    headers = ["Scope", "Title", "Type", "Duration", "Weight"]
    for idx, text in enumerate(headers):
        a_table.rows[0].cells[idx].text = text
    for a in all_assessments:
        cells = a_table.add_row().cells
        cells[0].text = str(a.get("scope_label", ""))
        cells[1].text = str(a["title"])
        cells[2].text = str(a["type"])
        cells[3].text = str(a["duration"])
        cells[4].text = f"{a['weight']}%"

    doc.add_heading("5. Bloom's Taxonomy Distribution & Recommended Resources", level=1)
    b_table = doc.add_table(rows=1, cols=3)
    b_table.style = "Light Grid Accent 1"
    b_table.rows[0].cells[0].text = "Bloom's Level"
    b_table.rows[0].cells[1].text = "Outcomes Count"
    b_table.rows[0].cells[2].text = "Share (%)"
    for row_data in stats.get("bloom_distribution", []):
        cells = b_table.add_row().cells
        cells[0].text = str(row_data["bloom_level"])
        cells[1].text = str(row_data["count"])
        cells[2].text = f"{row_data['percentage']}%"

    doc.add_paragraph()
    p_res = doc.add_paragraph()
    p_res.add_run("Recommended Learning Resources").bold = True
    for res in course.get("recommended_resources", []):
        doc.add_paragraph(
            f"{res['title']} ({res['type']} · Level: {res['level']})",
            style="List Bullet",
        )

    out_buf = io.BytesIO()
    try:
        doc.save(out_buf)
    except Exception as exc:
        raise RuntimeError(f"Failed to generate Word document: {exc}") from exc
    return out_buf.getvalue()
