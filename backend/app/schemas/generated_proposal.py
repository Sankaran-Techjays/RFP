from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional
from app.models.generated_proposal import StrategyType


class GenerateProposalRequest(BaseModel):
    strategy_type: Optional[StrategyType] = None
    strategy: Optional[str] = None  # Alternative field name for frontend compatibility
    sections: Optional[list[str]] = None  # None or ["all"] means all sections

    def get_strategy_type(self) -> StrategyType:
        """Get the strategy type from either field."""
        if self.strategy_type:
            return self.strategy_type
        if self.strategy:
            return StrategyType(self.strategy)
        return StrategyType.BALANCED


class GeneratedProposalResponse(BaseModel):
    id: UUID
    rfp_analysis_id: UUID
    strategy_type: StrategyType
    recommended_bid_amount: Optional[float] = None
    predicted_total_score: Optional[float] = None
    win_probability: Optional[float] = None
    executive_summary: Optional[str] = None
    full_proposal: Optional[str] = None
    section_contents: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ProposalUpdateRequest(BaseModel):
    executive_summary: Optional[str] = None
    full_proposal: Optional[str] = None
    section_contents: Optional[dict] = None
    recommended_bid_amount: Optional[float] = None
    predicted_total_score: Optional[float] = None
    win_probability: Optional[float] = None


class ProposalSectionsResponse(BaseModel):
    executive_summary: Optional[str] = None
    company_background: Optional[str] = None
    technical_approach: Optional[str] = None
    financial_proposal: Optional[str] = None
    team_and_resources: Optional[str] = None
    references: Optional[str] = None
    why_choose_us: Optional[str] = None
