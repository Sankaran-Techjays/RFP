from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.company import CompanyCreate, CompanyUpdate, CompanyResponse
from app.models.company import Company
from app.models.user import User
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/v1/company", tags=["company"])


@router.get("", response_model=CompanyResponse | None)
def get_company(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    return company


@router.post("", response_model=CompanyResponse)
def create_company(
    company_data: CompanyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    existing = db.query(Company).filter(Company.user_id == current_user.id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has a company profile"
        )

    company = Company(**company_data.model_dump(), user_id=current_user.id)
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


@router.put("", response_model=CompanyResponse)
def update_company(
    company_data: CompanyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found"
        )

    update_data = company_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(company, field, value)

    db.commit()
    db.refresh(company)
    return company


@router.post("/demo", response_model=CompanyResponse)
def load_demo_company(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    existing = db.query(Company).filter(Company.user_id == current_user.id).first()
    if existing:
        db.delete(existing)

    demo_company = Company(
        user_id=current_user.id,
        name="Acme Advertising Solutions",
        industry="Airport Advertising",
        founded_year=2012,
        employee_count=150,
        annual_revenue=25000000,
        certifications=["ISO 9001", "WBENC Women-Owned", "Google Partner"],
        capabilities=["Digital Signage", "Static Billboards", "Interactive Displays", "Analytics"],
        regions=["Mumbai", "Delhi", "Bangalore", "Chennai"],
        company_metadata={
            "revenue_growth_3yr": 23,
            "notable_clients": ["Air India", "Indigo", "SpiceJet"],
            "proprietary_tech": "AdVision Analytics Platform"
        },
        # Enhanced profile fields
        differentiators=[
            "Proprietary AdVision Analytics Platform",
            "Largest airport advertising network in India",
            "Real-time campaign performance tracking",
            "24/7 dedicated support team"
        ],
        technical_stack=[
            "Cloud CMS", "IoT Sensors", "Real-time Analytics",
            "Digital Signage Software", "Content Management Systems"
        ],
        service_areas=[
            "Digital Advertising", "Static Advertising", "Interactive Kiosks",
            "Branded Environments", "Analytics & Reporting", "Campaign Management"
        ]
    )
    db.add(demo_company)
    db.commit()
    db.refresh(demo_company)
    return demo_company
