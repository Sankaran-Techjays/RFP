from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class GapQuestionBase(BaseModel):
    question: str
    context: Optional[str] = None
    gap_addressed: Optional[str] = None


class GapQuestionCreate(GapQuestionBase):
    rfp_analysis_id: UUID
    criterion_id: Optional[UUID] = None


class GapQuestionAnswer(BaseModel):
    answer: str
    save_to_profile: bool = False
    profile_field: Optional[str] = None


class GapQuestionResponse(GapQuestionBase):
    id: UUID
    rfp_analysis_id: UUID
    criterion_id: Optional[UUID] = None
    answer: Optional[str] = None
    answered_at: Optional[datetime] = None
    save_to_profile: bool = False
    profile_field: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class GenerateQuestionsRequest(BaseModel):
    rfp_analysis_id: UUID


class GenerateQuestionsResponse(BaseModel):
    questions: list[GapQuestionResponse]
    total_gaps: int


# --- Smart Answer Feedback schemas ---

class ExtractedItem(BaseModel):
    value: str
    field: str  # e.g. 'capabilities', 'certifications', 'technical_stack'
    field_label: str  # e.g. 'Capabilities', 'Certifications'
    already_in_profile: bool = False


class ConfirmItemsRequest(BaseModel):
    items: list[ExtractedItem]


class ConfirmItemsResponse(BaseModel):
    confirmed: int
    profile_updated_fields: list[str]


class ProfileSectionToImprove(BaseModel):
    section: str  # tab key: 'basic', 'personnel', 'projects', 'case-studies'
    label: str  # display label: 'Past Projects', 'Team'
    reason: str


class AnswerAnalysisResponse(BaseModel):
    sufficiency: str  # 'sufficient', 'partial', 'insufficient'
    score_impact_estimate: str  # 'high', 'medium', 'low'
    feedback: str
    suggestions: list[str]
    profile_sections_to_improve: list[ProfileSectionToImprove]
