from dataclasses import dataclass
from typing import Optional
from app.services.llm_service import get_llm_service


@dataclass
class SimulatedCompetitorData:
    """Data class for simulated competitor information."""
    competitor_name: str
    archetype: str  # incumbent, newcomer, giant, specialist, value_player
    profile: dict
    predicted_scores: dict
    predicted_total_score: float
    predicted_bid_amount: float
    threat_level: str  # low, medium, high
    reasoning: str
    advantage_over_us: str
    weakness_to_exploit: str


COMPETITOR_SIMULATION_PROMPT = """You are an expert competitive intelligence analyst for RFP bidding.

Based on the following RFP information and company data, generate realistic competitor profiles for this bid.

RFP INFORMATION:
- Issuer: {issuer_name}
- Industry: {issuer_industry}
- Project: {project_title}
- Description: {project_description}

SCORING CRITERIA:
{criteria_text}

OUR COMPANY PROFILE:
- Name: {company_name}
- Industry: {company_industry}
- Capabilities: {company_capabilities}
- Certifications: {company_certifications}

Generate 4 realistic competitor profiles for this RFP:
1. INCUMBENT - A company likely already providing services to the issuer
2. AGGRESSIVE NEWCOMER - A hungry competitor trying to break into this market
3. INDUSTRY GIANT - A large, well-known company with significant resources
4. SPECIALIST - A niche player with deep expertise in this specific area

For each competitor, provide:
- A realistic company name (fictional but believable)
- Their likely strengths and weaknesses for this RFP
- Predicted scores for each criterion (0-100 scale)
- Predicted bid amount as a multiplier of market rate (e.g., 0.9 = 10% below, 1.1 = 10% above)
- Threat level assessment (low, medium, high)
- Their key advantage over us
- Their weakness we can exploit

Return as JSON:
{{
    "competitors": [
        {{
            "name": "Company Name",
            "archetype": "incumbent|newcomer|giant|specialist",
            "profile": {{
                "description": "Brief company description",
                "strengths": ["strength1", "strength2"],
                "weaknesses": ["weakness1", "weakness2"],
                "market_position": "Description of their market position",
                "likely_strategy": "Their probable bidding strategy"
            }},
            "predicted_scores": {{
                "criterion_name": 85
            }},
            "predicted_total_score": 78.5,
            "predicted_bid_multiplier": 1.0,
            "threat_level": "low|medium|high",
            "reasoning": "Why this threat level",
            "advantage_over_us": "What they do better than us",
            "weakness_to_exploit": "Where we can beat them"
        }}
    ]
}}
"""


def simulate_competitors(
    issuer_name: str,
    issuer_industry: str,
    project_title: str,
    project_description: str,
    criteria: list[dict],
    company_name: str,
    company_industry: str,
    company_capabilities: list[str],
    company_certifications: list[str],
    estimated_project_value: Optional[float] = None
) -> list[SimulatedCompetitorData]:
    """
    Simulate competitor profiles for an RFP bid.

    Args:
        issuer_name: Name of the organization issuing the RFP
        issuer_industry: Industry sector of the issuer
        project_title: Title of the project/contract
        project_description: Description of what is being requested
        criteria: List of scoring criteria dicts with 'name', 'max_points', 'description'
        company_name: Our company's name
        company_industry: Our company's industry
        company_capabilities: List of our company's capabilities
        company_certifications: List of our company's certifications
        estimated_project_value: Optional estimated value of the project

    Returns:
        List of SimulatedCompetitorData objects
    """
    llm = get_llm_service()

    # Format criteria for prompt
    criteria_text = "\n".join([
        f"- {c.get('name', 'Unknown')}: {c.get('max_points', 10)} points - {c.get('description', 'No description')}"
        for c in criteria
    ])

    prompt = COMPETITOR_SIMULATION_PROMPT.format(
        issuer_name=issuer_name or "Unknown",
        issuer_industry=issuer_industry or "Unknown",
        project_title=project_title or "Untitled Project",
        project_description=project_description or "No description provided",
        criteria_text=criteria_text if criteria_text else "No specific criteria provided",
        company_name=company_name or "Our Company",
        company_industry=company_industry or "Unknown",
        company_capabilities=", ".join(company_capabilities) if company_capabilities else "Not specified",
        company_certifications=", ".join(company_certifications) if company_certifications else "None specified"
    )

    result = llm.generate_json(prompt)

    competitors = []
    base_value = estimated_project_value or 100000  # Default estimate if not provided

    for comp in result.get("competitors", []):
        # Calculate predicted bid amount from multiplier
        bid_multiplier = comp.get("predicted_bid_multiplier", 1.0)
        predicted_bid = base_value * bid_multiplier

        competitor = SimulatedCompetitorData(
            competitor_name=comp.get("name", "Unknown Competitor"),
            archetype=comp.get("archetype", "unknown"),
            profile=comp.get("profile", {}),
            predicted_scores=comp.get("predicted_scores", {}),
            predicted_total_score=comp.get("predicted_total_score", 0.0),
            predicted_bid_amount=predicted_bid,
            threat_level=comp.get("threat_level", "medium"),
            reasoning=comp.get("reasoning", ""),
            advantage_over_us=comp.get("advantage_over_us", ""),
            weakness_to_exploit=comp.get("weakness_to_exploit", "")
        )
        competitors.append(competitor)

    return competitors
