
from pathlib import Path
from docx import Document


def _safe_stem(filename: str) -> str:
    stem = Path(filename).stem
    safe = "".join(
        c if c.isalnum() or c in ("-", "_") else "_"
        for c in stem
    )
    return safe or "recording"


def _list_items(items) -> str:
    if isinstance(items, list) and items:
        return "\n".join(f"- {item}" for item in items)

    if isinstance(items, str) and items.strip():
        return f"- {items.strip()}"

    return "- No specific items identified."


def _topics_text(topics) -> str:
    if isinstance(topics, list):
        values = [str(item) for item in topics if str(item).strip()]
        return ", ".join(values) if values else "General discussion"

    if isinstance(topics, str) and topics.strip():
        return topics.strip()

    return "General discussion"


def _normalize_english_translation(english: dict) -> dict:
    """
    Ensure all required English report fields exist.
    Missing optional fields receive safe defaults.
    """

    if not isinstance(english, dict):
        english = {}

    normalized = dict(english)

    normalized.setdefault(
        "cleaned_transcript",
        "English translated transcript was not provided."
    )

    normalized.setdefault(
        "summary",
        "No summary was provided."
    )

    normalized.setdefault("key_points", [])

    normalized.setdefault("action_items", [])

    normalized.setdefault("topics", ["General discussion"])

    # Handle fields returned as None or empty strings.
    for field in ("cleaned_transcript", "summary"):
        if not normalized.get(field):
            normalized[field] = (
                "Not available."
            )

    for field in ("key_points", "action_items", "topics"):
        if normalized.get(field) is None:
            normalized[field] = []

    return normalized


def build_markdown_report(report: dict) -> str:
    """Build the original-language Markdown report."""

    evaluation = report.get("evaluation", {})

    return (
        f"# Audio Report: {report.get('source_filename', 'Unknown')}\n\n"
        f"- **Detected Language:** "
        f"{report.get('detected_language', 'Unknown')}\n"
        f"- **Topics:** {_topics_text(report.get('topics', []))}\n"
        f"- **QA Evaluation:** "
        f"Passed={evaluation.get('passed', 'N/A')} | "
        f"Score={evaluation.get('score', 'N/A')}\n\n"

        f"## Summary\n"
        f"{report.get('summary', '')}\n\n"

        f"## Key Points\n"
        f"{_list_items(report.get('key_points', []))}\n\n"

        f"## Action Items\n"
        f"{_list_items(report.get('action_items', []))}\n\n"

        f"## Original Language Transcript\n"
        f"{report.get('cleaned_transcript', '')}\n\n"

        f"## Evaluator Notes\n"
        f"{evaluation.get('notes', '')}\n"
    )


def build_english_markdown_report(report: dict) -> str:
    """Build the separate English Markdown report."""

    english = _normalize_english_translation(
        report.get("english_translation", {})
    )

    return (
        f"# Audio Report - English Translation\n\n"
        f"- **Source File:** {report.get('source_filename', 'Unknown')}\n"
        f"- **Original Language:** "
        f"{report.get('detected_language', 'Unknown')}\n"
        f"- **Topics:** {_topics_text(english.get('topics'))}\n\n"

        f"## Summary\n"
        f"{english.get('summary', '')}\n\n"

        f"## Key Points\n"
        f"{_list_items(english.get('key_points'))}\n\n"

        f"## Action Items\n"
        f"{_list_items(english.get('action_items'))}\n\n"

        f"## English Translated Transcript\n"
        f"{english.get('cleaned_transcript', '')}\n"
    )


def _add_list_to_docx(doc, heading: str, items):
    doc.add_heading(heading, level=2)

    if isinstance(items, list) and items:
        for item in items:
            doc.add_paragraph(str(item), style="List Bullet")
    elif isinstance(items, str) and items.strip():
        doc.add_paragraph(items.strip(), style="List Bullet")
    else:
        doc.add_paragraph("No specific items identified.")


def _save_docx(content: dict, path: Path, english: bool = False):
    """Create a DOCX report."""

    doc = Document()

    if english:
        content = _normalize_english_translation(content)

        doc.add_heading("Audio Report - English Translation", level=1)

        doc.add_paragraph(
            f"Source File: {content.get('source_filename', 'Unknown')}"
        )

        doc.add_paragraph(
            f"Original Language: {content.get('detected_language', 'Unknown')}"
        )

        doc.add_paragraph(
            f"Topics: {_topics_text(content.get('topics'))}"
        )

        doc.add_heading("Summary", level=2)
        doc.add_paragraph(str(content.get("summary", "")))

        _add_list_to_docx(
            doc, "Key Points", content.get("key_points", [])
        )

        _add_list_to_docx(
            doc, "Action Items", content.get("action_items", [])
        )

        doc.add_heading("English Translated Transcript", level=2)
        doc.add_paragraph(str(content.get("cleaned_transcript", "")))

    else:
        evaluation = content.get("evaluation", {})

        doc.add_heading(
            f"Audio Report: {content.get('source_filename', 'Unknown')}",
            level=1
        )

        doc.add_paragraph(
            f"Detected Language: {content.get('detected_language', 'Unknown')}"
        )

        doc.add_paragraph(
            f"Topics: {_topics_text(content.get('topics', []))}"
        )

        doc.add_paragraph(
            f"QA Evaluation: Passed={evaluation.get('passed', 'N/A')} | "
            f"Score={evaluation.get('score', 'N/A')}"
        )

        doc.add_heading("Summary", level=2)
        doc.add_paragraph(str(content.get("summary", "")))

        _add_list_to_docx(
            doc, "Key Points", content.get("key_points", [])
        )

        _add_list_to_docx(
            doc, "Action Items", content.get("action_items", [])
        )

        doc.add_heading("Original Language Transcript", level=2)
        doc.add_paragraph(str(content.get("cleaned_transcript", "")))

        doc.add_heading("Evaluator Notes", level=2)
        doc.add_paragraph(str(evaluation.get("notes", "")))

    doc.save(str(path))


def save_individual_reports(report: dict, output_dir: str) -> dict:
    """
    Save four report files:
    - Original-language Markdown
    - Original-language DOCX
    - English Markdown
    - English DOCX
    """

    english = _normalize_english_translation(
        report.get("english_translation", {})
    )

    # Keep normalized translation in the main report.
    report["english_translation"] = english

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    base_name = _safe_stem(
        report.get("source_filename", "recording")
    )

    original_md_path = out_path / f"{base_name}_original_report.md"
    original_docx_path = out_path / f"{base_name}_original_report.docx"

    english_md_path = out_path / f"{base_name}_english_report.md"
    english_docx_path = out_path / f"{base_name}_english_report.docx"

    original_md_content = build_markdown_report(report)
    english_md_content = build_english_markdown_report(report)

    original_md_path.write_text(
        original_md_content,
        encoding="utf-8"
    )

    english_md_path.write_text(
        english_md_content,
        encoding="utf-8"
    )

    _save_docx(
        report,
        original_docx_path,
        english=False
    )

    english_docx_data = {
        **english,
        "source_filename": report.get("source_filename", "Unknown"),
        "detected_language": report.get("detected_language", "Unknown"),
    }

    _save_docx(
        english_docx_data,
        english_docx_path,
        english=True
    )

    return {
        "original_markdown_path": str(original_md_path),
        "original_docx_path": str(original_docx_path),
        "original_markdown_content": original_md_content,

        "english_markdown_path": str(english_md_path),
        "english_docx_path": str(english_docx_path),
        "english_markdown_content": english_md_content,

        # Backward-compatible names for app.py.
        "markdown_path": str(original_md_path),
        "docx_path": str(original_docx_path),
        "markdown_content": original_md_content,
    }
