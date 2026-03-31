import sys
import pytest
from unittest.mock import MagicMock, patch
from dataclasses import dataclass

# Mock the google.generativeai module before importing criteria_extractor
sys.modules["google.generativeai"] = MagicMock()
sys.modules["google"] = MagicMock()

from app.services.criteria_extractor import (
    extract_criteria,
    ExtractedCriterion,
    ExtractedRFPData,
)
from app.services.document_parser import ParsedDocument


@pytest.fixture
def sample_parsed_doc():
    """Create a sample parsed document for testing."""
    return ParsedDocument(
        raw_text="Sample RFP document text for testing purposes.",
        sections=[
            {"title": "Introduction", "content": ["This is a sample RFP."]},
            {"title": "Requirements", "content": ["Must have experience."]},
        ],
        tables=[
            [
                ["Criterion", "Points", "Description"],
                ["Technical Approach", "30", "Quality of proposed solution"],
                ["Experience", "25", "Relevant past experience"],
            ]
        ],
        page_count=5,
    )


@pytest.fixture
def full_llm_response():
    """Complete LLM response with all fields."""
    return {
        "issuer": {
            "name": "Acme Corporation",
            "industry": "Technology",
        },
        "project": {
            "title": "Cloud Migration Services",
            "description": "Migration of on-premise systems to cloud infrastructure",
            "deadline": "2024-06-15",
        },
        "scoring_criteria": [
            {
                "name": "Technical Approach",
                "max_points": 30,
                "description": "Quality and feasibility of proposed technical solution",
                "evaluation_method": "qualitative",
                "confidence": 0.95,
            },
            {
                "name": "Experience",
                "max_points": 25,
                "description": "Relevant past project experience",
                "evaluation_method": "quantitative",
                "confidence": 0.90,
            },
            {
                "name": "Compliance",
                "max_points": 10,
                "description": "Meeting all mandatory requirements",
                "evaluation_method": "binary",
                "confidence": 0.85,
            },
        ],
        "required_sections": [
            "Executive Summary",
            "Technical Approach",
            "Past Performance",
            "Pricing",
        ],
        "overall_confidence": 0.88,
    }


@pytest.fixture
def minimal_llm_response():
    """LLM response with minimal/missing fields."""
    return {
        "issuer": {},
        "project": {},
        "scoring_criteria": [
            {
                "name": "General Evaluation",
            }
        ],
    }


@pytest.fixture
def empty_llm_response():
    """LLM response with empty data."""
    return {}


class TestExtractCriteria:
    """Tests for the extract_criteria function."""

    def test_extract_criteria_returns_structured_data(
        self, sample_parsed_doc, full_llm_response
    ):
        """Test that extract_criteria returns properly structured ExtractedRFPData."""
        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            result = extract_criteria(sample_parsed_doc)

            assert isinstance(result, ExtractedRFPData)
            assert result.issuer_name == "Acme Corporation"
            assert result.issuer_industry == "Technology"
            assert result.project_title == "Cloud Migration Services"
            assert result.project_description == "Migration of on-premise systems to cloud infrastructure"
            assert result.submission_deadline == "2024-06-15"
            assert result.confidence == 0.88
            assert len(result.required_sections) == 4
            assert "Executive Summary" in result.required_sections

    def test_extract_criteria_converts_criteria_list(
        self, sample_parsed_doc, full_llm_response
    ):
        """Test that scoring criteria are properly converted to ExtractedCriterion objects."""
        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            result = extract_criteria(sample_parsed_doc)

            assert len(result.criteria) == 3

            # Check first criterion
            tech_criterion = result.criteria[0]
            assert isinstance(tech_criterion, ExtractedCriterion)
            assert tech_criterion.name == "Technical Approach"
            assert tech_criterion.max_points == 30
            assert tech_criterion.description == "Quality and feasibility of proposed technical solution"
            assert tech_criterion.evaluation_method == "qualitative"
            assert tech_criterion.confidence == 0.95

            # Check second criterion
            exp_criterion = result.criteria[1]
            assert exp_criterion.name == "Experience"
            assert exp_criterion.max_points == 25
            assert exp_criterion.evaluation_method == "quantitative"

            # Check third criterion (binary evaluation)
            compliance_criterion = result.criteria[2]
            assert compliance_criterion.name == "Compliance"
            assert compliance_criterion.evaluation_method == "binary"

    def test_extract_criteria_handles_missing_fields_with_defaults(
        self, sample_parsed_doc, minimal_llm_response
    ):
        """Test that missing fields are handled with sensible defaults."""
        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = minimal_llm_response
            mock_get_llm.return_value = mock_llm

            result = extract_criteria(sample_parsed_doc)

            # Check defaults for issuer
            assert result.issuer_name == "Unknown"
            assert result.issuer_industry == "Unknown"

            # Check defaults for project
            assert result.project_title == "Untitled RFP"
            assert result.project_description == ""
            assert result.submission_deadline is None

            # Check defaults for criteria
            assert len(result.criteria) == 1
            criterion = result.criteria[0]
            assert criterion.name == "General Evaluation"
            assert criterion.max_points == 10  # default
            assert criterion.description == ""  # default
            assert criterion.evaluation_method == "qualitative"  # default
            assert criterion.confidence == 0.7  # default

            # Check defaults for other fields
            assert result.required_sections == []
            assert result.confidence == 0.7

    def test_extract_criteria_handles_empty_response(
        self, sample_parsed_doc, empty_llm_response
    ):
        """Test that completely empty response is handled gracefully."""
        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = empty_llm_response
            mock_get_llm.return_value = mock_llm

            result = extract_criteria(sample_parsed_doc)

            assert result.issuer_name == "Unknown"
            assert result.issuer_industry == "Unknown"
            assert result.project_title == "Untitled RFP"
            assert result.project_description == ""
            assert result.submission_deadline is None
            assert result.criteria == []
            assert result.required_sections == []
            assert result.confidence == 0.7

    def test_extract_criteria_calls_llm_with_document_content(
        self, sample_parsed_doc, full_llm_response
    ):
        """Test that the LLM is called with the document content."""
        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            extract_criteria(sample_parsed_doc)

            mock_llm.generate_json.assert_called_once()
            call_args = mock_llm.generate_json.call_args[0][0]

            # Verify document text is included in prompt
            assert sample_parsed_doc.raw_text in call_args

            # Verify table content is included
            assert "Technical Approach" in call_args
            assert "30" in call_args

    def test_extract_criteria_handles_document_without_tables(
        self, full_llm_response
    ):
        """Test handling of documents with no tables."""
        doc_without_tables = ParsedDocument(
            raw_text="Simple document without tables.",
            sections=[],
            tables=[],
            page_count=1,
        )

        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            result = extract_criteria(doc_without_tables)

            call_args = mock_llm.generate_json.call_args[0][0]
            assert "No tables found" in call_args
            assert isinstance(result, ExtractedRFPData)

    def test_extract_criteria_truncates_long_documents(self, full_llm_response):
        """Test that very long documents are truncated."""
        long_text = "A" * 20000  # Longer than 15000 char limit
        long_doc = ParsedDocument(
            raw_text=long_text,
            sections=[],
            tables=[],
            page_count=50,
        )

        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            extract_criteria(long_doc)

            call_args = mock_llm.generate_json.call_args[0][0]
            # The full 20000 chars should NOT be in the prompt
            assert long_text not in call_args
            # But the truncated version (15000 chars) should be
            assert "A" * 15000 in call_args

    def test_extract_criteria_limits_table_rows(self, full_llm_response):
        """Test that tables with many rows are limited."""
        large_table = [["Row", "Data"]] + [[f"Row {i}", f"Data {i}"] for i in range(20)]
        doc_with_large_table = ParsedDocument(
            raw_text="Document with large table.",
            sections=[],
            tables=[large_table],
            page_count=1,
        )

        with patch("app.services.criteria_extractor.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            extract_criteria(doc_with_large_table)

            call_args = mock_llm.generate_json.call_args[0][0]
            # Should include early rows
            assert "Row 0" in call_args
            # Should NOT include rows beyond limit (10)
            assert "Row 15" not in call_args


class TestExtractedCriterion:
    """Tests for the ExtractedCriterion dataclass."""

    def test_criterion_creation(self):
        """Test that ExtractedCriterion can be created with all fields."""
        criterion = ExtractedCriterion(
            name="Test Criterion",
            max_points=50,
            description="A test description",
            evaluation_method="quantitative",
            confidence=0.85,
        )

        assert criterion.name == "Test Criterion"
        assert criterion.max_points == 50
        assert criterion.description == "A test description"
        assert criterion.evaluation_method == "quantitative"
        assert criterion.confidence == 0.85


class TestExtractedRFPData:
    """Tests for the ExtractedRFPData dataclass."""

    def test_rfp_data_creation(self):
        """Test that ExtractedRFPData can be created with all fields."""
        criteria = [
            ExtractedCriterion(
                name="Test",
                max_points=10,
                description="",
                evaluation_method="qualitative",
                confidence=0.8,
            )
        ]

        rfp_data = ExtractedRFPData(
            issuer_name="Test Corp",
            issuer_industry="Finance",
            project_title="Test Project",
            project_description="A test project",
            submission_deadline="2024-12-31",
            criteria=criteria,
            required_sections=["Section 1", "Section 2"],
            confidence=0.9,
        )

        assert rfp_data.issuer_name == "Test Corp"
        assert rfp_data.issuer_industry == "Finance"
        assert rfp_data.project_title == "Test Project"
        assert rfp_data.project_description == "A test project"
        assert rfp_data.submission_deadline == "2024-12-31"
        assert len(rfp_data.criteria) == 1
        assert len(rfp_data.required_sections) == 2
        assert rfp_data.confidence == 0.9

    def test_rfp_data_with_null_deadline(self):
        """Test that ExtractedRFPData accepts None for deadline."""
        rfp_data = ExtractedRFPData(
            issuer_name="Test",
            issuer_industry="Tech",
            project_title="Project",
            project_description="",
            submission_deadline=None,
            criteria=[],
            required_sections=[],
            confidence=0.5,
        )

        assert rfp_data.submission_deadline is None
