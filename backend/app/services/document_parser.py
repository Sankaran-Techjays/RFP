import fitz  # PyMuPDF
from docx import Document
import os
from dataclasses import dataclass


@dataclass
class ParsedDocument:
    raw_text: str
    sections: list[dict]
    tables: list[list[list[str]]]
    page_count: int


def parse_pdf(filepath: str) -> ParsedDocument:
    """Extract text and structure from PDF."""
    doc = fitz.open(filepath)

    full_text = []
    sections = []
    tables = []
    current_section = {"title": "Introduction", "content": []}

    for page_num, page in enumerate(doc):
        text = page.get_text()
        full_text.append(text)

        lines = text.split("\n")
        for line in lines:
            stripped = line.strip()
            if stripped and stripped.isupper() and len(stripped) > 3 and len(stripped) < 100:
                if current_section["content"]:
                    sections.append(current_section)
                current_section = {"title": stripped, "content": []}
            elif stripped:
                current_section["content"].append(stripped)

        # Extract tables
        page_tables = page.find_tables()
        for table in page_tables:
            table_data = table.extract()
            if table_data:
                tables.append(table_data)

    if current_section["content"]:
        sections.append(current_section)

    page_count = len(doc)
    doc.close()

    return ParsedDocument(
        raw_text="\n".join(full_text),
        sections=sections,
        tables=tables,
        page_count=page_count
    )


def parse_docx(filepath: str) -> ParsedDocument:
    """Extract text and structure from Word document."""
    doc = Document(filepath)

    full_text = []
    sections = []
    tables = []
    current_section = {"title": "Introduction", "content": []}

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        full_text.append(text)

        if para.style.name.startswith("Heading"):
            if current_section["content"]:
                sections.append(current_section)
            current_section = {"title": text, "content": []}
        else:
            current_section["content"].append(text)

    if current_section["content"]:
        sections.append(current_section)

    # Extract tables
    for table in doc.tables:
        table_data = []
        for row in table.rows:
            row_data = [cell.text.strip() for cell in row.cells]
            table_data.append(row_data)
        if table_data:
            tables.append(table_data)

    return ParsedDocument(
        raw_text="\n".join(full_text),
        sections=sections,
        tables=tables,
        page_count=len(doc.paragraphs) // 30 + 1
    )


def parse_document(filepath: str) -> ParsedDocument:
    """Parse document based on file extension."""
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".pdf":
        return parse_pdf(filepath)
    elif ext in [".docx", ".doc"]:
        return parse_docx(filepath)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
