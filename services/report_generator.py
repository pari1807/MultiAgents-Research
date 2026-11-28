"""Deterministic report exports from validated report JSON."""

from __future__ import annotations

from io import BytesIO
from xml.sax.saxutils import escape


def to_markdown(report: dict) -> str:
    lines = ["# Literature Review", "", f"**Research question:** {report['research_question']}", "",
             report["corpus_overview"], "", "## Introduction", "", report["introduction"], "",
             "## Thematic literature review", ""]
    for theme, claims in report.get("thematic_review", {}).items():
        lines.extend([f"### {theme}", "", *(f"- {claim}" for claim in claims), ""])
    lines.extend(["## Research methodologies", ""])
    lines.extend(f"- {item}" for item in report.get("methodologies", []))
    if not report.get("methodologies"):
        lines.append("No methodology claims passed fact checking.")
    lines.extend(["", "## Major findings", ""])
    for claim in report.get("major_findings", []):
        lines.append(f"- {claim['claim']} {' '.join(claim['citations'])}")
    lines.extend(["", "## Contradictory research findings", ""])
    if not report.get("contradiction_analysis_complete", True):
        lines.append("Contradiction analysis is incomplete.")
    for item in report.get("contradictions", []):
        a, b = item["position_a"], item["position_b"]
        lines.append(f"- {a['claim']} {' '.join(a.get('citations', []))} "
                     f"versus {b['claim']} {' '.join(b.get('citations', []))}.")
    lines.extend(["", "## Research gaps and limitations", ""])
    lines.extend(f"- {item}" for item in report.get("research_gaps_and_limitations", []))
    lines.extend(["", "## Unsupported claims removed", ""])
    lines.extend(f"- {item}" for item in report.get("unsupported_claims_removed", []))
    lines.extend(["", "## Source bibliography", ""])
    for item in report.get("bibliography", []):
        authors = item.get("authors") or "Author metadata unavailable"
        year = item.get("publication_year") or "Year unavailable"
        lines.append(f"- [{item['paper_id']}] {authors} ({year}). *{item['title']}*. "
                     f"File: {item['filename']}." + (f" DOI: {item['doi']}." if item.get("doi") else ""))
    lines.append("")
    return "\n".join(lines)


def to_pdf(markdown: str) -> bytes:
    """Create a readable PDF export using reportlab, escaping all report text."""
    try:
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    except ImportError as exc:
        raise RuntimeError("PDF export requires reportlab") from exc
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter, rightMargin=.75 * inch,
                            leftMargin=.75 * inch, topMargin=.7 * inch, bottomMargin=.7 * inch)
    styles = getSampleStyleSheet()
    styles["BodyText"].alignment = TA_LEFT
    story = []
    for line in markdown.splitlines():
        if not line.strip():
            story.append(Spacer(1, 6))
            continue
        if line.startswith("# "):
            style, content = "Title", line[2:]
        elif line.startswith("## "):
            style, content = "Heading1", line[3:]
        elif line.startswith("### "):
            style, content = "Heading2", line[4:]
        else:
            style, content = "BodyText", line.removeprefix("- ")
        story.append(Paragraph(escape(content), styles[style]))
        story.append(Spacer(1, 3))
    doc.build(story)
    return output.getvalue()

