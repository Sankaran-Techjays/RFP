import sys
import pytest
from unittest.mock import MagicMock, patch

# Mock the google.generativeai module before importing competitor_simulator
sys.modules["google.generativeai"] = MagicMock()
sys.modules["google"] = MagicMock()

from app.services.competitor_simulator import (
    simulate_competitors,
    SimulatedCompetitorData,
)


@pytest.fixture
def sample_criteria():
    """Sample scoring criteria for testing."""
    return [
        {
            "name": "Technical Approach",
            "max_points": 30,
            "description": "Quality of proposed technical solution"
        },
        {
            "name": "Experience",
            "max_points": 25,
            "description": "Relevant past project experience"
        },
        {
            "name": "Price",
            "max_points": 25,
            "description": "Cost competitiveness"
        },
        {
            "name": "Management Plan",
            "max_points": 20,
            "description": "Project management approach"
        }
    ]


@pytest.fixture
def full_llm_response():
    """Complete LLM response with all competitor data."""
    return {
        "competitors": [
            {
                "name": "Legacy Solutions Inc",
                "archetype": "incumbent",
                "profile": {
                    "description": "Current service provider with deep client relationships",
                    "strengths": ["Existing relationship", "Domain knowledge"],
                    "weaknesses": ["Higher prices", "Legacy technology"],
                    "market_position": "Dominant player in this account",
                    "likely_strategy": "Leverage relationship, emphasize continuity"
                },
                "predicted_scores": {
                    "Technical Approach": 75,
                    "Experience": 90,
                    "Price": 60,
                    "Management Plan": 80
                },
                "predicted_total_score": 76.25,
                "predicted_bid_multiplier": 1.15,
                "threat_level": "high",
                "reasoning": "Strong incumbent advantage with existing relationship",
                "advantage_over_us": "Already knows the client's systems and processes",
                "weakness_to_exploit": "May be complacent, higher pricing"
            },
            {
                "name": "Disrupt Tech Solutions",
                "archetype": "newcomer",
                "profile": {
                    "description": "Aggressive startup looking to win market share",
                    "strengths": ["Low prices", "Modern technology"],
                    "weaknesses": ["Limited track record", "Small team"],
                    "market_position": "Emerging challenger",
                    "likely_strategy": "Undercut on price, promise innovation"
                },
                "predicted_scores": {
                    "Technical Approach": 85,
                    "Experience": 55,
                    "Price": 95,
                    "Management Plan": 65
                },
                "predicted_total_score": 75.0,
                "predicted_bid_multiplier": 0.75,
                "threat_level": "medium",
                "reasoning": "Price competitive but lacks experience",
                "advantage_over_us": "Can offer significantly lower pricing",
                "weakness_to_exploit": "Limited references and proven track record"
            },
            {
                "name": "GlobalCorp Services",
                "archetype": "giant",
                "profile": {
                    "description": "Fortune 500 company with vast resources",
                    "strengths": ["Brand recognition", "Global reach", "Financial stability"],
                    "weaknesses": ["Bureaucratic", "Less personalized service"],
                    "market_position": "Industry leader across multiple sectors",
                    "likely_strategy": "Emphasize scale and reliability"
                },
                "predicted_scores": {
                    "Technical Approach": 80,
                    "Experience": 85,
                    "Price": 70,
                    "Management Plan": 75
                },
                "predicted_total_score": 77.5,
                "predicted_bid_multiplier": 1.05,
                "threat_level": "high",
                "reasoning": "Strong brand and resources make them formidable",
                "advantage_over_us": "Greater financial backing and brand trust",
                "weakness_to_exploit": "May not provide dedicated attention to this account"
            },
            {
                "name": "NicheExperts LLC",
                "archetype": "specialist",
                "profile": {
                    "description": "Boutique firm specializing in this exact domain",
                    "strengths": ["Deep expertise", "Specialized tools"],
                    "weaknesses": ["Limited capacity", "Narrow focus"],
                    "market_position": "Recognized expert in the niche",
                    "likely_strategy": "Highlight specialized expertise"
                },
                "predicted_scores": {
                    "Technical Approach": 92,
                    "Experience": 80,
                    "Price": 75,
                    "Management Plan": 78
                },
                "predicted_total_score": 81.35,
                "predicted_bid_multiplier": 1.0,
                "threat_level": "high",
                "reasoning": "Exceptional technical expertise in this area",
                "advantage_over_us": "More specialized knowledge and tools",
                "weakness_to_exploit": "May struggle with scale requirements"
            }
        ]
    }


@pytest.fixture
def minimal_llm_response():
    """LLM response with minimal data."""
    return {
        "competitors": [
            {
                "name": "Generic Competitor"
            }
        ]
    }


@pytest.fixture
def empty_llm_response():
    """LLM response with no competitors."""
    return {}


class TestSimulateCompetitors:
    """Tests for the simulate_competitors function."""

    def test_simulate_competitors_returns_list(self, sample_criteria, full_llm_response):
        """Test that simulate_competitors returns a list of SimulatedCompetitorData."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            result = simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="Our Company",
                company_industry="IT Services",
                company_capabilities=["Cloud", "DevOps"],
                company_certifications=["AWS", "Azure"]
            )

            assert isinstance(result, list)
            assert len(result) == 4
            for competitor in result:
                assert isinstance(competitor, SimulatedCompetitorData)

    def test_simulate_competitors_has_required_fields(self, sample_criteria, full_llm_response):
        """Test that each competitor has all required fields populated."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            result = simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="Our Company",
                company_industry="IT Services",
                company_capabilities=["Cloud", "DevOps"],
                company_certifications=["AWS", "Azure"]
            )

            # Check incumbent competitor
            incumbent = result[0]
            assert incumbent.competitor_name == "Legacy Solutions Inc"
            assert incumbent.archetype == "incumbent"
            assert incumbent.profile is not None
            assert isinstance(incumbent.profile, dict)
            assert incumbent.predicted_scores is not None
            assert isinstance(incumbent.predicted_scores, dict)
            assert incumbent.predicted_total_score == 76.25
            assert incumbent.threat_level == "high"
            assert incumbent.reasoning != ""
            assert incumbent.advantage_over_us != ""
            assert incumbent.weakness_to_exploit != ""

    def test_simulate_competitors_archetypes(self, sample_criteria, full_llm_response):
        """Test that all expected archetypes are present."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            result = simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="Our Company",
                company_industry="IT Services",
                company_capabilities=["Cloud"],
                company_certifications=["AWS"]
            )

            archetypes = [c.archetype for c in result]
            assert "incumbent" in archetypes
            assert "newcomer" in archetypes
            assert "giant" in archetypes
            assert "specialist" in archetypes

    def test_simulate_competitors_calculates_bid_amount(self, sample_criteria, full_llm_response):
        """Test that bid amounts are calculated from multipliers."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            estimated_value = 500000
            result = simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="Our Company",
                company_industry="IT Services",
                company_capabilities=["Cloud"],
                company_certifications=["AWS"],
                estimated_project_value=estimated_value
            )

            # Incumbent has multiplier 1.15
            incumbent = result[0]
            assert incumbent.predicted_bid_amount == estimated_value * 1.15

            # Newcomer has multiplier 0.75
            newcomer = result[1]
            assert newcomer.predicted_bid_amount == estimated_value * 0.75

    def test_simulate_competitors_handles_minimal_response(self, sample_criteria, minimal_llm_response):
        """Test that minimal LLM response is handled with defaults."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = minimal_llm_response
            mock_get_llm.return_value = mock_llm

            result = simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="Our Company",
                company_industry="IT Services",
                company_capabilities=["Cloud"],
                company_certifications=["AWS"]
            )

            assert len(result) == 1
            competitor = result[0]
            assert competitor.competitor_name == "Generic Competitor"
            assert competitor.archetype == "unknown"
            assert competitor.profile == {}
            assert competitor.predicted_scores == {}
            assert competitor.predicted_total_score == 0.0
            assert competitor.threat_level == "medium"
            assert competitor.reasoning == ""
            assert competitor.advantage_over_us == ""
            assert competitor.weakness_to_exploit == ""

    def test_simulate_competitors_handles_empty_response(self, sample_criteria, empty_llm_response):
        """Test that empty LLM response returns empty list."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = empty_llm_response
            mock_get_llm.return_value = mock_llm

            result = simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="Our Company",
                company_industry="IT Services",
                company_capabilities=["Cloud"],
                company_certifications=["AWS"]
            )

            assert isinstance(result, list)
            assert len(result) == 0

    def test_simulate_competitors_handles_llm_error(self, sample_criteria):
        """Test that LLM errors are propagated appropriately."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.side_effect = RuntimeError("LLM service unavailable")
            mock_get_llm.return_value = mock_llm

            with pytest.raises(RuntimeError) as exc_info:
                simulate_competitors(
                    issuer_name="Acme Corporation",
                    issuer_industry="Technology",
                    project_title="Cloud Migration",
                    project_description="Migration to cloud infrastructure",
                    criteria=sample_criteria,
                    company_name="Our Company",
                    company_industry="IT Services",
                    company_capabilities=["Cloud"],
                    company_certifications=["AWS"]
                )

            assert "LLM service unavailable" in str(exc_info.value)

    def test_simulate_competitors_handles_missing_optional_params(self, full_llm_response):
        """Test that missing optional parameters are handled."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            # Call with None and empty values
            result = simulate_competitors(
                issuer_name=None,
                issuer_industry=None,
                project_title=None,
                project_description=None,
                criteria=[],
                company_name=None,
                company_industry=None,
                company_capabilities=[],
                company_certifications=[]
            )

            # Should still return results without errors
            assert isinstance(result, list)
            assert len(result) == 4

    def test_simulate_competitors_calls_llm_with_correct_data(self, sample_criteria, full_llm_response):
        """Test that LLM is called with properly formatted prompt data."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="TechCo",
                company_industry="IT Services",
                company_capabilities=["Cloud", "DevOps"],
                company_certifications=["AWS", "Azure"]
            )

            mock_llm.generate_json.assert_called_once()
            call_args = mock_llm.generate_json.call_args[0][0]

            # Verify key information is in prompt
            assert "Acme Corporation" in call_args
            assert "Technology" in call_args
            assert "Cloud Migration" in call_args
            assert "Technical Approach" in call_args
            assert "TechCo" in call_args
            assert "Cloud, DevOps" in call_args
            assert "AWS, Azure" in call_args

    def test_simulate_competitors_default_project_value(self, sample_criteria, full_llm_response):
        """Test that default project value is used when not provided."""
        with patch("app.services.competitor_simulator.get_llm_service") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.generate_json.return_value = full_llm_response
            mock_get_llm.return_value = mock_llm

            result = simulate_competitors(
                issuer_name="Acme Corporation",
                issuer_industry="Technology",
                project_title="Cloud Migration",
                project_description="Migration to cloud infrastructure",
                criteria=sample_criteria,
                company_name="Our Company",
                company_industry="IT Services",
                company_capabilities=["Cloud"],
                company_certifications=["AWS"]
                # No estimated_project_value provided
            )

            # Default value is 100000, incumbent multiplier is 1.15
            incumbent = result[0]
            assert incumbent.predicted_bid_amount == 100000 * 1.15


class TestSimulatedCompetitorData:
    """Tests for the SimulatedCompetitorData dataclass."""

    def test_dataclass_creation(self):
        """Test that SimulatedCompetitorData can be created with all fields."""
        competitor = SimulatedCompetitorData(
            competitor_name="Test Company",
            archetype="incumbent",
            profile={"description": "A test company"},
            predicted_scores={"Technical": 80, "Price": 70},
            predicted_total_score=75.0,
            predicted_bid_amount=150000.0,
            threat_level="high",
            reasoning="Strong competitor",
            advantage_over_us="Better pricing",
            weakness_to_exploit="Limited capacity"
        )

        assert competitor.competitor_name == "Test Company"
        assert competitor.archetype == "incumbent"
        assert competitor.profile == {"description": "A test company"}
        assert competitor.predicted_scores == {"Technical": 80, "Price": 70}
        assert competitor.predicted_total_score == 75.0
        assert competitor.predicted_bid_amount == 150000.0
        assert competitor.threat_level == "high"
        assert competitor.reasoning == "Strong competitor"
        assert competitor.advantage_over_us == "Better pricing"
        assert competitor.weakness_to_exploit == "Limited capacity"

    def test_dataclass_with_empty_profile(self):
        """Test that dataclass accepts empty profile dict."""
        competitor = SimulatedCompetitorData(
            competitor_name="Minimal Company",
            archetype="unknown",
            profile={},
            predicted_scores={},
            predicted_total_score=0.0,
            predicted_bid_amount=0.0,
            threat_level="low",
            reasoning="",
            advantage_over_us="",
            weakness_to_exploit=""
        )

        assert competitor.profile == {}
        assert competitor.predicted_scores == {}
