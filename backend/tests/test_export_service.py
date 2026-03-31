import pytest
import tempfile
import os
from app.services.export_service import export_to_docx, export_to_markdown


@pytest.fixture
def sample_proposal():
    return {
        "executive_summary": "This is the executive summary.",
        "company_background": "Our company has 10 years of experience.",
        "financial_proposal": "We propose Rs 50 lakhs annually."
    }


@pytest.fixture
def sample_metadata():
    return {
        "project_title": "Airport Advertising Contract",
        "issuer_name": "Mumbai Airport",
        "company_name": "Acme Ads",
        "strategy": "balanced",
        "score": 85,
        "win_probability": 0.65
    }


def test_export_to_docx_creates_file(sample_proposal, sample_metadata):
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        output_path = f.name

    try:
        result_path = export_to_docx(sample_proposal, sample_metadata, output_path)
        assert os.path.exists(result_path)
        assert result_path.endswith(".docx")
        assert os.path.getsize(result_path) > 0
    finally:
        if os.path.exists(output_path):
            os.unlink(output_path)


def test_export_to_docx_with_minimal_metadata(sample_proposal):
    """Test DOCX export with minimal metadata (no strategy)."""
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        output_path = f.name

    try:
        metadata = {
            "project_title": "Simple Project",
            "issuer_name": "Client Corp"
        }
        result_path = export_to_docx(sample_proposal, metadata, output_path)
        assert os.path.exists(result_path)
        assert os.path.getsize(result_path) > 0
    finally:
        if os.path.exists(output_path):
            os.unlink(output_path)


def test_export_to_docx_with_empty_proposal(sample_metadata):
    """Test DOCX export with empty proposal sections."""
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        output_path = f.name

    try:
        result_path = export_to_docx({}, sample_metadata, output_path)
        assert os.path.exists(result_path)
        assert os.path.getsize(result_path) > 0
    finally:
        if os.path.exists(output_path):
            os.unlink(output_path)


def test_export_to_markdown_returns_string(sample_proposal, sample_metadata):
    result = export_to_markdown(sample_proposal, sample_metadata)
    assert isinstance(result, str)
    assert "# Airport Advertising Contract" in result
    assert "executive summary" in result.lower()


def test_export_to_markdown_contains_all_sections(sample_proposal, sample_metadata):
    """Test that markdown export includes all proposal sections."""
    result = export_to_markdown(sample_proposal, sample_metadata)

    assert "## Executive Summary" in result
    assert "## Company Background" in result
    assert "## Financial Proposal" in result
    assert "This is the executive summary." in result
    assert "Our company has 10 years of experience." in result
    assert "We propose Rs 50 lakhs annually." in result


def test_export_to_markdown_contains_metadata(sample_proposal, sample_metadata):
    """Test that markdown export includes all metadata."""
    result = export_to_markdown(sample_proposal, sample_metadata)

    assert "**Submitted by:** Acme Ads" in result
    assert "**To:** Mumbai Airport" in result
    assert "**Strategy:** Balanced" in result
    assert "**Score:** 85/100" in result
    assert "**Win Probability:** 65%" in result


def test_export_to_markdown_without_strategy(sample_proposal):
    """Test markdown export when no strategy is provided."""
    metadata = {
        "project_title": "Simple Project",
        "issuer_name": "Client Corp",
        "company_name": "Our Company"
    }
    result = export_to_markdown(sample_proposal, metadata)

    assert "# Simple Project" in result
    assert "**Submitted by:** Our Company" in result
    assert "**Strategy:**" not in result


def test_export_to_markdown_uses_default_values():
    """Test that markdown export uses default values when metadata is missing."""
    result = export_to_markdown({}, {})

    assert "# Proposal" in result
    assert "**Submitted by:** Our Company" in result
    assert "**To:** Client" in result


def test_export_to_markdown_handles_custom_section_keys(sample_metadata):
    """Test markdown export with non-standard section keys."""
    proposal = {
        "custom_section": "This is custom content.",
        "another_custom": "More content here."
    }
    result = export_to_markdown(proposal, sample_metadata)

    # Custom keys should be title-cased with underscores replaced by spaces
    assert "## Custom Section" in result
    assert "## Another Custom" in result
    assert "This is custom content." in result
