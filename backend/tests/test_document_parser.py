import pytest
import os
import tempfile
from docx import Document as DocxDocument
from app.services.document_parser import parse_document, parse_docx


@pytest.fixture
def sample_docx():
    """Create a sample Word document for testing."""
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        doc = DocxDocument()
        doc.add_heading("Request for Proposal", level=1)
        doc.add_paragraph("Airport Advertising Contract")
        doc.add_heading("Scoring Criteria", level=2)
        doc.add_paragraph("Experience: 25 points")
        doc.add_paragraph("Revenue Guarantee: 30 points")
        doc.save(f.name)
        yield f.name
    os.unlink(f.name)


def test_parse_docx(sample_docx):
    result = parse_document(sample_docx)
    assert result.raw_text is not None
    assert "Request for Proposal" in result.raw_text
    assert "Scoring Criteria" in result.raw_text


def test_parse_document_extracts_sections(sample_docx):
    result = parse_document(sample_docx)
    assert len(result.sections) > 0


def test_unsupported_file_type():
    with pytest.raises(ValueError):
        parse_document("test.txt")
