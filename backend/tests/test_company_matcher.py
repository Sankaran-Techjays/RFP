import pytest
import uuid
from unittest.mock import MagicMock, patch
from app.services.company_matcher import match_company_to_criteria, CriterionMatch
from app.models.historical_proposal import ProposalOutcome


@pytest.fixture
def mock_company():
    """Create a mock Company object."""
    company = MagicMock()
    company.id = uuid.uuid4()
    company.name = "Test Company Inc"
    company.industry = "Technology"
    company.founded_year = 2010
    company.employee_count = 500
    company.annual_revenue = 50000000.0
    company.certifications = ["ISO 9001", "SOC 2"]
    company.capabilities = ["Software Development", "Cloud Services"]
    company.regions = ["North America", "Europe"]
    company.company_metadata = {"specialties": ["AI", "ML"]}
    return company


@pytest.fixture
def mock_criteria():
    """Create mock ScoringCriterion objects."""
    criterion1 = MagicMock()
    criterion1.id = uuid.uuid4()
    criterion1.name = "Technical Capability"
    criterion1.max_points = 30.0
    criterion1.description = "Evaluate technical skills and expertise"
    criterion1.evaluation_method = "qualitative"

    criterion2 = MagicMock()
    criterion2.id = uuid.uuid4()
    criterion2.name = "Past Performance"
    criterion2.max_points = 20.0
    criterion2.description = "Review of past contract performance"
    criterion2.evaluation_method = "quantitative"

    return [criterion1, criterion2]


@pytest.fixture
def mock_historical_proposals():
    """Create mock HistoricalProposal objects."""
    prop1 = MagicMock()
    prop1.rfp_title = "Government IT Services Contract"
    prop1.outcome = ProposalOutcome.WON
    prop1.score_received = 85.0
    prop1.score_breakdown = {"technical": 28, "past_performance": 18, "price": 39}

    prop2 = MagicMock()
    prop2.rfp_title = "Enterprise Software Implementation"
    prop2.outcome = ProposalOutcome.LOST
    prop2.score_received = 72.0
    prop2.score_breakdown = {"technical": 22, "past_performance": 15, "price": 35}

    return [prop1, prop2]


@pytest.fixture
def mock_llm_service():
    """Create a mock LLM service."""
    with patch("app.services.company_matcher.get_llm_service") as mock_get_llm:
        mock_llm = MagicMock()
        mock_get_llm.return_value = mock_llm
        yield mock_llm


def test_match_company_to_criteria_returns_list_of_criterion_match(
    mock_company, mock_criteria, mock_historical_proposals, mock_llm_service
):
    """Test that match_company_to_criteria returns a list of CriterionMatch objects."""
    mock_llm_service.generate_json.return_value = {
        "estimated_score": 25.0,
        "justification": "Strong technical capabilities demonstrated",
        "evidence": ["ISO 9001 certified", "500+ employees"],
        "gaps": ["Limited government experience"],
        "improvement_suggestions": ["Obtain FedRAMP certification"]
    }

    results = match_company_to_criteria(mock_company, mock_criteria, mock_historical_proposals)

    assert isinstance(results, list)
    assert len(results) == 2
    assert all(isinstance(r, CriterionMatch) for r in results)


def test_match_company_handles_multiple_criteria(
    mock_company, mock_criteria, mock_historical_proposals, mock_llm_service
):
    """Test that all criteria are processed and matched."""
    mock_llm_service.generate_json.side_effect = [
        {
            "estimated_score": 25.0,
            "justification": "Strong technical capabilities",
            "evidence": ["Cloud Services expertise"],
            "gaps": ["No ML certification"],
            "improvement_suggestions": ["Get AWS ML certification"]
        },
        {
            "estimated_score": 18.0,
            "justification": "Good past performance record",
            "evidence": ["Won previous government contract"],
            "gaps": ["Recent loss"],
            "improvement_suggestions": ["Document lessons learned"]
        }
    ]

    results = match_company_to_criteria(mock_company, mock_criteria, mock_historical_proposals)

    assert len(results) == 2
    assert results[0].estimated_score == 25.0
    assert results[0].max_score == 30.0
    assert results[1].estimated_score == 18.0
    assert results[1].max_score == 20.0
    assert mock_llm_service.generate_json.call_count == 2


def test_match_company_falls_back_to_50_percent_on_llm_error(
    mock_company, mock_criteria, mock_historical_proposals, mock_llm_service
):
    """Test that LLM errors result in 50% score fallback."""
    mock_llm_service.generate_json.side_effect = Exception("LLM service unavailable")

    results = match_company_to_criteria(mock_company, mock_criteria, mock_historical_proposals)

    assert len(results) == 2
    # First criterion has max_points of 30, so 50% = 15
    assert results[0].estimated_score == 15.0
    assert results[0].max_score == 30.0
    assert "Error during matching" in results[0].justification
    assert results[0].gaps == ["Unable to analyze"]
    # Second criterion has max_points of 20, so 50% = 10
    assert results[1].estimated_score == 10.0
    assert results[1].max_score == 20.0


def test_match_company_handles_empty_historical_proposals(
    mock_company, mock_criteria, mock_llm_service
):
    """Test that empty historical proposals are handled gracefully."""
    mock_llm_service.generate_json.return_value = {
        "estimated_score": 20.0,
        "justification": "No past performance data available",
        "evidence": ["Current certifications only"],
        "gaps": ["No historical track record"],
        "improvement_suggestions": ["Build proposal history"]
    }

    results = match_company_to_criteria(mock_company, mock_criteria, [])

    assert len(results) == 2
    assert all(isinstance(r, CriterionMatch) for r in results)
    # Verify the prompt was called (LLM service was invoked)
    assert mock_llm_service.generate_json.call_count == 2


def test_match_company_caps_score_at_max_points(
    mock_company, mock_criteria, mock_historical_proposals, mock_llm_service
):
    """Test that estimated scores are capped at max_points."""
    mock_llm_service.generate_json.return_value = {
        "estimated_score": 100.0,  # Exceeds max_points
        "justification": "Exceptional match",
        "evidence": ["All requirements met"],
        "gaps": [],
        "improvement_suggestions": []
    }

    results = match_company_to_criteria(mock_company, mock_criteria, mock_historical_proposals)

    # First criterion max is 30, second is 20
    assert results[0].estimated_score == 30.0
    assert results[1].estimated_score == 20.0


def test_match_company_handles_missing_optional_fields(mock_criteria, mock_llm_service):
    """Test that missing optional company fields are handled."""
    minimal_company = MagicMock()
    minimal_company.id = uuid.uuid4()
    minimal_company.name = "Minimal Company"
    minimal_company.industry = None
    minimal_company.founded_year = None
    minimal_company.employee_count = None
    minimal_company.annual_revenue = None
    minimal_company.certifications = None
    minimal_company.capabilities = None
    minimal_company.regions = None
    minimal_company.company_metadata = None

    mock_llm_service.generate_json.return_value = {
        "estimated_score": 10.0,
        "justification": "Limited company information",
        "evidence": [],
        "gaps": ["Missing company details"],
        "improvement_suggestions": ["Provide more company information"]
    }

    results = match_company_to_criteria(minimal_company, mock_criteria, [])

    assert len(results) == 2
    assert all(isinstance(r, CriterionMatch) for r in results)


def test_criterion_match_dataclass_attributes():
    """Test CriterionMatch dataclass has expected attributes."""
    match = CriterionMatch(
        criterion_id="test-id",
        estimated_score=25.0,
        max_score=30.0,
        justification="Test justification",
        evidence=["Evidence 1", "Evidence 2"],
        gaps=["Gap 1"],
        improvement_suggestions=["Suggestion 1"]
    )

    assert match.criterion_id == "test-id"
    assert match.estimated_score == 25.0
    assert match.max_score == 30.0
    assert match.justification == "Test justification"
    assert len(match.evidence) == 2
    assert len(match.gaps) == 1
    assert len(match.improvement_suggestions) == 1
