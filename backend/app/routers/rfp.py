from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from typing import List
from app.database import get_db
from app.schemas.rfp_analysis import (
    RFPAnalysisResponse,
    RFPAnalysisListResponse,
    RFPUploadResponse,
    FitAssessmentResponse
)
from app.schemas.scoring_criterion import ScoringCriterionResponse, ScoringCriterionUpdate
from app.schemas.simulated_competitor import SimulatedCompetitorResponse, SimulatedCompetitorUpdate, SimulatedCompetitorCreate
from app.schemas.generated_proposal import GenerateProposalRequest, GeneratedProposalResponse
from app.models.rfp_analysis import RFPAnalysis, AnalysisStatus
from app.models.scoring_criterion import ScoringCriterion
from app.models.simulated_competitor import SimulatedCompetitor
from app.models.generated_proposal import GeneratedProposal
from app.models.company import Company
from app.models.user import User
from app.utils.security import get_current_user
from app.utils.file_utils import save_upload
from app.services.document_parser import parse_document
from app.services.criteria_extractor import extract_criteria
from app.services.scoring_engine import generate_strategies
from app.services.company_matcher import match_company_to_criteria
from app.services.competitor_simulator import simulate_competitors

router = APIRouter(prefix="/api/v1/rfp", tags=["rfp"])


def get_user_company(user: User, db: Session) -> Company:
    """Get the company for the current user or raise an error."""
    company = db.query(Company).filter(Company.user_id == user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must create a company profile before uploading RFPs"
        )
    return company


async def reevaluate_rfp_background(rfp_id: UUID, db_url: str):
    """Background task to re-evaluate RFP with updated company profile."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.models.historical_proposal import HistoricalProposal

    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    try:
        rfp = db.query(RFPAnalysis).filter(RFPAnalysis.id == rfp_id).first()
        if not rfp:
            return

        # Set status to matching (re-evaluating)
        rfp.status = AnalysisStatus.MATCHING
        rfp.error_message = None
        db.commit()

        company = db.query(Company).filter(Company.id == rfp.company_id).first()
        criteria_list = db.query(ScoringCriterion).filter(
            ScoringCriterion.rfp_analysis_id == rfp.id
        ).all()

        if not company or not criteria_list:
            rfp.status = AnalysisStatus.ERROR
            rfp.error_message = "Company or criteria not found"
            db.commit()
            return

        # Step 0: Extract project_type if missing
        if not rfp.project_type and rfp.raw_text:
            try:
                from app.services.llm_service import get_llm_service
                llm = get_llm_service()
                extract_prompt = f"""Based on this RFP document, what TYPE of work/service is being requested?

DOCUMENT (excerpt):
{rfp.raw_text[:5000]}

PROJECT TITLE: {rfp.project_title or 'Unknown'}
PROJECT DESCRIPTION: {rfp.project_description or 'Unknown'}

Return ONLY the project type as a short phrase. Examples:
- Software Development
- Website Development
- Construction
- Advertising Services
- IT Services
- Consulting
- Marketing Services
- Logistics
- Manufacturing

Focus on what KIND of company would do this work, not the client's industry.
Return just the type, nothing else."""
                project_type = llm.generate(extract_prompt).strip()
                if project_type and len(project_type) < 100:
                    rfp.project_type = project_type
                    db.commit()
            except Exception:
                pass  # Continue even if extraction fails

        # Step 0.5: Inject answered gap questions into company metadata
        try:
            from app.models.gap_question import GapQuestion
            answered_questions = db.query(GapQuestion).filter(
                GapQuestion.rfp_analysis_id == rfp.id,
                GapQuestion.answer.isnot(None)
            ).all()
            if answered_questions:
                current_metadata = company.company_metadata or {}
                gap_answers = current_metadata.get("gap_question_answers", {})
                for q in answered_questions:
                    field = q.profile_field or "general"
                    if field not in gap_answers:
                        gap_answers[field] = []
                    if q.answer not in gap_answers[field]:
                        gap_answers[field].append(q.answer)
                current_metadata["gap_question_answers"] = gap_answers
                company.company_metadata = current_metadata
                db.commit()
        except Exception:
            pass  # Continue even if gap answer injection fails

        # Step 1: Re-match company to criteria
        try:
            historical = db.query(HistoricalProposal).filter(
                HistoricalProposal.company_id == company.id
            ).all()

            matches = match_company_to_criteria(
                company, criteria_list, historical,
                project_type=rfp.project_type or "General Services"
            )
            for match in matches:
                criterion = db.query(ScoringCriterion).filter(
                    ScoringCriterion.id == match.criterion_id
                ).first()
                if criterion:
                    criterion.our_estimated_score = match.estimated_score
                    criterion.our_score_justification = match.justification
                    criterion.evidence = match.evidence
                    criterion.gaps = match.gaps
                    criterion.improvement_suggestions = match.improvement_suggestions
                    criterion.criterion_category = match.criterion_category
                    criterion.rubric_json = match.rubric_json
                    criterion.rubric_scores = match.rubric_scores
            db.commit()
        except Exception as e:
            rfp.status = AnalysisStatus.ERROR
            rfp.error_message = f"Failed to re-match criteria: {str(e)}"
            db.commit()
            return

        # Step 2: Re-simulate competitors
        rfp.status = AnalysisStatus.SIMULATING
        db.commit()

        try:
            # Delete old auto-generated competitors (preserve manual ones)
            db.query(SimulatedCompetitor).filter(
                SimulatedCompetitor.rfp_analysis_id == rfp.id,
                SimulatedCompetitor.is_manual == False
            ).delete()
            db.commit()

            criteria_data = [
                {"name": c.name, "max_points": c.max_points, "description": c.description}
                for c in criteria_list
            ]
            competitors_data = simulate_competitors(
                issuer_name=rfp.issuer_name,
                issuer_industry=rfp.issuer_industry,
                project_title=rfp.project_title,
                project_description=rfp.project_description,
                criteria=criteria_data,
                company_name=company.name,
                company_industry=company.industry,
                company_capabilities=company.capabilities or [],
                company_certifications=company.certifications or []
            )
            for comp in competitors_data:
                sim_comp = SimulatedCompetitor(
                    rfp_analysis_id=rfp.id,
                    competitor_name=comp.competitor_name,
                    archetype=comp.archetype,
                    profile=comp.profile,
                    predicted_scores=comp.predicted_scores,
                    predicted_total_score=comp.predicted_total_score,
                    predicted_bid_amount=comp.predicted_bid_amount,
                    threat_level=comp.threat_level,
                    reasoning=comp.reasoning
                )
                db.add(sim_comp)
            db.commit()
        except Exception as e:
            # Continue even if simulation fails
            pass

        rfp.status = AnalysisStatus.COMPLETE
        db.commit()

    finally:
        db.close()


async def process_rfp_background(rfp_id: UUID, file_path: str, db_url: str):
    """Background task to process RFP document."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    try:
        rfp = db.query(RFPAnalysis).filter(RFPAnalysis.id == rfp_id).first()
        if not rfp:
            return

        # Step 1: Parse document
        rfp.status = AnalysisStatus.PARSING
        db.commit()

        try:
            parsed_doc = parse_document(file_path)
            rfp.raw_text = parsed_doc.raw_text
            rfp.parsed_sections = [
                {"title": s["title"], "content": "\n".join(s["content"])}
                for s in parsed_doc.sections
            ]
            db.commit()
        except Exception as e:
            rfp.status = AnalysisStatus.ERROR
            rfp.error_message = f"Failed to parse document: {str(e)}"
            db.commit()
            return

        # Step 2: Extract criteria using LLM
        rfp.status = AnalysisStatus.EXTRACTING
        db.commit()

        try:
            extracted_data = extract_criteria(parsed_doc)

            rfp.issuer_name = extracted_data.issuer_name
            rfp.issuer_industry = extracted_data.issuer_industry
            rfp.project_title = extracted_data.project_title
            rfp.project_description = extracted_data.project_description
            rfp.project_type = extracted_data.project_type

            if extracted_data.submission_deadline:
                try:
                    rfp.submission_deadline = datetime.fromisoformat(
                        extracted_data.submission_deadline.replace("Z", "+00:00")
                    )
                except (ValueError, AttributeError):
                    pass

            # Create scoring criteria
            for criterion in extracted_data.criteria:
                sc = ScoringCriterion(
                    rfp_analysis_id=rfp.id,
                    name=criterion.name,
                    description=criterion.description,
                    max_points=criterion.max_points,
                    evaluation_method=criterion.evaluation_method,
                    confidence=criterion.confidence,
                    criterion_category=criterion.criterion_category
                )
                db.add(sc)
            db.commit()

            # Step 3: Match company to criteria
            from app.models.historical_proposal import HistoricalProposal
            company = db.query(Company).filter(Company.id == rfp.company_id).first()
            criteria_list = db.query(ScoringCriterion).filter(
                ScoringCriterion.rfp_analysis_id == rfp.id
            ).all()
            historical = db.query(HistoricalProposal).filter(
                HistoricalProposal.company_id == company.id
            ).all() if company else []

            if company and criteria_list:
                try:
                    matches = match_company_to_criteria(
                        company, criteria_list, historical,
                        project_type=rfp.project_type or "General Services"
                    )
                    for match in matches:
                        criterion = db.query(ScoringCriterion).filter(
                            ScoringCriterion.id == match.criterion_id
                        ).first()
                        if criterion:
                            criterion.our_estimated_score = match.estimated_score
                            criterion.our_score_justification = match.justification
                            criterion.evidence = match.evidence
                            criterion.gaps = match.gaps
                            criterion.improvement_suggestions = match.improvement_suggestions
                            criterion.criterion_category = match.criterion_category
                            criterion.rubric_json = match.rubric_json
                            criterion.rubric_scores = match.rubric_scores
                    db.commit()
                except Exception as e:
                    pass  # Continue even if matching fails

            # Step 4: Simulate competitors
            if company and criteria_list:
                try:
                    criteria_data = [
                        {"name": c.name, "max_points": c.max_points, "description": c.description}
                        for c in criteria_list
                    ]
                    competitors_data = simulate_competitors(
                        issuer_name=rfp.issuer_name,
                        issuer_industry=rfp.issuer_industry,
                        project_title=rfp.project_title,
                        project_description=rfp.project_description,
                        criteria=criteria_data,
                        company_name=company.name,
                        company_industry=company.industry,
                        company_capabilities=company.capabilities or [],
                        company_certifications=company.certifications or []
                    )
                    for comp in competitors_data:
                        sim_comp = SimulatedCompetitor(
                            rfp_analysis_id=rfp.id,
                            competitor_name=comp.competitor_name,
                            archetype=comp.archetype,
                            profile=comp.profile,
                            predicted_scores=comp.predicted_scores,
                            predicted_total_score=comp.predicted_total_score,
                            predicted_bid_amount=comp.predicted_bid_amount,
                            threat_level=comp.threat_level,
                            reasoning=comp.reasoning
                        )
                        db.add(sim_comp)
                    db.commit()
                except Exception as e:
                    pass  # Continue even if simulation fails

            rfp.status = AnalysisStatus.COMPLETE
            db.commit()

        except Exception as e:
            rfp.status = AnalysisStatus.ERROR
            rfp.error_message = f"Failed to extract criteria: {str(e)}"
            db.commit()

    finally:
        db.close()


@router.post("/upload", response_model=RFPUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_rfp(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload an RFP document and start analysis."""
    company = get_user_company(current_user, db)

    # Save the uploaded file
    file_path = save_upload(file, str(current_user.id))

    # Create RFP analysis record
    rfp = RFPAnalysis(
        company_id=company.id,
        original_filename=file.filename or "unknown",
        file_path=file_path,
        status=AnalysisStatus.PARSING
    )
    db.add(rfp)
    db.commit()
    db.refresh(rfp)

    # Start background processing
    from app.config import get_settings
    settings = get_settings()
    background_tasks.add_task(process_rfp_background, rfp.id, file_path, settings.database_url)

    return RFPUploadResponse(
        id=rfp.id,
        original_filename=rfp.original_filename,
        status=rfp.status,
        message="RFP uploaded successfully. Analysis started."
    )


@router.get("", response_model=list[RFPAnalysisListResponse])
def list_rfp_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all RFP analyses for the user's company."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        return []

    rfps = db.query(RFPAnalysis).filter(
        RFPAnalysis.company_id == company.id
    ).order_by(RFPAnalysis.created_at.desc()).all()

    return rfps


@router.get("/{rfp_id}", response_model=RFPAnalysisResponse)
def get_rfp_analysis(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a single RFP analysis."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    return rfp


@router.delete("/{rfp_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rfp(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an RFP analysis and all related data."""
    import os

    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    # Delete related records (cascading should handle most, but be explicit)
    db.query(GeneratedProposal).filter(GeneratedProposal.rfp_analysis_id == rfp_id).delete()
    db.query(SimulatedCompetitor).filter(SimulatedCompetitor.rfp_analysis_id == rfp_id).delete()
    db.query(ScoringCriterion).filter(ScoringCriterion.rfp_analysis_id == rfp_id).delete()

    # Delete the uploaded file if it exists
    if rfp.file_path and os.path.exists(rfp.file_path):
        try:
            os.remove(rfp.file_path)
        except OSError:
            pass  # File deletion is best-effort

    # Delete the RFP
    db.delete(rfp)
    db.commit()

    return None


@router.get("/{rfp_id}/criteria", response_model=list[ScoringCriterionResponse])
def get_rfp_criteria(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get scoring criteria for an RFP analysis."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    return rfp.criteria


@router.get("/{rfp_id}/fit-assessment", response_model=FitAssessmentResponse)
def get_fit_assessment(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get fit assessment showing how well the company matches this RFP."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found"
        )

    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    criteria = rfp.criteria
    if not criteria:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No criteria found for this RFP"
        )

    # Calculate scores
    total_score = sum(c.our_estimated_score or 0 for c in criteria)
    max_score = sum(c.max_points for c in criteria)
    percentage = (total_score / max_score * 100) if max_score > 0 else 0

    # Get project type and company capabilities
    project_type = rfp.project_type or "General Services"
    company_capabilities = company.capabilities or []
    company_industry = (company.industry or "").lower()
    client_industry = rfp.issuer_industry or "Unknown"

    # Check PROJECT TYPE match against company capabilities (the important part!)
    project_type_lower = project_type.lower()
    matching_capabilities = []
    for cap in company_capabilities:
        cap_lower = cap.lower()
        # Check if capability matches project type
        if (cap_lower in project_type_lower or
            project_type_lower in cap_lower or
            # Common matches
            (cap_lower in ["software development", "software", "development", "programming"] and
             any(x in project_type_lower for x in ["software", "app", "platform", "system", "digital", "it ", "technology"])) or
            (cap_lower in ["advertising", "marketing", "digital signage", "media"] and
             any(x in project_type_lower for x in ["advertising", "marketing", "media", "signage", "promotion"])) or
            (cap_lower in ["consulting", "advisory"] and "consulting" in project_type_lower) or
            (cap_lower in ["cloud", "cloud services", "aws", "azure"] and
             any(x in project_type_lower for x in ["cloud", "hosting", "infrastructure", "saas"]))):
            matching_capabilities.append(cap)

    project_match = len(matching_capabilities) > 0

    # Check if we have experience in the CLIENT's industry (bonus, not penalty)
    client_industry_lower = client_industry.lower()
    has_industry_experience = bool(
        company_industry and client_industry_lower and
        (company_industry in client_industry_lower or client_industry_lower in company_industry)
    )

    # Identify strengths and gaps from criteria
    strengths = []
    gaps = []
    for c in criteria:
        if c.max_points > 0:
            score_pct = ((c.our_estimated_score or 0) / c.max_points) * 100
            if score_pct >= 60:
                strengths.append(f"{c.name} ({score_pct:.0f}%)")
            elif score_pct <= 40:
                gaps.append(f"{c.name} ({score_pct:.0f}%)")

    # Determine category based on BOTH project match AND score
    if project_match and percentage >= 60:
        category = "GOOD_FIT"
        label = "Good Fit"
        color = "green"
        recommendation = f"Strong match! Your {', '.join(matching_capabilities[:2])} capabilities align well with this {project_type} project."
    elif project_match and percentage >= 40:
        category = "PARTIAL_FIT"
        label = "Partial Fit"
        color = "yellow"
        recommendation = f"Your capabilities match this {project_type} project, but some scoring criteria need attention. Address the gaps to improve win probability."
    elif project_match:
        category = "WEAK_FIT"
        label = "Weak Fit"
        color = "orange"
        recommendation = f"Project type matches your capabilities, but significant scoring gaps exist. Consider partnering or focusing on your strongest areas."
    elif percentage >= 50:
        category = "PARTIAL_FIT"
        label = "Partial Fit"
        color = "yellow"
        recommendation = f"No direct capability match for '{project_type}', but your scores are reasonable. Consider if you can expand into this area."
    else:
        category = "POOR_FIT"
        label = "Poor Fit"
        color = "red"
        recommendation = f"This {project_type} project doesn't match your company's capabilities. Consider skipping to focus on better-matched opportunities."

    # Add industry experience note if relevant
    if has_industry_experience and category in ["GOOD_FIT", "PARTIAL_FIT"]:
        recommendation += f" Bonus: You have experience in {client_industry}."
    elif not has_industry_experience and category == "GOOD_FIT":
        recommendation += f" Note: No prior {client_industry} experience, but your technical fit is strong."

    return FitAssessmentResponse(
        score=round(total_score, 1),
        max_score=max_score,
        percentage=round(percentage, 1),
        category=category,
        label=label,
        color=color,
        project_type=project_type,
        project_match=project_match,
        matching_capabilities=matching_capabilities[:5],
        strengths=strengths[:5],
        gaps=gaps[:5],
        client_industry=client_industry,
        has_industry_experience=has_industry_experience,
        recommendation=recommendation
    )


@router.post("/{rfp_id}/reevaluate", response_model=RFPUploadResponse)
async def reevaluate_rfp(
    rfp_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Re-evaluate an RFP with the current company profile."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found"
        )

    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    if rfp.status not in [AnalysisStatus.COMPLETE, AnalysisStatus.ERROR]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="RFP is still being processed"
        )

    # Start background re-evaluation
    from app.config import get_settings
    settings = get_settings()
    background_tasks.add_task(reevaluate_rfp_background, rfp.id, settings.database_url)

    # Update status immediately
    rfp.status = AnalysisStatus.MATCHING
    db.commit()

    return RFPUploadResponse(
        id=rfp.id,
        original_filename=rfp.original_filename,
        status=rfp.status,
        message="Re-evaluation started with updated company profile."
    )


@router.post("/bulk-reevaluate")
async def bulk_reevaluate_rfps(
    rfp_ids: List[UUID],
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Re-evaluate multiple RFPs with the current company profile."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found"
        )

    from app.config import get_settings
    settings = get_settings()

    started = []
    skipped = []

    for rfp_id in rfp_ids:
        rfp = db.query(RFPAnalysis).filter(
            RFPAnalysis.id == rfp_id,
            RFPAnalysis.company_id == company.id
        ).first()

        if not rfp:
            skipped.append({"id": str(rfp_id), "reason": "Not found"})
            continue

        if rfp.status not in [AnalysisStatus.COMPLETE, AnalysisStatus.ERROR]:
            skipped.append({"id": str(rfp_id), "reason": "Still processing"})
            continue

        # Start background re-evaluation
        background_tasks.add_task(reevaluate_rfp_background, rfp.id, settings.database_url)
        rfp.status = AnalysisStatus.MATCHING
        started.append(str(rfp_id))

    db.commit()

    return {
        "started": started,
        "skipped": skipped,
        "message": f"Re-evaluation started for {len(started)} RFPs. {len(skipped)} skipped."
    }


@router.put("/{rfp_id}/criteria/{criterion_id}", response_model=ScoringCriterionResponse)
def update_criterion(
    rfp_id: UUID,
    criterion_id: UUID,
    criterion_data: ScoringCriterionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a scoring criterion."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    criterion = db.query(ScoringCriterion).filter(
        ScoringCriterion.id == criterion_id,
        ScoringCriterion.rfp_analysis_id == rfp_id
    ).first()

    if not criterion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scoring criterion not found"
        )

    update_data = criterion_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(criterion, field, value)

    db.commit()
    db.refresh(criterion)
    return criterion


# ============================================================================
# Competitors Endpoints
# ============================================================================


@router.get("/{rfp_id}/competitors", response_model=List[SimulatedCompetitorResponse])
def get_competitors(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all simulated competitors for an RFP analysis."""
    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    return rfp.competitors


@router.put("/{rfp_id}/competitors/{competitor_id}", response_model=SimulatedCompetitorResponse)
def update_competitor(
    rfp_id: UUID,
    competitor_id: UUID,
    competitor_data: SimulatedCompetitorUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a simulated competitor."""
    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    competitor = db.query(SimulatedCompetitor).filter(
        SimulatedCompetitor.id == competitor_id,
        SimulatedCompetitor.rfp_analysis_id == rfp_id
    ).first()

    if not competitor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competitor not found"
        )

    update_data = competitor_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(competitor, field, value)

    db.commit()
    db.refresh(competitor)
    return competitor


@router.post("/{rfp_id}/competitors", response_model=SimulatedCompetitorResponse, status_code=status.HTTP_201_CREATED)
def create_competitor(
    rfp_id: UUID,
    competitor_data: SimulatedCompetitorCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a manually entered competitor for an RFP analysis."""
    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    competitor = SimulatedCompetitor(
        rfp_analysis_id=rfp.id,
        competitor_name=competitor_data.competitor_name,
        archetype=competitor_data.archetype,
        profile=competitor_data.profile,
        predicted_scores=competitor_data.predicted_scores,
        predicted_total_score=competitor_data.predicted_total_score,
        predicted_bid_amount=competitor_data.predicted_bid_amount,
        threat_level=competitor_data.threat_level,
        reasoning=competitor_data.reasoning,
        advantage_over_us=competitor_data.advantage_over_us,
        weakness_to_exploit=competitor_data.weakness_to_exploit,
        is_manual=True
    )
    db.add(competitor)
    db.commit()
    db.refresh(competitor)
    return competitor


@router.delete("/{rfp_id}/competitors/{competitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_competitor(
    rfp_id: UUID,
    competitor_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a competitor (manual or auto-generated)."""
    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    competitor = db.query(SimulatedCompetitor).filter(
        SimulatedCompetitor.id == competitor_id,
        SimulatedCompetitor.rfp_analysis_id == rfp_id
    ).first()

    if not competitor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competitor not found"
        )

    db.delete(competitor)
    db.commit()


# ============================================================================
# Strategies Endpoint
# ============================================================================


@router.get("/{rfp_id}/strategies")
def get_strategies(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get strategy analysis for an RFP including conservative, balanced, and aggressive options."""
    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()
    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    criteria = rfp.criteria
    fixed_score = sum(c.our_estimated_score or 0 for c in criteria if c.evaluation_method != "quantitative")
    variable_criteria = [
        {"name": c.name, "max_points": c.max_points}
        for c in criteria if c.evaluation_method == "quantitative"
    ]

    competitor_scores = [
        (c.competitor_name, c.predicted_total_score or 0)
        for c in rfp.competitors
    ]

    # Use cost structure margins if available, otherwise use defaults
    base_margin = 0.25  # Default
    margin_adjustment = 0.08  # Default adjustment for conservative/aggressive
    if hasattr(company, 'cost_structure') and company.cost_structure:
        cs = company.cost_structure
        base_margin = cs.target_profit_margin or 0.15
        # Calculate adjustment as half the range between target and minimum
        if cs.minimum_profit_margin is not None:
            margin_adjustment = (base_margin - cs.minimum_profit_margin) / 2

    analysis = generate_strategies(
        fixed_score, variable_criteria, competitor_scores,
        base_margin=base_margin, margin_adjustment=margin_adjustment
    )

    return {
        "our_fixed_score": analysis.our_fixed_score,
        "our_max_potential": analysis.our_max_potential,
        "top_competitor_score": analysis.top_competitor_score,
        "key_insight": analysis.key_insight,
        "strategies": [
            {
                "type": s.type,
                "recommended": s.recommended,
                "variable_values": s.variable_values,
                "projected_score": s.projected_score,
                "win_probability": s.win_probability,
                "profit_margin": s.profit_margin,
                "reasoning": s.reasoning,
                "beats": s.beats,
                "loses_to": s.loses_to
            }
            for s in analysis.strategies
        ]
    }


# ============================================================================
# Proposal Generation Endpoints
# ============================================================================


@router.post("/{rfp_id}/generate", response_model=GeneratedProposalResponse)
def generate_proposal_endpoint(
    rfp_id: UUID,
    request: GenerateProposalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate a proposal for an RFP using the selected strategy."""
    from app.services.proposal_generator import generate_proposal

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()
    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    rfp_data = {
        "issuer_name": rfp.issuer_name,
        "project_title": rfp.project_title,
        "criteria": [
            {"name": c.name, "max_points": c.max_points, "our_score": c.our_estimated_score}
            for c in rfp.criteria
        ]
    }

    company_data = {
        "name": company.name,
        "industry": company.industry,
        "certifications": company.certifications or [],
        "capabilities": company.capabilities or [],
        "differentiators": company.differentiators or [],
        # Enhanced profile data
        "key_personnel": [
            {
                "name": p.name,
                "role": p.role,
                "years_experience": p.years_experience,
                "certifications": p.certifications or [],
                "expertise_areas": p.expertise_areas or [],
                "notable_projects": p.notable_projects
            }
            for p in (company.key_personnel or [])
        ],
        "past_projects": [
            {
                "client_name": proj.client_name,
                "client_industry": proj.client_industry,
                "project_title": proj.project_title,
                "project_type": proj.project_type,
                "description": proj.description,
                "results": proj.results,
                "project_value": proj.project_value,
                "technologies_used": proj.technologies_used or []
            }
            for proj in (company.past_projects or [])
        ],
        "case_studies": [
            {
                "title": cs.title,
                "client_name": cs.client_name,
                "industry": cs.industry,
                "challenge": cs.challenge,
                "solution": cs.solution,
                "results": cs.results,
                "key_metrics": cs.key_metrics or [],
                "testimonial": cs.testimonial
            }
            for cs in (company.case_studies or [])
        ]
    }

    # Get selected strategy
    strategy_type = request.get_strategy_type()
    strategies_response = get_strategies(rfp_id, current_user, db)
    selected_strategy = next(
        (s for s in strategies_response["strategies"] if s["type"] == strategy_type.value),
        strategies_response["strategies"][1]  # Default to balanced
    )

    sections = generate_proposal(rfp_data, company_data, selected_strategy, request.sections)

    proposal = GeneratedProposal(
        rfp_analysis_id=rfp_id,
        strategy_type=strategy_type,
        recommended_bid_amount=sum(selected_strategy["variable_values"].values()) if selected_strategy["variable_values"] else None,
        predicted_total_score=selected_strategy["projected_score"],
        win_probability=selected_strategy["win_probability"],
        executive_summary=sections.get("executive_summary"),
        full_proposal="\n\n".join(sections.values()),
        section_contents=sections
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)

    return proposal


@router.get("/{rfp_id}/proposal", response_model=GeneratedProposalResponse)
def get_latest_proposal(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the latest generated proposal for an RFP."""
    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="RFP analysis not found"
        )

    proposal = db.query(GeneratedProposal).filter(
        GeneratedProposal.rfp_analysis_id == rfp_id
    ).order_by(GeneratedProposal.created_at.desc()).first()

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No proposal generated yet"
        )

    return proposal


# ============================================================================
# Export Endpoint
# ============================================================================


@router.get("/{rfp_id}/export/{format}")
def export_proposal(
    rfp_id: UUID,
    format: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Export a generated proposal to DOCX, PDF, or Markdown format."""
    from fastapi.responses import FileResponse, Response
    from app.services.export_service import export_to_docx, export_to_pdf, export_to_markdown
    import tempfile

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()
    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    proposal = db.query(GeneratedProposal).filter(
        GeneratedProposal.rfp_analysis_id == rfp_id
    ).order_by(GeneratedProposal.created_at.desc()).first()

    if not proposal:
        raise HTTPException(status_code=404, detail="No proposal generated yet")

    metadata = {
        "project_title": rfp.project_title or "Proposal",
        "issuer_name": rfp.issuer_name or "Client",
        "company_name": company.name,
        "strategy": proposal.strategy_type.value,
        "score": proposal.predicted_total_score,
        "win_probability": proposal.win_probability
    }

    # Use Response with explicit headers for consistent behavior across browsers
    if format == "docx":
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            path = export_to_docx(proposal.section_contents, metadata, f.name)
            with open(path, "rb") as file:
                content = file.read()
            return Response(
                content=content,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={
                    "Content-Disposition": 'attachment; filename="proposal.docx"'
                }
            )
    elif format == "pdf":
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            path = export_to_pdf(proposal.section_contents, metadata, f.name)
            with open(path, "rb") as file:
                content = file.read()
            return Response(
                content=content,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": 'attachment; filename="proposal.pdf"'
                }
            )
    elif format == "md":
        content = export_to_markdown(proposal.section_contents, metadata)
        return Response(
            content=content,
            media_type="text/markdown",
            headers={
                "Content-Disposition": 'attachment; filename="proposal.md"'
            }
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Use: docx, pdf, md")


# ============================================================================
# Gap Questions Endpoints
# ============================================================================


@router.get("/{rfp_id}/gap-questions")
def get_gap_questions(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all gap questions for an RFP analysis."""
    from app.models.gap_question import GapQuestion

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    questions = db.query(GapQuestion).filter(
        GapQuestion.rfp_analysis_id == rfp_id
    ).order_by(GapQuestion.created_at).all()

    return {
        "questions": [
            {
                "id": str(q.id),
                "question": q.question,
                "context": q.context,
                "gap_addressed": q.gap_addressed,
                "answer": q.answer,
                "answered_at": q.answered_at.isoformat() if q.answered_at else None,
                "save_to_profile": q.save_to_profile,
                "profile_field": q.profile_field,
                "criterion_id": str(q.criterion_id) if q.criterion_id else None
            }
            for q in questions
        ],
        "total": len(questions),
        "answered": sum(1 for q in questions if q.answer),
        "unanswered": sum(1 for q in questions if not q.answer)
    }


@router.post("/{rfp_id}/gap-questions/generate")
def generate_gap_questions_endpoint(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate gap questions based on identified gaps in the RFP analysis."""
    from app.services.gap_question_service import generate_gap_questions
    from app.models.gap_question import GapQuestion

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    # Check if questions already exist
    existing = db.query(GapQuestion).filter(
        GapQuestion.rfp_analysis_id == rfp_id
    ).count()

    if existing > 0:
        raise HTTPException(
            status_code=400,
            detail="Gap questions already generated. Delete existing questions to regenerate."
        )

    # Generate questions
    questions = generate_gap_questions(db, rfp_id, company)

    return {
        "message": f"Generated {len(questions)} gap questions",
        "questions": [
            {
                "id": str(q.id),
                "question": q.question,
                "context": q.context,
                "gap_addressed": q.gap_addressed,
                "profile_field": q.profile_field
            }
            for q in questions
        ]
    }


@router.post("/{rfp_id}/gap-questions/{question_id}/answer")
def answer_gap_question(
    rfp_id: UUID,
    question_id: UUID,
    answer_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Answer a gap question and optionally save to company profile."""
    from app.models.gap_question import GapQuestion
    from app.services.gap_question_service import save_answer_to_profile, extract_items_from_answer

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    question = db.query(GapQuestion).filter(
        GapQuestion.id == question_id,
        GapQuestion.rfp_analysis_id == rfp_id
    ).first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Update the question with the answer
    question.answer = answer_data.get("answer", "")
    question.answered_at = datetime.utcnow()
    question.save_to_profile = answer_data.get("save_to_profile", False)

    if question.save_to_profile and question.profile_field:
        save_answer_to_profile(db, question, company, question.answer)

    db.commit()
    db.refresh(question)

    # Extract items from the answer for user confirmation
    extracted_items = []
    try:
        extracted_items = extract_items_from_answer(
            answer=question.answer,
            question_text=question.question,
            gap_addressed=question.gap_addressed,
            profile_field=question.profile_field,
            company=company,
        )
    except Exception as e:
        print(f"Error extracting items (non-fatal): {e}")

    return {
        "id": str(question.id),
        "question": question.question,
        "answer": question.answer,
        "answered_at": question.answered_at.isoformat(),
        "saved_to_profile": question.save_to_profile,
        "extracted_items": extracted_items
    }


@router.post("/{rfp_id}/gap-questions/{question_id}/confirm-items")
def confirm_gap_question_items(
    rfp_id: UUID,
    question_id: UUID,
    request_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Confirm extracted items and save them to the company profile."""
    from app.models.gap_question import GapQuestion
    from app.services.gap_question_service import confirm_items_to_profile

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    question = db.query(GapQuestion).filter(
        GapQuestion.id == question_id,
        GapQuestion.rfp_analysis_id == rfp_id
    ).first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    items = request_data.get("items", [])
    result = confirm_items_to_profile(db, company, items)

    return result


@router.post("/{rfp_id}/gap-questions/{question_id}/analyze")
def analyze_gap_question_answer(
    rfp_id: UUID,
    question_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Analyze the sufficiency of a gap question answer."""
    from app.models.gap_question import GapQuestion
    from app.services.gap_question_service import analyze_answer_sufficiency

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    question = db.query(GapQuestion).filter(
        GapQuestion.id == question_id,
        GapQuestion.rfp_analysis_id == rfp_id
    ).first()

    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    if not question.answer:
        raise HTTPException(status_code=400, detail="Question has not been answered yet")

    result = analyze_answer_sufficiency(
        answer=question.answer,
        question=question,
        company=company,
    )

    return result


@router.delete("/{rfp_id}/gap-questions")
def delete_gap_questions(
    rfp_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete all gap questions for an RFP to allow regeneration."""
    from app.models.gap_question import GapQuestion

    company = get_user_company(current_user, db)
    rfp = db.query(RFPAnalysis).filter(
        RFPAnalysis.id == rfp_id,
        RFPAnalysis.company_id == company.id
    ).first()

    if not rfp:
        raise HTTPException(status_code=404, detail="RFP analysis not found")

    deleted = db.query(GapQuestion).filter(
        GapQuestion.rfp_analysis_id == rfp_id
    ).delete()

    db.commit()

    return {"deleted": deleted, "message": f"Deleted {deleted} gap questions"}
