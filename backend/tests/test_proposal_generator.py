import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_llm_service():
    with patch("app.services.proposal_generator.get_llm_service") as mock:
        mock_service = MagicMock()
        mock.return_value = mock_service
        yield mock_service


@pytest.fixture
def sample_rfp_data():
    return {
        "issuer_name": "City of Springfield",
        "project_title": "IT Infrastructure Modernization",
        "criteria": [
            {"name": "Technical Approach", "max_points": 40, "our_score": 35},
            {"name": "Price", "max_points": 30, "our_score": 25},
            {"name": "Experience", "max_points": 30, "our_score": 28},
        ]
    }


@pytest.fixture
def sample_company_data():
    return {
        "name": "TechCorp Solutions",
        "industry": "Information Technology",
        "certifications": ["ISO 27001", "CMMI Level 3"],
        "capabilities": ["Cloud Migration", "Network Security", "Data Analytics"]
    }


@pytest.fixture
def sample_strategy():
    return {
        "type": "balanced",
        "variable_values": {"bid_amount": 500000, "timeline": "6 months"},
        "projected_score": 88,
        "win_probability": 0.72
    }


def test_generate_proposal_returns_all_sections(
    mock_llm_service, sample_rfp_data, sample_company_data, sample_strategy
):
    from app.services.proposal_generator import generate_proposal

    mock_llm_service.generate_json.return_value = {
        "executive_summary": "This is the executive summary.",
        "company_background": "TechCorp has been in business since 2010.",
        "technical_approach": "Our approach involves modern cloud solutions.",
        "financial_proposal": "We propose a fixed price of $500,000.",
        "team_and_resources": "Our team includes certified professionals.",
        "references": "We have completed similar projects for major clients.",
        "why_choose_us": "Our unique combination of experience and innovation."
    }

    result = generate_proposal(sample_rfp_data, sample_company_data, sample_strategy)

    assert "executive_summary" in result
    assert "company_background" in result
    assert "technical_approach" in result
    assert "financial_proposal" in result
    assert "team_and_resources" in result
    assert "references" in result
    assert "why_choose_us" in result
    mock_llm_service.generate_json.assert_called_once()


def test_generate_proposal_filters_specific_sections(
    mock_llm_service, sample_rfp_data, sample_company_data, sample_strategy
):
    from app.services.proposal_generator import generate_proposal

    mock_llm_service.generate_json.return_value = {
        "executive_summary": "This is the executive summary.",
        "company_background": "TechCorp has been in business since 2010.",
        "technical_approach": "Our approach involves modern cloud solutions.",
        "financial_proposal": "We propose a fixed price of $500,000.",
        "team_and_resources": "Our team includes certified professionals.",
        "references": "We have completed similar projects for major clients.",
        "why_choose_us": "Our unique combination of experience and innovation."
    }

    result = generate_proposal(
        sample_rfp_data,
        sample_company_data,
        sample_strategy,
        sections=["executive_summary", "technical_approach"]
    )

    assert "executive_summary" in result
    assert "technical_approach" in result
    assert "company_background" not in result
    assert "financial_proposal" not in result


def test_generate_proposal_returns_all_when_sections_is_all(
    mock_llm_service, sample_rfp_data, sample_company_data, sample_strategy
):
    from app.services.proposal_generator import generate_proposal

    mock_llm_service.generate_json.return_value = {
        "executive_summary": "Summary",
        "company_background": "Background",
        "technical_approach": "Approach",
        "financial_proposal": "Financial",
        "team_and_resources": "Team",
        "references": "References",
        "why_choose_us": "Why us"
    }

    result = generate_proposal(
        sample_rfp_data,
        sample_company_data,
        sample_strategy,
        sections=["all"]
    )

    assert len(result) == 7


def test_generate_proposal_handles_empty_criteria(
    mock_llm_service, sample_company_data, sample_strategy
):
    from app.services.proposal_generator import generate_proposal

    rfp_data = {
        "issuer_name": "Test Issuer",
        "project_title": "Test Project",
        "criteria": []
    }

    mock_llm_service.generate_json.return_value = {
        "executive_summary": "Summary for project with no criteria."
    }

    result = generate_proposal(rfp_data, sample_company_data, sample_strategy)

    assert "executive_summary" in result
    call_args = mock_llm_service.generate_json.call_args[0][0]
    assert "No criteria specified" in call_args


def test_generate_proposal_handles_missing_company_fields(
    mock_llm_service, sample_rfp_data, sample_strategy
):
    from app.services.proposal_generator import generate_proposal

    company_data = {
        "name": "Minimal Company"
        # Missing industry, certifications, capabilities
    }

    mock_llm_service.generate_json.return_value = {
        "executive_summary": "Summary"
    }

    result = generate_proposal(sample_rfp_data, company_data, sample_strategy)

    assert "executive_summary" in result
    call_args = mock_llm_service.generate_json.call_args[0][0]
    assert "Minimal Company" in call_args


def test_generate_proposal_formats_strategy_correctly(
    mock_llm_service, sample_rfp_data, sample_company_data
):
    from app.services.proposal_generator import generate_proposal

    strategy = {
        "type": "aggressive",
        "variable_values": {"bid_amount": 400000},
        "projected_score": 92,
        "win_probability": 0.85
    }

    mock_llm_service.generate_json.return_value = {
        "executive_summary": "Aggressive summary"
    }

    result = generate_proposal(sample_rfp_data, sample_company_data, strategy)

    call_args = mock_llm_service.generate_json.call_args[0][0]
    assert "AGGRESSIVE" in call_args
    assert "92" in call_args
    assert "85%" in call_args


def test_generate_proposal_handles_empty_strategy_values(
    mock_llm_service, sample_rfp_data, sample_company_data
):
    from app.services.proposal_generator import generate_proposal

    strategy = {
        "type": "conservative",
        "variable_values": {},
        "projected_score": 75,
        "win_probability": 0.60
    }

    mock_llm_service.generate_json.return_value = {
        "executive_summary": "Conservative summary"
    }

    result = generate_proposal(sample_rfp_data, sample_company_data, strategy)

    call_args = mock_llm_service.generate_json.call_args[0][0]
    assert "Standard terms" in call_args
