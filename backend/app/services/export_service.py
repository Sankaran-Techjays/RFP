from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from datetime import datetime
import os


def export_to_docx(
    proposal_sections: dict[str, str],
    metadata: dict,
    output_path: str
) -> str:
    """Export proposal to Word document."""
    doc = Document()

    # Title
    title = doc.add_heading(metadata.get("project_title", "Proposal"), 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Subtitle
    subtitle = doc.add_paragraph()
    subtitle.add_run(f"Submitted by: {metadata.get('company_name', 'Our Company')}")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph(f"Date: {datetime.now().strftime('%B %d, %Y')}")
    doc.add_paragraph(f"To: {metadata.get('issuer_name', 'Client')}")

    # Strategy info
    if metadata.get("strategy"):
        info = doc.add_paragraph()
        info.add_run(f"Strategy: {metadata['strategy'].title()} | ")
        info.add_run(f"Projected Score: {metadata.get('score', 'N/A')}/100 | ")
        info.add_run(f"Win Probability: {int(metadata.get('win_probability', 0) * 100)}%")

    doc.add_page_break()

    # Sections
    section_titles = {
        "executive_summary": "Executive Summary",
        "company_background": "Company Background",
        "technical_approach": "Technical Approach",
        "financial_proposal": "Financial Proposal",
        "team_and_resources": "Team & Resources",
        "references": "References",
        "why_choose_us": "Why Choose Us"
    }

    for key, content in proposal_sections.items():
        title = section_titles.get(key, key.replace("_", " ").title())
        doc.add_heading(title, level=1)
        doc.add_paragraph(content)
        doc.add_paragraph()

    doc.save(output_path)
    return output_path


def export_to_markdown(
    proposal_sections: dict[str, str],
    metadata: dict
) -> str:
    """Export proposal to Markdown format."""
    lines = []

    lines.append(f"# {metadata.get('project_title', 'Proposal')}")
    lines.append("")
    lines.append(f"**Submitted by:** {metadata.get('company_name', 'Our Company')}")
    lines.append(f"**To:** {metadata.get('issuer_name', 'Client')}")
    lines.append(f"**Date:** {datetime.now().strftime('%B %d, %Y')}")
    lines.append("")

    if metadata.get("strategy"):
        lines.append(f"**Strategy:** {metadata['strategy'].title()} | "
                    f"**Score:** {metadata.get('score', 'N/A')}/100 | "
                    f"**Win Probability:** {int(metadata.get('win_probability', 0) * 100)}%")
        lines.append("")

    lines.append("---")
    lines.append("")

    section_titles = {
        "executive_summary": "Executive Summary",
        "company_background": "Company Background",
        "technical_approach": "Technical Approach",
        "financial_proposal": "Financial Proposal",
        "team_and_resources": "Team & Resources",
        "references": "References",
        "why_choose_us": "Why Choose Us"
    }

    for key, content in proposal_sections.items():
        title = section_titles.get(key, key.replace("_", " ").title())
        lines.append(f"## {title}")
        lines.append("")
        lines.append(content)
        lines.append("")

    return "\n".join(lines)


def export_to_pdf(
    proposal_sections: dict[str, str],
    metadata: dict,
    output_path: str
) -> str:
    """Export proposal to PDF using reportlab."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_CENTER

    doc = SimpleDocTemplate(output_path, pagesize=letter,
                            leftMargin=inch, rightMargin=inch,
                            topMargin=inch, bottomMargin=inch)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        alignment=TA_CENTER,
        spaceAfter=12
    )
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=12,
        alignment=TA_CENTER,
        textColor='#666666',
        spaceAfter=6
    )
    heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=16,
        spaceBefore=20,
        spaceAfter=10,
        textColor='#333333'
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=12,
        leading=14
    )

    story = []

    # Title
    story.append(Paragraph(metadata.get('project_title', 'Proposal'), title_style))
    story.append(Spacer(1, 12))

    # Metadata
    story.append(Paragraph(f"Submitted by: {metadata.get('company_name', 'Our Company')}", subtitle_style))
    story.append(Paragraph(f"To: {metadata.get('issuer_name', 'Client')}", subtitle_style))
    story.append(Paragraph(f"Date: {datetime.now().strftime('%B %d, %Y')}", subtitle_style))

    if metadata.get("strategy"):
        story.append(Spacer(1, 12))
        info = f"Strategy: {metadata['strategy'].title()} | Score: {metadata.get('score', 'N/A')}/100 | Win Probability: {int(metadata.get('win_probability', 0) * 100)}%"
        story.append(Paragraph(info, subtitle_style))

    story.append(PageBreak())

    section_titles = {
        "executive_summary": "Executive Summary",
        "company_background": "Company Background",
        "technical_approach": "Technical Approach",
        "financial_proposal": "Financial Proposal",
        "team_and_resources": "Team & Resources",
        "references": "References",
        "why_choose_us": "Why Choose Us"
    }

    for key, content in proposal_sections.items():
        title = section_titles.get(key, key.replace("_", " ").title())
        story.append(Paragraph(title, heading_style))

        # Split content into paragraphs
        paragraphs = content.split("\n\n")
        for para in paragraphs:
            if para.strip():
                # Escape special characters for reportlab
                safe_para = para.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(safe_para, body_style))

    doc.build(story)
    return output_path
