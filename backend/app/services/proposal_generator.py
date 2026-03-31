from app.services.llm_service import get_llm_service


PROPOSAL_PROMPT = """Generate a professional RFP proposal based on the following information.

RFP DETAILS:
Issuer: {issuer_name}
Project: {project_title}

SCORING CRITERIA AND OUR SCORES:
{criteria_scores}

OUR COMPANY:
Name: {company_name}
Industry: {company_industry}
Certifications: {certifications}
Capabilities: {capabilities}
Differentiators: {differentiators}

KEY PERSONNEL:
{key_personnel}

PAST PROJECTS (Relevant Experience):
{past_projects}

CASE STUDIES:
{case_studies}

SELECTED STRATEGY: {strategy_type}
Recommended Values: {strategy_values}
Projected Score: {projected_score}/100
Win Probability: {win_probability}%

Generate a complete, compelling proposal that:
1. References specific team members by name and their relevant experience
2. Cites specific past projects that demonstrate relevant capabilities
3. Uses case study results and metrics to support claims
4. Addresses the scoring criteria directly

Return as JSON:

{{
    "executive_summary": "2-3 paragraph executive summary highlighting key differentiators and relevant experience",
    "company_background": "Company history, qualifications, and why we're uniquely positioned for this project",
    "technical_approach": "Detailed approach to delivering the project, referencing team expertise and past project learnings",
    "financial_proposal": "Financial terms including bid values per strategy",
    "team_and_resources": "Key team members by name, their roles, certifications, and relevant experience",
    "references": "Past projects and client references with specific outcomes and metrics",
    "why_choose_us": "Compelling reasons to select our proposal based on proven track record"
}}
"""


def generate_proposal(
    rfp_data: dict,
    company_data: dict,
    strategy: dict,
    sections: list[str] = None
) -> dict[str, str]:
    """Generate proposal sections using LLM with enhanced profile data."""
    llm = get_llm_service()

    criteria_scores = "\n".join([
        f"- {c['name']}: {c.get('our_score', 'TBD')}/{c['max_points']} points"
        for c in rfp_data.get("criteria", [])
    ])

    strategy_values = ", ".join([
        f"{k}: {v}" for k, v in strategy.get("variable_values", {}).items()
    ])

    # Format key personnel
    key_personnel = ""
    for person in company_data.get("key_personnel", []):
        key_personnel += f"- {person.get('name', 'Unknown')}, {person.get('role', 'Team Member')}"
        if person.get('years_experience'):
            key_personnel += f" ({person['years_experience']} years experience)"
        key_personnel += "\n"
        if person.get('certifications'):
            certs = person['certifications'] if isinstance(person['certifications'], list) else [person['certifications']]
            key_personnel += f"  Certifications: {', '.join(certs)}\n"
        if person.get('expertise_areas'):
            areas = person['expertise_areas'] if isinstance(person['expertise_areas'], list) else [person['expertise_areas']]
            key_personnel += f"  Expertise: {', '.join(areas)}\n"
        if person.get('notable_projects'):
            key_personnel += f"  Notable Projects: {person['notable_projects']}\n"
    if not key_personnel:
        key_personnel = "Team details to be provided"

    # Format past projects
    past_projects = ""
    for project in company_data.get("past_projects", []):
        past_projects += f"- {project.get('project_title', 'Untitled')} for {project.get('client_name', 'Client')}"
        if project.get('client_industry'):
            past_projects += f" ({project['client_industry']})"
        past_projects += "\n"
        if project.get('description'):
            desc = project['description'][:200] + '...' if len(project['description']) > 200 else project['description']
            past_projects += f"  Description: {desc}\n"
        if project.get('results'):
            past_projects += f"  Results: {project['results']}\n"
        if project.get('project_value'):
            past_projects += f"  Value: ${project['project_value']:,.0f}\n"
        if project.get('technologies_used'):
            techs = project['technologies_used'] if isinstance(project['technologies_used'], list) else [project['technologies_used']]
            past_projects += f"  Technologies: {', '.join(techs)}\n"
    if not past_projects:
        past_projects = "Project portfolio available upon request"

    # Format case studies
    case_studies = ""
    for cs in company_data.get("case_studies", []):
        case_studies += f"- {cs.get('title', 'Case Study')}"
        if cs.get('client_name'):
            case_studies += f" ({cs['client_name']})"
        case_studies += "\n"
        if cs.get('challenge'):
            challenge = cs['challenge'][:150] + '...' if len(cs['challenge']) > 150 else cs['challenge']
            case_studies += f"  Challenge: {challenge}\n"
        if cs.get('solution'):
            solution = cs['solution'][:150] + '...' if len(cs['solution']) > 150 else cs['solution']
            case_studies += f"  Solution: {solution}\n"
        if cs.get('results'):
            case_studies += f"  Results: {cs['results']}\n"
        if cs.get('key_metrics'):
            metrics = cs['key_metrics'] if isinstance(cs['key_metrics'], list) else [cs['key_metrics']]
            case_studies += f"  Key Metrics: {', '.join(metrics)}\n"
        if cs.get('testimonial'):
            case_studies += f"  Testimonial: \"{cs['testimonial'][:100]}...\"\n"
    if not case_studies:
        case_studies = "Detailed case studies available upon request"

    prompt = PROPOSAL_PROMPT.format(
        issuer_name=rfp_data.get("issuer_name", "Unknown"),
        project_title=rfp_data.get("project_title", "Unknown Project"),
        criteria_scores=criteria_scores or "No criteria specified",
        company_name=company_data.get("name", "Our Company"),
        company_industry=company_data.get("industry", ""),
        certifications=", ".join(company_data.get("certifications", [])) or "None",
        capabilities=", ".join(company_data.get("capabilities", [])) or "None",
        differentiators=", ".join(company_data.get("differentiators", [])) or "Industry leading solutions",
        key_personnel=key_personnel,
        past_projects=past_projects,
        case_studies=case_studies,
        strategy_type=strategy.get("type", "balanced").upper(),
        strategy_values=strategy_values or "Standard terms",
        projected_score=strategy.get("projected_score", 0),
        win_probability=int(strategy.get("win_probability", 0) * 100)
    )

    result = llm.generate_json(prompt)

    if sections and sections != ["all"]:
        result = {k: v for k, v in result.items() if k in sections}

    return result
