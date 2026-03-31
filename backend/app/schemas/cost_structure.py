from pydantic import BaseModel
from uuid import UUID
from typing import Optional


class CostStructureBase(BaseModel):
    avg_hourly_rate: Optional[float] = None
    senior_hourly_rate: Optional[float] = None
    junior_hourly_rate: Optional[float] = None
    overhead_percentage: float = 0.20
    target_profit_margin: float = 0.15
    minimum_profit_margin: float = 0.08
    pricing_strategy: Optional[str] = None  # "premium", "competitive", "value"
    cost_benchmarks: dict = {}
    typical_project_ranges: dict = {}


class CostStructureCreate(CostStructureBase):
    pass


class CostStructureUpdate(BaseModel):
    avg_hourly_rate: Optional[float] = None
    senior_hourly_rate: Optional[float] = None
    junior_hourly_rate: Optional[float] = None
    overhead_percentage: Optional[float] = None
    target_profit_margin: Optional[float] = None
    minimum_profit_margin: Optional[float] = None
    pricing_strategy: Optional[str] = None
    cost_benchmarks: Optional[dict] = None
    typical_project_ranges: Optional[dict] = None


class CostStructureResponse(CostStructureBase):
    id: UUID
    company_id: UUID

    class Config:
        from_attributes = True
