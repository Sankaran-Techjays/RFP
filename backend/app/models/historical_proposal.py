import uuid
from datetime import datetime
from enum import Enum
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID, JSONType


class ProposalOutcome(str, Enum):
    WON = "won"
    LOST = "lost"
    PENDING = "pending"
    WITHDRAWN = "withdrawn"


class HistoricalProposal(Base):
    __tablename__ = "historical_proposals"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID(), ForeignKey("companies.id"), nullable=False)
    rfp_title = Column(String, nullable=False)
    rfp_issuer = Column(String)
    submission_date = Column(DateTime)
    outcome = Column(SQLEnum(ProposalOutcome), default=ProposalOutcome.PENDING)
    score_received = Column(Float)
    max_score = Column(Float)
    score_breakdown = Column(JSONType(), default={})
    lessons_learned = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company = relationship("Company", backref="historical_proposals")
