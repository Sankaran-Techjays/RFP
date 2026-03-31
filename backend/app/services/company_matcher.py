from dataclasses import dataclass, field
from app.services.llm_service import get_llm_service
from app.services.rubric_templates import generate_rubric, format_rubric_for_prompt
from app.models.company import Company
from app.models.scoring_criterion import ScoringCriterion
from app.models.historical_proposal import HistoricalProposal


@dataclass
class RubricLineScore:
    rubric_line: str
    rubric_name: str
    points_awarded: float
    max_points: float
    tier: str
    evidence: list[str]
    data_source: str


@dataclass
class CriterionMatch:
    criterion_id: str
    estimated_score: float
    max_score: float
    justification: str
    evidence: list[str]
    gaps: list[str]
    improvement_suggestions: list[str]
    criterion_category: str = "general"
    rubric_json: dict = field(default_factory=dict)
    rubric_scores: list[dict] = field(default_factory=list)


RUBRIC_MATCHING_PROMPT = """You are scoring a company against an RFP criterion using a STRICT RUBRIC.
You MUST follow the rubric exactly. Do NOT invent points outside the rubric.

===================== DOMAIN VALIDATION (READ FIRST) =====================

RFP PROJECT TYPE: {project_type}
COMPANY INDUSTRY: {company_industry}
COMPANY CAPABILITIES: {capabilities}

MANDATORY DOMAIN CHECK:
Before scoring ANY rubric line, you MUST verify that the company's capabilities,
experience, and expertise are DIRECTLY RELEVANT to the RFP's project type "{project_type}".

RULES:
1. Only capabilities, projects, personnel, and certifications that are DIRECTLY relevant
   to "{project_type}" count as valid evidence.
2. Capabilities from a DIFFERENT domain do NOT count. Examples:
   - Advertising/marketing/digital signage capabilities are NOT valid for Manufacturing RFPs
   - Software development capabilities are NOT valid for Construction RFPs
   - Construction capabilities are NOT valid for IT Services RFPs
   - Manufacturing capabilities are NOT valid for Advertising RFPs
3. If the company has ZERO capabilities relevant to "{project_type}", then:
   - ALL capability-dependent rubric lines MUST score 0
   - In gaps, explain: "Company operates in [company industry], not {project_type}"
   - In improvement_suggestions, state: "This RFP requires {project_type} expertise which is outside the company's domain"
4. Generic business skills (project management, communication) do NOT count as
   domain-specific capability evidence.
5. Be STRICT: if there is any doubt whether a capability is relevant to
   "{project_type}", score it as 0 for that rubric line.

======================================================================

COMPANY PROFILE:
Name: {company_name}
Industry: {company_industry}
Founded: {founded_year}
Employees: {employee_count}
Revenue: {annual_revenue}
Certifications: {certifications}
Capabilities: {capabilities}
Regions: {regions}
Additional Info: {metadata}

DIFFERENTIATORS:
{differentiators}

TECHNICAL STACK:
{technical_stack}

SERVICE AREAS:
{service_areas}

COST STRUCTURE & PRICING:
{cost_structure}

KEY PERSONNEL:
{key_personnel}

PAST PROJECTS (Relevant Experience):
{past_projects}

CASE STUDIES:
{case_studies}

HISTORICAL PERFORMANCE (relevant past proposals):
{historical_data}

CRITERION TO SCORE:
Name: {criterion_name}
Max Points: {max_points}
Description: {criterion_description}
Evaluation Method: {evaluation_method}

{rubric_text}

INSTRUCTIONS:
For EACH rubric line (A, B, C, D...):
1. FIRST check: Is the company's evidence RELEVANT to the RFP project type "{project_type}"?
   - If NOT relevant to "{project_type}", score that rubric line 0 and note why in evidence
2. If relevant, find the data from the company profile using the specified DATA SOURCE
3. Determine which tier the company falls into based on DOMAIN-RELEVANT evidence only
4. Pick the HIGHEST tier where you can cite specific domain-relevant evidence
5. List the EXACT data points used as evidence

Return JSON:
{{
    "rubric_scores": [
        {{
            "rubric_line": "A",
            "rubric_name": "Name of this rubric line",
            "points_awarded": <points for the tier matched>,
            "max_points": <max points for this line>,
            "tier": "Description of the tier matched",
            "evidence": ["Specific data point 1 from company profile", "Specific data point 2"],
            "data_source": "Where in the profile this data came from"
        }}
    ],
    "total_score": <sum of all rubric line points>,
    "justification": "Brief summary explaining the score. If company lacks domain expertise for this RFP type, state that clearly.",
    "gaps": ["What's missing - if company is in wrong domain, state: 'Company operates in [industry], not [project_type]. No relevant [project_type] capabilities found.'"],
    "improvement_suggestions": ["If domain mismatch: 'Consider skipping this RFP as it requires [project_type] expertise outside the company domain.' Otherwise: specific actions to score higher."]
}}

CRITICAL RULES:
- total_score MUST equal the sum of all points_awarded values
- points_awarded for each line MUST NOT exceed that line's max_points
- total_score MUST NOT exceed {max_points}
- Every points_awarded > 0 MUST have at least one DOMAIN-RELEVANT evidence item
- If no DOMAIN-RELEVANT evidence exists for a rubric line, points_awarded MUST be 0
- Cross-domain capabilities (e.g., advertising skills for manufacturing RFPs) are NOT valid evidence and MUST NOT award points
"""


def _format_metadata(metadata: dict) -> str:
    """Format company metadata including gap question answers for the LLM prompt."""
    if not metadata:
        return "None"
    parts = []
    gap_answers = metadata.get("gap_question_answers", {})
    if gap_answers:
        parts.append("Additional information from gap analysis Q&A:")
        for field, answers in gap_answers.items():
            parts.append(f"  {field}: {'; '.join(answers)}")
    other = {k: v for k, v in metadata.items() if k != "gap_question_answers"}
    if other:
        parts.append(str(other))
    return "\n".join(parts) if parts else "None"


def _format_company_data(company: Company, historical_proposals: list[HistoricalProposal]) -> dict:
    """Format all company data for the prompt."""
    # Format historical data
    historical_data = ""
    for prop in historical_proposals[:5]:
        historical_data += f"- {prop.rfp_title}: {prop.outcome.value}"
        if prop.score_received:
            historical_data += f" (Score: {prop.score_received})"
        if prop.score_breakdown:
            historical_data += f"\n  Breakdown: {prop.score_breakdown}"
        historical_data += "\n"
    if not historical_data:
        historical_data = "No historical proposal data available"

    # Format key personnel
    key_personnel_text = ""
    if hasattr(company, 'key_personnel') and company.key_personnel:
        for person in company.key_personnel:
            key_personnel_text += f"- {person.name}, {person.role}"
            if person.years_experience:
                key_personnel_text += f" ({person.years_experience} years experience)"
            key_personnel_text += "\n"
            if person.certifications:
                key_personnel_text += f"  Certifications: {', '.join(person.certifications)}\n"
            if person.expertise_areas:
                key_personnel_text += f"  Expertise: {', '.join(person.expertise_areas)}\n"
            if person.notable_projects:
                key_personnel_text += f"  Notable Projects: {person.notable_projects}\n"
    if not key_personnel_text:
        key_personnel_text = "No key personnel data available"

    # Format past projects
    past_projects_text = ""
    if hasattr(company, 'past_projects') and company.past_projects:
        for project in company.past_projects:
            past_projects_text += f"- {project.project_title} for {project.client_name}"
            if project.client_industry:
                past_projects_text += f" ({project.client_industry})"
            past_projects_text += "\n"
            if project.project_type:
                past_projects_text += f"  Type: {project.project_type}\n"
            if project.description:
                desc = project.description[:200] + "..." if len(project.description or '') > 200 else project.description
                past_projects_text += f"  Description: {desc}\n"
            if project.results:
                past_projects_text += f"  Results: {project.results}\n"
            if project.year_completed:
                past_projects_text += f"  Year: {project.year_completed}\n"
            if project.project_value:
                past_projects_text += f"  Value: ${project.project_value:,.0f}\n"
            if project.technologies_used:
                past_projects_text += f"  Technologies: {', '.join(project.technologies_used)}\n"
    if not past_projects_text:
        past_projects_text = "No past project data available"

    # Format case studies
    case_studies_text = ""
    if hasattr(company, 'case_studies') and company.case_studies:
        for cs in company.case_studies:
            case_studies_text += f"- {cs.title}"
            if cs.client_name:
                case_studies_text += f" ({cs.client_name})"
            case_studies_text += "\n"
            if cs.industry:
                case_studies_text += f"  Industry: {cs.industry}\n"
            if cs.challenge:
                ch = cs.challenge[:150] + "..." if len(cs.challenge or '') > 150 else cs.challenge
                case_studies_text += f"  Challenge: {ch}\n"
            if cs.solution:
                sol = cs.solution[:150] + "..." if len(cs.solution or '') > 150 else cs.solution
                case_studies_text += f"  Solution: {sol}\n"
            if cs.results:
                case_studies_text += f"  Results: {cs.results}\n"
            if cs.key_metrics:
                case_studies_text += f"  Key Metrics: {', '.join(cs.key_metrics)}\n"
            if cs.testimonial:
                case_studies_text += f"  Testimonial: \"{cs.testimonial}\"\n"
    if not case_studies_text:
        case_studies_text = "No case study data available"

    # Format cost structure
    cost_structure_text = ""
    if hasattr(company, 'cost_structure') and company.cost_structure:
        cs = company.cost_structure
        cost_structure_text += f"Pricing Strategy: {cs.pricing_strategy or 'Not specified'}\n"
        if cs.avg_hourly_rate:
            cost_structure_text += f"Average Hourly Rate: ${cs.avg_hourly_rate:.2f}\n"
        if cs.senior_hourly_rate:
            cost_structure_text += f"Senior Rate: ${cs.senior_hourly_rate:.2f}\n"
        if cs.junior_hourly_rate:
            cost_structure_text += f"Junior Rate: ${cs.junior_hourly_rate:.2f}\n"
        cost_structure_text += f"Overhead: {cs.overhead_percentage * 100:.0f}%\n"
        cost_structure_text += f"Target Profit Margin: {cs.target_profit_margin * 100:.0f}%\n"
        cost_structure_text += f"Minimum Profit Margin: {cs.minimum_profit_margin * 100:.0f}%\n"
        if cs.typical_project_ranges:
            cost_structure_text += "Typical Project Ranges:\n"
            for size, range_vals in cs.typical_project_ranges.items():
                if isinstance(range_vals, list) and len(range_vals) == 2:
                    cost_structure_text += f"  {size}: ${range_vals[0]:,.0f} - ${range_vals[1]:,.0f}\n"
    if not cost_structure_text:
        cost_structure_text = "No cost structure data available"

    return {
        "company_name": company.name,
        "company_industry": company.industry or "Not specified",
        "founded_year": company.founded_year or "Not specified",
        "employee_count": company.employee_count or "Not specified",
        "annual_revenue": company.annual_revenue or "Not specified",
        "certifications": ", ".join(company.certifications) if company.certifications else "None",
        "capabilities": ", ".join(company.capabilities) if company.capabilities else "None",
        "regions": ", ".join(company.regions) if company.regions else "Not specified",
        "metadata": _format_metadata(company.company_metadata),
        "differentiators": ", ".join(company.differentiators) if hasattr(company, 'differentiators') and company.differentiators else "None specified",
        "technical_stack": ", ".join(company.technical_stack) if hasattr(company, 'technical_stack') and company.technical_stack else "None specified",
        "service_areas": ", ".join(company.service_areas) if hasattr(company, 'service_areas') and company.service_areas else "None specified",
        "cost_structure": cost_structure_text,
        "key_personnel": key_personnel_text,
        "past_projects": past_projects_text,
        "case_studies": case_studies_text,
        "historical_data": historical_data,
    }


def match_company_to_criteria(
    company: Company,
    criteria: list[ScoringCriterion],
    historical_proposals: list[HistoricalProposal],
    project_type: str = "General Services"
) -> list[CriterionMatch]:
    """Match company profile against each criterion using rubric-based scoring.

    Args:
        company: The company to score
        criteria: List of scoring criteria from the RFP
        historical_proposals: Past proposal outcomes
        project_type: The RFP's project type (e.g., "Manufacturing", "Software Development")
    """
    llm = get_llm_service()
    matches = []

    company_data = _format_company_data(company, historical_proposals)

    for criterion in criteria:
        # Determine category - use stored category or default to general
        category = getattr(criterion, 'criterion_category', None) or "general"

        # Generate rubric for this criterion
        rubric = generate_rubric(
            category=category,
            max_points=criterion.max_points,
            criterion_name=criterion.name,
            criterion_description=criterion.description or ""
        )
        rubric_text = format_rubric_for_prompt(rubric)

        prompt = RUBRIC_MATCHING_PROMPT.format(
            **company_data,
            project_type=project_type,
            criterion_name=criterion.name,
            max_points=criterion.max_points,
            criterion_description=criterion.description or "No description",
            evaluation_method=criterion.evaluation_method,
            rubric_text=rubric_text
        )

        try:
            result = llm.generate_json(prompt)

            # Parse rubric scores
            rubric_scores_raw = result.get("rubric_scores", [])
            rubric_scores = []
            total_from_rubric = 0.0

            for rs in rubric_scores_raw:
                pts = min(float(rs.get("points_awarded", 0)), float(rs.get("max_points", 0)))
                total_from_rubric += pts
                rubric_scores.append({
                    "rubric_line": rs.get("rubric_line", ""),
                    "rubric_name": rs.get("rubric_name", ""),
                    "points_awarded": pts,
                    "max_points": float(rs.get("max_points", 0)),
                    "tier": rs.get("tier", ""),
                    "evidence": rs.get("evidence", []),
                    "data_source": rs.get("data_source", "")
                })

            # Use rubric total (verified) rather than LLM's claimed total
            estimated_score = min(total_from_rubric, criterion.max_points)

            # Collect all evidence across rubric lines
            all_evidence = []
            for rs in rubric_scores:
                for ev in rs.get("evidence", []):
                    source = rs.get("data_source", "")
                    evidence_text = f"{ev} [{source}]" if source else ev
                    all_evidence.append(evidence_text)

            matches.append(CriterionMatch(
                criterion_id=str(criterion.id),
                estimated_score=estimated_score,
                max_score=criterion.max_points,
                justification=result.get("justification", ""),
                evidence=all_evidence if all_evidence else result.get("evidence", []),
                gaps=result.get("gaps", []),
                improvement_suggestions=result.get("improvement_suggestions", []),
                criterion_category=category,
                rubric_json=rubric,
                rubric_scores=rubric_scores
            ))
        except Exception as e:
            # Fallback: score 0 with error info instead of fake 50%
            rubric = generate_rubric(
                category=category,
                max_points=criterion.max_points,
                criterion_name=criterion.name,
                criterion_description=criterion.description or ""
            )
            matches.append(CriterionMatch(
                criterion_id=str(criterion.id),
                estimated_score=0,
                max_score=criterion.max_points,
                justification=f"Scoring error: {str(e)}. Score set to 0 pending re-evaluation.",
                evidence=[],
                gaps=["Unable to analyze - scoring error occurred"],
                improvement_suggestions=["Re-evaluate after checking system connectivity"],
                criterion_category=category,
                rubric_json=rubric,
                rubric_scores=[]
            ))

    return matches
