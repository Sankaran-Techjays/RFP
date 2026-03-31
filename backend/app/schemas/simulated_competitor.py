from pydantic import BaseModel
from uuid import UUID
from typing import Optional
from enum import Enum


class ThreatLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SimulatedCompetitorBase(BaseModel):
    competitor_name: str
    archetype: Optional[str] = None
    profile: dict = {}
    predicted_scores: dict = {}
    predicted_total_score: Optional[float] = None
    predicted_bid_amount: Optional[float] = None
    threat_level: ThreatLevel = ThreatLevel.MEDIUM
    reasoning: Optional[str] = None
    advantage_over_us: Optional[str] = None
    weakness_to_exploit: Optional[str] = None
    is_manual: bool = False


class SimulatedCompetitorCreate(SimulatedCompetitorBase):
    rfp_analysis_id: UUID


class SimulatedCompetitorUpdate(BaseModel):
    competitor_name: Optional[str] = None
    archetype: Optional[str] = None
    profile: Optional[dict] = None
    predicted_scores: Optional[dict] = None
    predicted_total_score: Optional[float] = None
    predicted_bid_amount: Optional[float] = None
    threat_level: Optional[ThreatLevel] = None
    reasoning: Optional[str] = None
    advantage_over_us: Optional[str] = None
    weakness_to_exploit: Optional[str] = None


class SimulatedCompetitorResponse(SimulatedCompetitorBase):
    id: UUID
    rfp_analysis_id: UUID

    class Config:
        from_attributes = True
