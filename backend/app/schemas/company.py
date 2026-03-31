from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class CompanyBase(BaseModel):
    name: str
    industry: Optional[str] = None
    founded_year: Optional[int] = None
    employee_count: Optional[int] = None
    annual_revenue: Optional[float] = None
    certifications: list[str] = []
    capabilities: list[str] = []
    regions: list[str] = []
    company_metadata: dict = {}
    # Enhanced profile fields
    differentiators: list[str] = []
    technical_stack: list[str] = []
    service_areas: list[str] = []


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(CompanyBase):
    name: Optional[str] = None


class CompanyResponse(CompanyBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
