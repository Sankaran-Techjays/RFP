from pydantic import BaseModel
from uuid import UUID
from typing import Optional


class KeyPersonnelBase(BaseModel):
    name: str
    role: str
    years_experience: Optional[int] = None
    bio: Optional[str] = None
    certifications: list[str] = []
    expertise_areas: list[str] = []
    notable_projects: Optional[str] = None


class KeyPersonnelCreate(KeyPersonnelBase):
    pass


class KeyPersonnelUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    years_experience: Optional[int] = None
    bio: Optional[str] = None
    certifications: Optional[list[str]] = None
    expertise_areas: Optional[list[str]] = None
    notable_projects: Optional[str] = None


class KeyPersonnelResponse(KeyPersonnelBase):
    id: UUID
    company_id: UUID

    class Config:
        from_attributes = True
