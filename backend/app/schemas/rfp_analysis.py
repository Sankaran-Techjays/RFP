from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional
from app.models.rfp_analysis import AnalysisStatus


class RFPAnalysisBase(BaseModel):
    original_filename: str
    file_path: str


class RFPAnalysisCreate(BaseModel):
    original_filename: str
    file_path: str
    company_id: UUID


class RFPAnalysisUpdate(BaseModel):
    raw_text: Optional[str] = None
    parsed_sections: Optional[list[dict]] = None
    issuer_name: Optional[str] = None
    issuer_industry: Optional[str] = None
    project_title: Optional[str] = None
    project_description: Optional[str] = None
    submission_deadline: Optional[datetime] = None
    status: Optional[AnalysisStatus] = None
    error_message: Optional[str] = None


class RFPAnalysisResponse(BaseModel):
    id: UUID
    company_id: UUID
    original_filename: str
    file_path: str
    raw_text: Optional[str] = None
    parsed_sections: Optional[list[dict]] = None
    issuer_name: Optional[str] = None
    issuer_industry: Optional[str] = None
    project_title: Optional[str] = None
    project_description: Optional[str] = None
    project_type: Optional[str] = None
    submission_deadline: Optional[datetime] = None
    status: AnalysisStatus
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RFPAnalysisListResponse(BaseModel):
    id: UUID
    company_id: UUID
    original_filename: str
    issuer_name: Optional[str] = None
    project_title: Optional[str] = None
    submission_deadline: Optional[datetime] = None
    status: AnalysisStatus
    created_at: datetime

    class Config:
        from_attributes = True


class RFPUploadResponse(BaseModel):
    id: UUID
    original_filename: str
    status: AnalysisStatus
    message: str

    class Config:
        from_attributes = True


class FitAssessmentResponse(BaseModel):
    """RFP fit assessment for the company."""
    score: float  # 0-100
    max_score: float
    percentage: float  # 0-100
    category: str  # GOOD_FIT, PARTIAL_FIT, WEAK_FIT, POOR_FIT
    label: str  # Human readable label
    color: str  # green, yellow, orange, red

    # Project matching (the important part)
    project_type: str  # Type of work needed (e.g., "Software Development")
    project_match: bool  # Does project type match company capabilities?
    matching_capabilities: list[str]  # Company capabilities that match

    # Criteria analysis
    strengths: list[str]  # Criteria where company scores well
    gaps: list[str]  # Criteria where company has gaps

    # Client industry (bonus, not required)
    client_industry: str  # The issuer's industry
    has_industry_experience: bool  # Do we have experience in client's industry?

    recommendation: str  # Action recommendation
