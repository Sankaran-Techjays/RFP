import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID


class GapQuestion(Base):
    """Questions generated based on gaps identified during RFP analysis."""
    __tablename__ = "gap_questions"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    rfp_analysis_id = Column(GUID(), ForeignKey("rfp_analyses.id"), nullable=False)
    criterion_id = Column(GUID(), ForeignKey("scoring_criteria.id"), nullable=True)

    # Question details
    question = Column(Text, nullable=False)
    context = Column(Text)  # Why this question is being asked
    gap_addressed = Column(String)  # Which gap this question addresses

    # User's answer
    answer = Column(Text)
    answered_at = Column(DateTime)

    # Whether this answer should be saved to company profile
    save_to_profile = Column(Boolean, default=False)
    profile_field = Column(String)  # Which profile section to save to (e.g., 'capabilities', 'past_projects')

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    rfp_analysis = relationship("RFPAnalysis", backref="gap_questions")
    criterion = relationship("ScoringCriterion", backref="gap_questions")
