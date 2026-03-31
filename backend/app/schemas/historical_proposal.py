from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional
from enum import Enum


class ProposalOutcome(str, Enum):
    WON = "won"
    LOST = "lost"
    PENDING = "pending"
    WITHDRAWN = "withdrawn"


class HistoricalProposalBase(BaseModel):
    rfp_title: str
    rfp_issuer: Optional[str] = None
    submission_date: Optional[datetime] = None
    outcome: ProposalOutcome = ProposalOutcome.PENDING
    score_received: Optional[float] = None
    max_score: Optional[float] = None
    score_breakdown: dict = {}
    lessons_learned: Optional[str] = None


class HistoricalProposalCreate(HistoricalProposalBase):
    pass


class HistoricalProposalUpdate(BaseModel):
    rfp_title: Optional[str] = None
    rfp_issuer: Optional[str] = None
    submission_date: Optional[datetime] = None
    outcome: Optional[ProposalOutcome] = None
    score_received: Optional[float] = None
    max_score: Optional[float] = None
    score_breakdown: Optional[dict] = None
    lessons_learned: Optional[str] = None


class HistoricalProposalResponse(HistoricalProposalBase):
    id: UUID
    company_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
