import uuid
from sqlalchemy import Column, String, Float, ForeignKey, Text, Enum, Boolean
from sqlalchemy.orm import relationship
import enum
from app.database import Base
from app.models.types import GUID, JSONType


class ThreatLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class SimulatedCompetitor(Base):
    __tablename__ = "simulated_competitors"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    rfp_analysis_id = Column(GUID(), ForeignKey("rfp_analyses.id"), nullable=False)
    competitor_name = Column(String, nullable=False)
    archetype = Column(String)  # incumbent, newcomer, giant, specialist, value_player
    profile = Column(JSONType(), default={})
    predicted_scores = Column(JSONType(), default={})
    predicted_total_score = Column(Float)
    predicted_bid_amount = Column(Float)
    threat_level = Column(Enum(ThreatLevel), default=ThreatLevel.MEDIUM)
    reasoning = Column(Text)
    advantage_over_us = Column(Text)
    weakness_to_exploit = Column(Text)
    is_manual = Column(Boolean, default=False)

    rfp_analysis = relationship("RFPAnalysis", back_populates="competitors")
