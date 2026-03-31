from dataclasses import dataclass
from app.services.llm_service import get_llm_service
from app.services.document_parser import ParsedDocument


@dataclass
class ExtractedCriterion:
    name: str
    max_points: int
    description: str
    evaluation_method: str  # quantitative, qualitative, binary
    confidence: float  # 0-1
    criterion_category: str = "general"  # experience, team, technical, cost, compliance, general


@dataclass
class ExtractedRFPData:
    issuer_name: str
    issuer_industry: str
    project_title: str
    project_description: str
    project_type: str  # The type of work: "Software Development", "Construction", "Advertising", etc.
    submission_deadline: str | None
    criteria: list[ExtractedCriterion]
    required_sections: list[str]
    confidence: float


EXTRACTION_PROMPT = """Analyze this RFP document and extract structured information.

DOCUMENT TEXT:
{document_text}

TABLES (if any):
{tables}

Extract the following information and return as JSON:

{{
    "issuer": {{
        "name": "Organization issuing the RFP",
        "industry": "Industry sector of the issuing organization (e.g., Healthcare, Government, Hospitality)"
    }},
    "project": {{
        "title": "Project or contract title",
        "description": "Brief description of what is being requested",
        "type": "The TYPE of work/service being requested - this is what kind of company would do this work. Examples: Software Development, Construction, Advertising, Logistics, IT Services, Consulting, Manufacturing, Marketing, Legal Services, etc. Focus on the WORK TYPE, not the client's industry.",
        "deadline": "Submission deadline if mentioned (ISO format) or null"
    }},
    "scoring_criteria": [
        {{
            "name": "Criterion name",
            "max_points": 25,
            "description": "What they're looking for",
            "evaluation_method": "quantitative|qualitative|binary",
            "confidence": 0.9,
            "category": "experience|team|technical|cost|compliance|general"
        }}
    ],
    "required_sections": ["List of required proposal sections"],
    "overall_confidence": 0.85
}}

IMPORTANT:
- "issuer.industry" is the CLIENT's industry (who is buying)
- "project.type" is the SERVICE type needed (what kind of work)
- Example: A hospital (Healthcare) requesting a new building = issuer_industry: "Healthcare", project_type: "Construction"
- Example: A hotel chain (Hospitality) requesting a loyalty app = issuer_industry: "Hospitality", project_type: "Software Development"

CATEGORY CLASSIFICATION (for each criterion):
- "experience": Relevant experience, past performance, track record, references, similar projects completed
- "team": Team qualifications, key personnel, staffing plan, organizational capacity, resumes
- "technical": Technical approach, methodology, innovation, solution design, implementation plan
- "cost": Cost proposal, pricing, budget, financial terms, rates, value for money
- "compliance": Certifications, insurance, legal requirements, regulatory, licenses, permits, safety
- "general": Anything that does not clearly fit the above categories

If scoring criteria are not explicitly stated, infer them from context and set confidence lower.
If points are not specified, estimate based on typical RFP patterns.
"""


def extract_criteria(parsed_doc: ParsedDocument) -> ExtractedRFPData:
    """Extract RFP criteria using LLM."""
    llm = get_llm_service()

    # Format tables for prompt
    tables_text = ""
    for i, table in enumerate(parsed_doc.tables[:5]):
        tables_text += f"\nTable {i+1}:\n"
        for row in table[:10]:
            tables_text += " | ".join(str(cell) for cell in row) + "\n"

    # Truncate document if too long
    doc_text = parsed_doc.raw_text[:15000]

    prompt = EXTRACTION_PROMPT.format(
        document_text=doc_text,
        tables=tables_text if tables_text else "No tables found"
    )

    result = llm.generate_json(prompt)

    valid_categories = {"experience", "team", "technical", "cost", "compliance", "general"}
    criteria = [
        ExtractedCriterion(
            name=c["name"],
            max_points=c.get("max_points", 10),
            description=c.get("description", ""),
            evaluation_method=c.get("evaluation_method", "qualitative"),
            confidence=c.get("confidence", 0.7),
            criterion_category=c.get("category", "general") if c.get("category", "general") in valid_categories else "general"
        )
        for c in result.get("scoring_criteria", [])
    ]

    return ExtractedRFPData(
        issuer_name=result.get("issuer", {}).get("name", "Unknown"),
        issuer_industry=result.get("issuer", {}).get("industry", "Unknown"),
        project_title=result.get("project", {}).get("title", "Untitled RFP"),
        project_description=result.get("project", {}).get("description", ""),
        project_type=result.get("project", {}).get("type", "General Services"),
        submission_deadline=result.get("project", {}).get("deadline"),
        criteria=criteria,
        required_sections=result.get("required_sections", []),
        confidence=result.get("overall_confidence", 0.7)
    )
