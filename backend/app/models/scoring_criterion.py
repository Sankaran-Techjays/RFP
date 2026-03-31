import uuid
from sqlalchemy import Column, String, Integer, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID, ArrayType, JSONType


class ScoringCriterion(Base):
    __tablename__ = "scoring_criteria"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    rfp_analysis_id = Column(GUID(), ForeignKey("rfp_analyses.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text)
    max_points = Column(Integer, default=10)
    weight_percentage = Column(Float)
    evaluation_method = Column(String, default="qualitative")
    our_estimated_score = Column(Float)
    our_score_justification = Column(Text)
    evidence = Column(ArrayType(), default=[])
    gaps = Column(ArrayType(), default=[])
    improvement_suggestions = Column(ArrayType(), default=[])
    confidence = Column(Float, default=0.7)
    criterion_category = Column(String)
    rubric_json = Column(JSONType())
    rubric_scores = Column(JSONType())

    rfp_analysis = relationship("RFPAnalysis", back_populates="criteria")
