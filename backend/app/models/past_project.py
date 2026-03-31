import uuid
from sqlalchemy import Column, String, Integer, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID, ArrayType


class PastProject(Base):
    """Past projects completed by the company - evidence for RFP scoring."""
    __tablename__ = "past_projects"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID(), ForeignKey("companies.id"), nullable=False)

    # Client information
    client_name = Column(String, nullable=False)
    client_industry = Column(String)  # e.g., "Healthcare", "Retail", "Government"

    # Project details
    project_title = Column(String, nullable=False)
    project_type = Column(String)  # e.g., "Software Development", "Website", "Mobile App"
    description = Column(Text)
    scope = Column(Text)  # What was delivered

    # Outcomes
    outcome = Column(String)  # "Completed", "Ongoing", "Won Award"
    results = Column(Text)  # Quantifiable results if available

    # Metadata
    year_completed = Column(Integer)
    project_value = Column(Float)  # Contract value if shareable
    team_size = Column(Integer)
    duration_months = Column(Integer)

    # For matching to RFP criteria
    technologies_used = Column(ArrayType(), default=[])  # e.g., ["React", "Python", "AWS"]
    relevance_tags = Column(ArrayType(), default=[])  # e.g., ["e-commerce", "healthcare", "government"]

    company = relationship("Company", back_populates="past_projects")
