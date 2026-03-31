from pydantic import BaseModel
from uuid import UUID
from typing import Optional


class CaseStudyBase(BaseModel):
    title: str
    client_name: Optional[str] = None
    industry: Optional[str] = None
    challenge: Optional[str] = None
    solution: Optional[str] = None
    results: Optional[str] = None
    key_metrics: list[str] = []
    technologies: list[str] = []
    relevance_tags: list[str] = []
    testimonial: Optional[str] = None
    testimonial_author: Optional[str] = None
    testimonial_role: Optional[str] = None


class CaseStudyCreate(CaseStudyBase):
    pass


class CaseStudyUpdate(BaseModel):
    title: Optional[str] = None
    client_name: Optional[str] = None
    industry: Optional[str] = None
    challenge: Optional[str] = None
    solution: Optional[str] = None
    results: Optional[str] = None
    key_metrics: Optional[list[str]] = None
    technologies: Optional[list[str]] = None
    relevance_tags: Optional[list[str]] = None
    testimonial: Optional[str] = None
    testimonial_author: Optional[str] = None
    testimonial_role: Optional[str] = None


class CaseStudyResponse(CaseStudyBase):
    id: UUID
    company_id: UUID

    class Config:
        from_attributes = True
