import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
import enum
from app.database import Base
from app.models.types import GUID, JSONType


class StrategyType(str, enum.Enum):
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


class GeneratedProposal(Base):
    __tablename__ = "generated_proposals"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    rfp_analysis_id = Column(GUID(), ForeignKey("rfp_analyses.id"), nullable=False)
    strategy_type = Column(Enum(StrategyType), nullable=False)
    recommended_bid_amount = Column(Float)
    predicted_total_score = Column(Float)
    win_probability = Column(Float)
    executive_summary = Column(Text)
    full_proposal = Column(Text)
    section_contents = Column(JSONType(), default={})
    created_at = Column(DateTime, default=datetime.utcnow)

    rfp_analysis = relationship("RFPAnalysis", back_populates="proposals")
