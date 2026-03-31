from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.rfp_analysis import RFPAnalysis
from app.models.scoring_criterion import ScoringCriterion
from app.models.gap_question import GapQuestion
from app.models.company import Company
from app.services.llm_service import get_llm_service


def generate_gap_questions(
    db: Session,
    rfp_analysis_id: UUID,
    company: Company
) -> list[GapQuestion]:
    """
    Generate targeted questions based on gaps identified in the RFP analysis.
    These questions help gather information to improve the company's score.
    """
    llm = get_llm_service()

    # Get RFP and criteria with gaps
    rfp = db.query(RFPAnalysis).filter(RFPAnalysis.id == rfp_analysis_id).first()
    if not rfp:
        return []

    criteria = db.query(ScoringCriterion).filter(
        ScoringCriterion.rfp_analysis_id == rfp_analysis_id
    ).all()

    # Collect all gaps
    all_gaps = []
    for criterion in criteria:
        if criterion.gaps:
            for gap in criterion.gaps:
                all_gaps.append({
                    "criterion_id": str(criterion.id),
                    "criterion_name": criterion.name,
                    "criterion_description": criterion.description,
                    "gap": gap,
                    "max_points": criterion.max_points
                })

    if not all_gaps:
        return []

    # Build context about the company
    company_context = f"""
Company: {company.name}
Industry: {company.industry or 'Not specified'}
Capabilities: {', '.join(company.capabilities) if company.capabilities else 'Not specified'}
Certifications: {', '.join(company.certifications) if company.certifications else 'Not specified'}
Regions: {', '.join(company.regions) if company.regions else 'Not specified'}
"""

    # Generate questions using LLM
    prompt = f"""You are helping a company prepare a strong RFP response. Based on the gaps identified in their company profile against the RFP criteria, generate targeted questions to gather missing information.

RFP: {rfp.project_title or 'Unknown Project'}
Issuer: {rfp.issuer_name or 'Unknown'}
Industry: {rfp.issuer_industry or 'Unknown'}

{company_context}

IDENTIFIED GAPS:
{_format_gaps(all_gaps)}

For each significant gap, generate a clear, specific question that will help gather information to address that gap. Focus on:
1. Questions that can uncover existing capabilities the company may have but didn't mention
2. Questions about specific past projects or experiences relevant to the gap
3. Questions about certifications, partnerships, or resources that address the gap

Return a JSON array of questions, limited to the 5-8 most impactful questions:
[
    {{
        "criterion_id": "uuid of the criterion this addresses",
        "question": "Clear, specific question to ask",
        "context": "Brief explanation of why this question is being asked",
        "gap_addressed": "The specific gap this question addresses",
        "profile_field": "suggested field to save answer: capabilities|certifications|past_projects|case_studies|key_personnel|technical_stack|service_areas|general"
    }}
]

Focus on questions that will provide the most valuable information for improving the proposal.
"""

    try:
        result = llm.generate_json(prompt)
        if not isinstance(result, list):
            return []

        questions = []
        for q in result[:8]:  # Limit to 8 questions
            # Map criterion_id back to UUID
            criterion_id = None
            for gap in all_gaps:
                if gap["criterion_id"] == q.get("criterion_id"):
                    criterion_id = UUID(gap["criterion_id"])
                    break

            question = GapQuestion(
                rfp_analysis_id=rfp_analysis_id,
                criterion_id=criterion_id,
                question=q.get("question", ""),
                context=q.get("context", ""),
                gap_addressed=q.get("gap_addressed", ""),
                profile_field=q.get("profile_field", "general")
            )
            db.add(question)
            questions.append(question)

        db.commit()
        for q in questions:
            db.refresh(q)

        return questions

    except Exception as e:
        print(f"Error generating gap questions: {e}")
        return []


def _format_gaps(gaps: list[dict]) -> str:
    """Format gaps for the prompt."""
    lines = []
    for i, gap in enumerate(gaps, 1):
        lines.append(f"{i}. Criterion: {gap['criterion_name']} (Max {gap['max_points']} points)")
        lines.append(f"   Gap: {gap['gap']}")
        lines.append("")
    return "\n".join(lines)


def save_answer_to_profile(
    db: Session,
    question: GapQuestion,
    company: Company,
    answer: str
) -> bool:
    """
    Save the answer to the appropriate company profile field.
    Returns True if saved successfully.
    """
    if not question.save_to_profile or not question.profile_field:
        return False

    profile_field = question.profile_field

    # For array fields, we can append the answer as a new capability/item
    array_fields = ['capabilities', 'certifications', 'regions', 'differentiators', 'technical_stack', 'service_areas']

    if profile_field in array_fields:
        # Create a new list copy so SQLAlchemy detects the change
        current = list(getattr(company, profile_field, []) or [])
        # Parse answer if it contains commas (multiple items)
        new_items = [item.strip() for item in answer.split(',') if item.strip()]
        # Add only unique items
        for item in new_items:
            if item not in current:
                current.append(item)
        setattr(company, profile_field, current)
        db.commit()
        return True

    # For non-array fields (partnerships, past_projects, case_studies, key_personnel, general),
    # save the answer into company_metadata so it's available during re-evaluation scoring.
    # Deep copy so SQLAlchemy detects the change
    import copy
    current_metadata = copy.deepcopy(company.company_metadata or {})
    gap_answers = current_metadata.get("gap_question_answers", {})
    gap_answers[profile_field] = gap_answers.get(profile_field, [])
    gap_answers[profile_field].append(answer)
    current_metadata["gap_question_answers"] = gap_answers
    company.company_metadata = current_metadata
    db.commit()
    return True


def get_questions_for_rfp(db: Session, rfp_analysis_id: UUID) -> list[GapQuestion]:
    """Get all gap questions for an RFP analysis."""
    return db.query(GapQuestion).filter(
        GapQuestion.rfp_analysis_id == rfp_analysis_id
    ).order_by(GapQuestion.created_at).all()


def get_unanswered_questions(db: Session, rfp_analysis_id: UUID) -> list[GapQuestion]:
    """Get unanswered gap questions for an RFP analysis."""
    return db.query(GapQuestion).filter(
        GapQuestion.rfp_analysis_id == rfp_analysis_id,
        GapQuestion.answer.is_(None)
    ).order_by(GapQuestion.created_at).all()


# --- Smart Answer Feedback ---

FIELD_LABELS = {
    "capabilities": "Capabilities",
    "certifications": "Certifications",
    "regions": "Regions",
    "differentiators": "Differentiators",
    "technical_stack": "Technical Stack",
    "service_areas": "Service Areas",
}

ARRAY_FIELDS = list(FIELD_LABELS.keys())


def extract_items_from_answer(
    answer: str,
    question_text: str,
    gap_addressed: Optional[str],
    profile_field: Optional[str],
    company: Company,
) -> list[dict]:
    """
    Use LLM to extract capabilities/skills/certifications from an answer,
    then cross-reference against existing profile to flag duplicates.
    """
    llm = get_llm_service()

    # Build list of existing items for cross-referencing
    existing_items = {}
    for field in ARRAY_FIELDS:
        items = getattr(company, field, []) or []
        existing_items[field] = [item.lower() for item in items]

    prompt = f"""You are analyzing a user's answer to an RFP gap question. Extract specific capabilities, skills, certifications, technologies, or other concrete items that could be added to a company profile.

QUESTION: {question_text}
GAP ADDRESSED: {gap_addressed or 'General'}
SUGGESTED PROFILE FIELD: {profile_field or 'capabilities'}

USER'S ANSWER:
{answer}

AVAILABLE PROFILE FIELDS (pick the most appropriate for each item):
- capabilities: General business capabilities, partnerships, methodologies
- certifications: Industry certifications, standards, accreditations
- technical_stack: Technologies, tools, platforms, programming languages
- service_areas: Types of services offered
- differentiators: Unique competitive advantages
- regions: Geographic regions of operation

Extract concrete, specific items from the answer. Each item should be a short phrase (2-5 words) suitable as a profile tag.

Return a JSON array:
[
    {{"value": "ISO 27001", "field": "certifications"}},
    {{"value": "Cloud Migration", "field": "capabilities"}}
]

If no concrete items can be extracted, return an empty array: []
"""

    try:
        result = llm.generate_json(prompt)
        if not isinstance(result, list):
            return []

        extracted = []
        for item in result[:10]:  # Limit to 10 items
            value = item.get("value", "").strip()
            field = item.get("field", profile_field or "capabilities")
            if not value or field not in ARRAY_FIELDS:
                continue
            already = value.lower() in existing_items.get(field, [])
            extracted.append({
                "value": value,
                "field": field,
                "field_label": FIELD_LABELS.get(field, field.title()),
                "already_in_profile": already,
            })
        return extracted
    except Exception as e:
        print(f"Error extracting items from answer: {e}")
        return []


def confirm_items_to_profile(
    db: Session,
    company: Company,
    items: list[dict],
) -> dict:
    """
    Append confirmed items to the correct company array fields.
    Returns {confirmed: int, profile_updated_fields: [str]}.
    """
    updated_fields = set()
    confirmed = 0

    for item in items:
        field = item.get("field")
        value = item.get("value", "").strip()
        if not value or field not in ARRAY_FIELDS:
            continue
        # Create a new list copy so SQLAlchemy detects the change
        current = list(getattr(company, field, []) or [])
        if value not in current:
            current.append(value)
            setattr(company, field, current)
            updated_fields.add(field)
            confirmed += 1

    if updated_fields:
        db.commit()
        db.refresh(company)

    return {
        "confirmed": confirmed,
        "profile_updated_fields": sorted(updated_fields),
    }


def analyze_answer_sufficiency(
    answer: str,
    question: GapQuestion,
    company: Company,
) -> dict:
    """
    Use LLM to evaluate answer quality and provide feedback with
    suggestions and profile sections to improve.
    """
    llm = get_llm_service()

    company_context = f"""
Company: {company.name}
Industry: {company.industry or 'Not specified'}
Capabilities: {', '.join(company.capabilities) if company.capabilities else 'None'}
Certifications: {', '.join(company.certifications) if company.certifications else 'None'}
Technical Stack: {', '.join(company.technical_stack) if company.technical_stack else 'None'}
"""

    prompt = f"""You are evaluating the quality of a company's answer to an RFP gap question. Determine if the answer provides enough specific detail to meaningfully improve their RFP score.

QUESTION: {question.question}
CONTEXT: {question.context or 'N/A'}
GAP ADDRESSED: {question.gap_addressed or 'N/A'}

{company_context}

USER'S ANSWER:
{answer}

Evaluate the answer and return a JSON object:
{{
    "sufficiency": "sufficient" | "partial" | "insufficient",
    "score_impact_estimate": "high" | "medium" | "low",
    "feedback": "2-3 sentence assessment of the answer quality and what it contributes",
    "suggestions": ["specific suggestion 1", "specific suggestion 2", "specific suggestion 3"],
    "profile_sections_to_improve": [
        {{
            "section": "projects",
            "label": "Past Projects",
            "reason": "Adding a detailed project example would strengthen this answer"
        }}
    ]
}}

RULES for sufficiency:
- "sufficient": Answer includes specific names, metrics, technologies, or concrete examples
- "partial": Answer mentions relevant topics but lacks specifics (no metrics, vague descriptions)
- "insufficient": Answer is too vague, off-topic, or provides no actionable information

RULES for profile_sections_to_improve (use these exact section/label pairs):
- section: "basic", label: "Company Profile" (for capabilities, certifications, tech stack)
- section: "personnel", label: "Key Personnel" (for team expertise, certifications)
- section: "projects", label: "Past Projects" (for project examples, case studies)
- section: "case-studies", label: "Case Studies" (for detailed success stories)

Return 1-3 suggestions and 0-2 profile sections. Be specific and actionable.
"""

    try:
        result = llm.generate_json(prompt)

        # Validate and normalize
        sufficiency = result.get("sufficiency", "partial")
        if sufficiency not in ("sufficient", "partial", "insufficient"):
            sufficiency = "partial"

        impact = result.get("score_impact_estimate", "medium")
        if impact not in ("high", "medium", "low"):
            impact = "medium"

        sections = []
        for s in result.get("profile_sections_to_improve", [])[:2]:
            section = s.get("section", "")
            if section in ("basic", "personnel", "projects", "case-studies"):
                sections.append({
                    "section": section,
                    "label": s.get("label", section.title()),
                    "reason": s.get("reason", ""),
                })

        return {
            "sufficiency": sufficiency,
            "score_impact_estimate": impact,
            "feedback": result.get("feedback", ""),
            "suggestions": result.get("suggestions", [])[:5],
            "profile_sections_to_improve": sections,
        }
    except Exception as e:
        print(f"Error analyzing answer sufficiency: {e}")
        return {
            "sufficiency": "partial",
            "score_impact_estimate": "medium",
            "feedback": "Unable to analyze answer at this time.",
            "suggestions": [],
            "profile_sections_to_improve": [],
        }
