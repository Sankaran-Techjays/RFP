import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID, JSONType, ArrayType


class Company(Base):
    __tablename__ = "companies"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    industry = Column(String)
    founded_year = Column(Integer)
    employee_count = Column(Integer)
    annual_revenue = Column(Float)
    certifications = Column(ArrayType(), default=[])
    capabilities = Column(ArrayType(), default=[])
    regions = Column(ArrayType(), default=[])
    company_metadata = Column(JSONType(), default={})

    # Enhanced profile fields
    differentiators = Column(ArrayType(), default=[])  # Unique selling points
    technical_stack = Column(ArrayType(), default=[])  # Technologies used
    service_areas = Column(ArrayType(), default=[])  # Types of services offered

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", backref="companies")

    # Relationships to enhanced profile data
    key_personnel = relationship("KeyPersonnel", back_populates="company", cascade="all, delete-orphan")
    past_projects = relationship("PastProject", back_populates="company", cascade="all, delete-orphan")
    case_studies = relationship("CaseStudy", back_populates="company", cascade="all, delete-orphan")
    cost_structure = relationship("CostStructure", back_populates="company", uselist=False, cascade="all, delete-orphan")
