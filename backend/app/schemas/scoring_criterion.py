from pydantic import BaseModel
from uuid import UUID
from typing import Optional, Any


class ScoringCriterionBase(BaseModel):
    name: str
    description: Optional[str] = None
    max_points: int = 10
    weight_percentage: Optional[float] = None
    evaluation_method: str = "qualitative"


class ScoringCriterionCreate(ScoringCriterionBase):
    rfp_analysis_id: UUID
    confidence: float = 0.7


class ScoringCriterionUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    max_points: Optional[int] = None
    weight_percentage: Optional[float] = None
    evaluation_method: Optional[str] = None
    our_estimated_score: Optional[float] = None
    our_score_justification: Optional[str] = None
    evidence: Optional[list[str]] = None
    gaps: Optional[list[str]] = None
    improvement_suggestions: Optional[list[str]] = None
    confidence: Optional[float] = None
    criterion_category: Optional[str] = None
    rubric_json: Optional[dict[str, Any]] = None
    rubric_scores: Optional[list[dict[str, Any]]] = None


class ScoringCriterionResponse(BaseModel):
    id: UUID
    rfp_analysis_id: UUID
    name: str
    description: Optional[str] = None
    max_points: int
    weight_percentage: Optional[float] = None
    evaluation_method: str
    our_estimated_score: Optional[float] = None
    our_score_justification: Optional[str] = None
    evidence: Optional[list[str]] = None
    gaps: Optional[list[str]] = None
    improvement_suggestions: Optional[list[str]] = None
    confidence: float
    criterion_category: Optional[str] = None
    rubric_json: Optional[dict[str, Any]] = None
    rubric_scores: Optional[list[dict[str, Any]]] = None

    class Config:
        from_attributes = True
