"""Rubric templates for evidence-based scoring.

Each category has a template that breaks max_points into measurable sub-scores.
The LLM applies the rubric rather than inventing scores.
"""

CRITERION_CATEGORIES = [
    "experience",   # Relevant Experience, Past Performance, Track Record
    "team",         # Team Qualification, Key Personnel, Staffing Plan
    "technical",    # Technical Approach, Methodology, Innovation
    "cost",         # Cost Proposal, Pricing, Budget
    "compliance",   # Certifications, Insurance, Legal Requirements
    "general",      # Anything that doesn't fit above
]

# Classification prompt for LLM to categorize criteria
CLASSIFICATION_PROMPT = """Classify this RFP scoring criterion into exactly ONE category.

CRITERION:
Name: {name}
Description: {description}
Evaluation Method: {evaluation_method}

CATEGORIES:
- experience: Relevant experience, past performance, track record, references, similar projects
- team: Team qualifications, key personnel, staffing plan, organizational structure, resumes
- technical: Technical approach, methodology, innovation, solution design, implementation plan
- cost: Cost proposal, pricing, budget, financial terms, rates, fees
- compliance: Certifications, insurance, legal requirements, regulatory compliance, licenses, permits
- general: Anything that doesn't clearly fit the above categories

Return ONLY the category name (one word), nothing else."""


def generate_rubric(category: str, max_points: int, criterion_name: str, criterion_description: str) -> dict:
    """Generate a scoring rubric based on criterion category and max points.

    Returns a dict with rubric lines that sum to max_points.
    """
    generators = {
        "experience": _experience_rubric,
        "team": _team_rubric,
        "technical": _technical_rubric,
        "cost": _cost_rubric,
        "compliance": _compliance_rubric,
        "general": _general_rubric,
    }

    generator = generators.get(category, _general_rubric)
    return generator(max_points, criterion_name, criterion_description)


def _distribute_points(max_points: int, weights: list[float]) -> list[int]:
    """Distribute max_points across rubric lines by weights.

    weights: list of relative weights (e.g., [3, 3, 2, 2] for 30%, 30%, 20%, 20%)
    Returns: list of point allocations that sum to max_points
    """
    total_weight = sum(weights)
    raw = [max_points * w / total_weight for w in weights]

    # Floor all values first
    floored = [int(p) for p in raw]
    remainder = max_points - sum(floored)

    # Distribute remainder to largest fractional parts
    fractions = [(raw[i] - floored[i], i) for i in range(len(raw))]
    fractions.sort(reverse=True)
    for j in range(remainder):
        floored[fractions[j][1]] += 1

    return floored


def _experience_rubric(max_points: int, name: str, description: str) -> dict:
    weights = [3, 2.5, 1.5, 1.5, 1.5]
    pts = _distribute_points(max_points, weights)

    return {
        "category": "experience",
        "criterion_name": name,
        "max_points": max_points,
        "lines": [
            {
                "id": "A",
                "name": "Number of Similar Projects",
                "max_points": pts[0],
                "tiers": [
                    {"min_points": pts[0], "description": "5+ projects in same industry or project type"},
                    {"min_points": round(pts[0] * 0.75), "description": "3-4 similar projects"},
                    {"min_points": round(pts[0] * 0.4), "description": "1-2 similar projects"},
                    {"min_points": 0, "description": "No similar projects found in profile"},
                ],
                "data_source": "past_projects (match by project_type or client_industry)"
            },
            {
                "id": "B",
                "name": "Project Scale & Value",
                "max_points": pts[1],
                "tiers": [
                    {"min_points": pts[1], "description": "Projects of comparable or larger value/scope"},
                    {"min_points": round(pts[1] * 0.65), "description": "Projects at 50-99% of typical scope"},
                    {"min_points": round(pts[1] * 0.3), "description": "Projects at less than 50% of scope"},
                    {"min_points": 0, "description": "No project value data available"},
                ],
                "data_source": "past_projects.project_value"
            },
            {
                "id": "C",
                "name": "Recency of Experience",
                "max_points": pts[2],
                "tiers": [
                    {"min_points": pts[2], "description": "Projects completed within last 2 years"},
                    {"min_points": round(pts[2] * 0.65), "description": "Projects completed within last 5 years"},
                    {"min_points": round(pts[2] * 0.25), "description": "Projects older than 5 years"},
                    {"min_points": 0, "description": "No completion dates available"},
                ],
                "data_source": "past_projects.year_completed"
            },
            {
                "id": "D",
                "name": "Documented Results & Metrics",
                "max_points": pts[3],
                "tiers": [
                    {"min_points": pts[3], "description": "Quantifiable results with specific metrics"},
                    {"min_points": round(pts[3] * 0.5), "description": "Qualitative results described"},
                    {"min_points": 0, "description": "No results documented"},
                ],
                "data_source": "past_projects.results, case_studies.key_metrics"
            },
            {
                "id": "E",
                "name": "Client References & Testimonials",
                "max_points": pts[4],
                "tiers": [
                    {"min_points": pts[4], "description": "3+ client testimonials or references available"},
                    {"min_points": round(pts[4] * 0.5), "description": "1-2 references available"},
                    {"min_points": 0, "description": "No references or testimonials"},
                ],
                "data_source": "case_studies.testimonial"
            }
        ]
    }


def _team_rubric(max_points: int, name: str, description: str) -> dict:
    weights = [3, 3, 2, 2]
    pts = _distribute_points(max_points, weights)

    return {
        "category": "team",
        "criterion_name": name,
        "max_points": max_points,
        "lines": [
            {
                "id": "A",
                "name": "Relevant Personnel Count",
                "max_points": pts[0],
                "tiers": [
                    {"min_points": pts[0], "description": "5+ qualified team members with relevant roles"},
                    {"min_points": round(pts[0] * 0.65), "description": "3-4 qualified team members"},
                    {"min_points": round(pts[0] * 0.35), "description": "1-2 qualified team members"},
                    {"min_points": 0, "description": "No relevant personnel listed"},
                ],
                "data_source": "key_personnel (match role to criterion needs)"
            },
            {
                "id": "B",
                "name": "Experience Depth",
                "max_points": pts[1],
                "tiers": [
                    {"min_points": pts[1], "description": "Average 10+ years experience in relevant field"},
                    {"min_points": round(pts[1] * 0.65), "description": "Average 5-9 years experience"},
                    {"min_points": round(pts[1] * 0.35), "description": "Average 2-4 years experience"},
                    {"min_points": 0, "description": "Less than 2 years average or not specified"},
                ],
                "data_source": "key_personnel.years_experience"
            },
            {
                "id": "C",
                "name": "Certifications & Credentials",
                "max_points": pts[2],
                "tiers": [
                    {"min_points": pts[2], "description": "3+ relevant certifications across team"},
                    {"min_points": round(pts[2] * 0.5), "description": "1-2 relevant certifications"},
                    {"min_points": 0, "description": "No relevant certifications"},
                ],
                "data_source": "key_personnel.certifications, company.certifications"
            },
            {
                "id": "D",
                "name": "Demonstrated Capability",
                "max_points": pts[3],
                "tiers": [
                    {"min_points": pts[3], "description": "3+ case studies or projects showing team capability"},
                    {"min_points": round(pts[3] * 0.5), "description": "1-2 relevant examples"},
                    {"min_points": 0, "description": "No demonstrated examples"},
                ],
                "data_source": "past_projects, case_studies, key_personnel.notable_projects"
            }
        ]
    }


def _technical_rubric(max_points: int, name: str, description: str) -> dict:
    weights = [3, 2.5, 2, 2.5]
    pts = _distribute_points(max_points, weights)

    return {
        "category": "technical",
        "criterion_name": name,
        "max_points": max_points,
        "lines": [
            {
                "id": "A",
                "name": "Capability Match",
                "max_points": pts[0],
                "tiers": [
                    {"min_points": pts[0], "description": "Core capabilities directly match all project requirements"},
                    {"min_points": round(pts[0] * 0.65), "description": "Capabilities match most requirements"},
                    {"min_points": round(pts[0] * 0.3), "description": "Partial capability match"},
                    {"min_points": 0, "description": "No relevant capabilities listed"},
                ],
                "data_source": "company.capabilities, company.technical_stack, company.service_areas"
            },
            {
                "id": "B",
                "name": "Relevant Technology Stack",
                "max_points": pts[1],
                "tiers": [
                    {"min_points": pts[1], "description": "Technical stack directly applicable to project needs"},
                    {"min_points": round(pts[1] * 0.5), "description": "Partially relevant technology experience"},
                    {"min_points": 0, "description": "No relevant technology experience listed"},
                ],
                "data_source": "company.technical_stack, past_projects.technologies_used"
            },
            {
                "id": "C",
                "name": "Proven Methodology",
                "max_points": pts[2],
                "tiers": [
                    {"min_points": pts[2], "description": "Case studies demonstrate successful methodology in similar projects"},
                    {"min_points": round(pts[2] * 0.5), "description": "General methodology experience but not project-specific"},
                    {"min_points": 0, "description": "No methodology evidence"},
                ],
                "data_source": "case_studies.solution, past_projects.description"
            },
            {
                "id": "D",
                "name": "Innovation & Differentiators",
                "max_points": pts[3],
                "tiers": [
                    {"min_points": pts[3], "description": "Clear differentiators relevant to this project"},
                    {"min_points": round(pts[3] * 0.5), "description": "Some differentiators but not project-specific"},
                    {"min_points": 0, "description": "No differentiators listed"},
                ],
                "data_source": "company.differentiators"
            }
        ]
    }


def _cost_rubric(max_points: int, name: str, description: str) -> dict:
    weights = [2.5, 2.5, 2, 1.5, 1.5]
    pts = _distribute_points(max_points, weights)

    return {
        "category": "cost",
        "criterion_name": name,
        "max_points": max_points,
        "lines": [
            {
                "id": "A",
                "name": "Pricing Completeness",
                "max_points": pts[0],
                "tiers": [
                    {"min_points": pts[0], "description": "Full rate card with senior/junior rates, overhead, and margins defined"},
                    {"min_points": round(pts[0] * 0.5), "description": "Partial rate information available"},
                    {"min_points": 0, "description": "No pricing data in profile"},
                ],
                "data_source": "cost_structure (all fields)"
            },
            {
                "id": "B",
                "name": "Rate Competitiveness",
                "max_points": pts[1],
                "tiers": [
                    {"min_points": pts[1], "description": "Rates at or below typical industry average for this project type"},
                    {"min_points": round(pts[1] * 0.6), "description": "Rates within 10% above industry average"},
                    {"min_points": round(pts[1] * 0.25), "description": "Rates significantly above average"},
                    {"min_points": 0, "description": "No rate data to evaluate"},
                ],
                "data_source": "cost_structure.avg_hourly_rate, cost_structure.senior_hourly_rate"
            },
            {
                "id": "C",
                "name": "Margin Reasonability",
                "max_points": pts[2],
                "tiers": [
                    {"min_points": pts[2], "description": "Target margin 15-25% (industry standard range)"},
                    {"min_points": round(pts[2] * 0.65), "description": "Target margin 10-14% or 26-35%"},
                    {"min_points": round(pts[2] * 0.3), "description": "Margin outside normal range"},
                    {"min_points": 0, "description": "No margin data specified"},
                ],
                "data_source": "cost_structure.target_profit_margin"
            },
            {
                "id": "D",
                "name": "Project Range Fit",
                "max_points": pts[3],
                "tiers": [
                    {"min_points": pts[3], "description": "RFP scope within company's typical project range"},
                    {"min_points": round(pts[3] * 0.5), "description": "RFP scope within 2x of typical range"},
                    {"min_points": 0, "description": "Outside typical range or no range data"},
                ],
                "data_source": "cost_structure.typical_project_ranges"
            },
            {
                "id": "E",
                "name": "Pricing Strategy Alignment",
                "max_points": pts[4],
                "tiers": [
                    {"min_points": pts[4], "description": "Strategy matches RFP preference (value-based for quality, competitive for price)"},
                    {"min_points": round(pts[4] * 0.5), "description": "Neutral or adaptable strategy"},
                    {"min_points": 0, "description": "Mismatched pricing strategy"},
                ],
                "data_source": "cost_structure.pricing_strategy"
            }
        ]
    }


def _compliance_rubric(max_points: int, name: str, description: str) -> dict:
    weights = [3, 3, 2, 2]
    pts = _distribute_points(max_points, weights)

    return {
        "category": "compliance",
        "criterion_name": name,
        "max_points": max_points,
        "lines": [
            {
                "id": "A",
                "name": "Required Certifications",
                "max_points": pts[0],
                "tiers": [
                    {"min_points": pts[0], "description": "All certifications mentioned in criterion are held"},
                    {"min_points": round(pts[0] * 0.5), "description": "Some required certifications held"},
                    {"min_points": 0, "description": "No matching certifications"},
                ],
                "data_source": "company.certifications, key_personnel.certifications"
            },
            {
                "id": "B",
                "name": "Industry Standards Compliance",
                "max_points": pts[1],
                "tiers": [
                    {"min_points": pts[1], "description": "Evidence of compliance with relevant industry standards"},
                    {"min_points": round(pts[1] * 0.5), "description": "Partial compliance evidence"},
                    {"min_points": 0, "description": "No compliance evidence"},
                ],
                "data_source": "company.certifications, company.company_metadata"
            },
            {
                "id": "C",
                "name": "Geographic Coverage",
                "max_points": pts[2],
                "tiers": [
                    {"min_points": pts[2], "description": "Operations in required regions"},
                    {"min_points": round(pts[2] * 0.5), "description": "Nearby or expanding to required regions"},
                    {"min_points": 0, "description": "No presence in required regions"},
                ],
                "data_source": "company.regions"
            },
            {
                "id": "D",
                "name": "Organizational Requirements",
                "max_points": pts[3],
                "tiers": [
                    {"min_points": pts[3], "description": "Company size, structure, and history meet all requirements"},
                    {"min_points": round(pts[3] * 0.5), "description": "Meets most organizational requirements"},
                    {"min_points": 0, "description": "Does not meet organizational requirements"},
                ],
                "data_source": "company.employee_count, company.founded_year, company.annual_revenue"
            }
        ]
    }


def _general_rubric(max_points: int, name: str, description: str) -> dict:
    weights = [3, 3, 2, 2]
    pts = _distribute_points(max_points, weights)

    return {
        "category": "general",
        "criterion_name": name,
        "max_points": max_points,
        "lines": [
            {
                "id": "A",
                "name": "Direct Evidence Match",
                "max_points": pts[0],
                "tiers": [
                    {"min_points": pts[0], "description": "Strong direct evidence from company profile addressing this criterion"},
                    {"min_points": round(pts[0] * 0.5), "description": "Partial or indirect evidence"},
                    {"min_points": 0, "description": "No relevant evidence in profile"},
                ],
                "data_source": "All company data (profile, personnel, projects, case studies)"
            },
            {
                "id": "B",
                "name": "Relevant Track Record",
                "max_points": pts[1],
                "tiers": [
                    {"min_points": pts[1], "description": "Past projects or case studies directly demonstrate this capability"},
                    {"min_points": round(pts[1] * 0.5), "description": "Indirectly related track record"},
                    {"min_points": 0, "description": "No relevant track record"},
                ],
                "data_source": "past_projects, case_studies"
            },
            {
                "id": "C",
                "name": "Team Readiness",
                "max_points": pts[2],
                "tiers": [
                    {"min_points": pts[2], "description": "Personnel with expertise directly relevant to this criterion"},
                    {"min_points": round(pts[2] * 0.5), "description": "Some relevant team expertise"},
                    {"min_points": 0, "description": "No relevant team expertise listed"},
                ],
                "data_source": "key_personnel.expertise_areas, key_personnel.certifications"
            },
            {
                "id": "D",
                "name": "Supporting Assets",
                "max_points": pts[3],
                "tiers": [
                    {"min_points": pts[3], "description": "Certifications, tools, or resources that support this criterion"},
                    {"min_points": round(pts[3] * 0.5), "description": "Some supporting assets"},
                    {"min_points": 0, "description": "No supporting assets identified"},
                ],
                "data_source": "company.certifications, company.technical_stack, company.differentiators"
            }
        ]
    }


def format_rubric_for_prompt(rubric: dict) -> str:
    """Format a rubric dict into a human-readable string for the LLM prompt."""
    lines_text = []
    for line in rubric["lines"]:
        tier_text = []
        for tier in line["tiers"]:
            tier_text.append(f"      - {tier['min_points']} pts: {tier['description']}")
        lines_text.append(
            f"  {line['id']}. {line['name']} (0-{line['max_points']} points)\n"
            f"     DATA SOURCE: {line['data_source']}\n"
            f"     Tiers (pick the HIGHEST tier where evidence exists):\n"
            + "\n".join(tier_text)
        )

    return (
        f"SCORING RUBRIC for \"{rubric['criterion_name']}\" ({rubric['max_points']} points total):\n"
        f"Category: {rubric['category']}\n\n"
        + "\n\n".join(lines_text)
    )
