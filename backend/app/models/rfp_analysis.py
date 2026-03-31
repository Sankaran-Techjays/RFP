import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
import enum
from app.database import Base
from app.models.types import GUID, JSONType


class AnalysisStatus(str, enum.Enum):
    PARSING = "parsing"
    EXTRACTING = "extracting"
    MATCHING = "matching"
    SIMULATING = "simulating"
    OPTIMIZING = "optimizing"
    COMPLETE = "complete"
    ERROR = "error"


class RFPAnalysis(Base):
    __tablename__ = "rfp_analyses"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID(), ForeignKey("companies.id"), nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    raw_text = Column(Text)
    parsed_sections = Column(JSONType(), default=[])
    issuer_name = Column(String)
    issuer_industry = Column(String)
    project_title = Column(String)
    project_description = Column(Text)
    project_type = Column(String)  # e.g., "Software Development", "Construction", "Advertising"
    submission_deadline = Column(DateTime)
    status = Column(Enum(AnalysisStatus), default=AnalysisStatus.PARSING)
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company = relationship("Company", backref="rfp_analyses")
    criteria = relationship("ScoringCriterion", back_populates="rfp_analysis", cascade="all, delete-orphan")
    competitors = relationship("SimulatedCompetitor", back_populates="rfp_analysis", cascade="all, delete-orphan")
    proposals = relationship("GeneratedProposal", back_populates="rfp_analysis", cascade="all, delete-orphan")
