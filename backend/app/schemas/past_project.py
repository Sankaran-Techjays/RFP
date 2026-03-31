from pydantic import BaseModel
from uuid import UUID
from typing import Optional


class PastProjectBase(BaseModel):
    client_name: str
    client_industry: Optional[str] = None
    project_title: str
    project_type: Optional[str] = None
    description: Optional[str] = None
    scope: Optional[str] = None
    outcome: Optional[str] = None
    results: Optional[str] = None
    year_completed: Optional[int] = None
    project_value: Optional[float] = None
    team_size: Optional[int] = None
    duration_months: Optional[int] = None
    technologies_used: list[str] = []
    relevance_tags: list[str] = []


class PastProjectCreate(PastProjectBase):
    pass


class PastProjectUpdate(BaseModel):
    client_name: Optional[str] = None
    client_industry: Optional[str] = None
    project_title: Optional[str] = None
    project_type: Optional[str] = None
    description: Optional[str] = None
    scope: Optional[str] = None
    outcome: Optional[str] = None
    results: Optional[str] = None
    year_completed: Optional[int] = None
    project_value: Optional[float] = None
    team_size: Optional[int] = None
    duration_months: Optional[int] = None
    technologies_used: Optional[list[str]] = None
    relevance_tags: Optional[list[str]] = None


class PastProjectResponse(PastProjectBase):
    id: UUID
    company_id: UUID

    class Config:
        from_attributes = True
