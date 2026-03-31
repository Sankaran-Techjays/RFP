import uuid
from sqlalchemy import Column, String, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID, ArrayType


class CaseStudy(Base):
    """Detailed case studies that showcase company expertise."""
    __tablename__ = "case_studies"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID(), ForeignKey("companies.id"), nullable=False)

    # Case study structure
    title = Column(String, nullable=False)
    client_name = Column(String)  # Can be anonymized like "Leading Healthcare Provider"
    industry = Column(String)

    # Problem-Solution-Results format
    challenge = Column(Text)  # What problem did the client face?
    solution = Column(Text)  # What did your company do?
    results = Column(Text)  # What were the outcomes?

    # Metrics and highlights
    key_metrics = Column(ArrayType(), default=[])  # e.g., ["50% cost reduction", "3x faster delivery"]
    technologies = Column(ArrayType(), default=[])
    relevance_tags = Column(ArrayType(), default=[])  # For matching to RFP criteria

    # Optional testimonial
    testimonial = Column(Text)
    testimonial_author = Column(String)
    testimonial_role = Column(String)

    company = relationship("Company", back_populates="case_studies")
