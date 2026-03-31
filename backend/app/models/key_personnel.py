import uuid
from sqlalchemy import Column, String, Integer, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID, ArrayType


class KeyPersonnel(Base):
    """Key team members who can be highlighted in proposals."""
    __tablename__ = "key_personnel"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID(), ForeignKey("companies.id"), nullable=False)
    name = Column(String, nullable=False)
    role = Column(String, nullable=False)  # e.g., "Project Manager", "Lead Developer"
    years_experience = Column(Integer)
    bio = Column(Text)  # Brief professional summary
    certifications = Column(ArrayType(), default=[])  # Individual certifications
    expertise_areas = Column(ArrayType(), default=[])  # e.g., ["React", "AWS", "E-commerce"]
    notable_projects = Column(Text)  # Brief description of notable work

    company = relationship("Company", back_populates="key_personnel")
