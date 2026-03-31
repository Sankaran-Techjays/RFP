import uuid
from sqlalchemy import Column, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base
from app.models.types import GUID, JSONType


class CostStructure(Base):
    """Company cost structure for accurate pricing and margin calculations."""
    __tablename__ = "cost_structures"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    company_id = Column(GUID(), ForeignKey("companies.id"), nullable=False, unique=True)

    # Labor costs (hourly rates)
    avg_hourly_rate = Column(Float)  # Average blended rate
    senior_hourly_rate = Column(Float)  # Senior/expert rate
    junior_hourly_rate = Column(Float)  # Junior/entry rate

    # Overhead and margins
    overhead_percentage = Column(Float, default=0.20)  # 20% overhead
    target_profit_margin = Column(Float, default=0.15)  # 15% target margin
    minimum_profit_margin = Column(Float, default=0.08)  # 8% minimum acceptable

    # Pricing strategy
    pricing_strategy = Column(String)  # "premium", "competitive", "value"

    # Benchmark data (JSON for flexibility)
    cost_benchmarks = Column(JSONType(), default={})
    # Example: {"software_dev": {"min_daily": 2500, "max_daily": 5000}, "consulting": {"min_daily": 3000}}

    # Typical project ranges (JSON)
    typical_project_ranges = Column(JSONType(), default={})
    # Example: {"small": [50000, 200000], "medium": [200000, 1000000], "large": [1000000, 5000000]}

    company = relationship("Company", back_populates="cost_structure")
