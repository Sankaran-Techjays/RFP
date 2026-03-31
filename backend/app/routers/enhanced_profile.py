from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from uuid import UUID
from app.database import get_db
from app.models.company import Company
from app.models.key_personnel import KeyPersonnel
from app.models.past_project import PastProject
from app.models.case_study import CaseStudy
from app.models.cost_structure import CostStructure
from app.models.user import User
from app.schemas.key_personnel import (
    KeyPersonnelCreate, KeyPersonnelUpdate, KeyPersonnelResponse
)
from app.schemas.past_project import (
    PastProjectCreate, PastProjectUpdate, PastProjectResponse
)
from app.schemas.case_study import (
    CaseStudyCreate, CaseStudyUpdate, CaseStudyResponse
)
from app.schemas.cost_structure import (
    CostStructureCreate, CostStructureUpdate, CostStructureResponse
)
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/v1/company/profile", tags=["enhanced-profile"])


def get_user_company(db: Session, user: User) -> Company:
    """Get the company for the current user or raise 404."""
    company = db.query(Company).filter(Company.user_id == user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found. Create a company first."
        )
    return company


# ==================== Key Personnel ====================

@router.get("/personnel", response_model=list[KeyPersonnelResponse])
def list_key_personnel(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all key personnel for the user's company."""
    company = get_user_company(db, current_user)
    return company.key_personnel


@router.post("/personnel", response_model=KeyPersonnelResponse, status_code=status.HTTP_201_CREATED)
def create_key_personnel(
    data: KeyPersonnelCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a key personnel to the company."""
    company = get_user_company(db, current_user)
    personnel = KeyPersonnel(**data.model_dump(), company_id=company.id)
    db.add(personnel)
    db.commit()
    db.refresh(personnel)
    return personnel


@router.get("/personnel/{personnel_id}", response_model=KeyPersonnelResponse)
def get_key_personnel(
    personnel_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific key personnel by ID."""
    company = get_user_company(db, current_user)
    personnel = db.query(KeyPersonnel).filter(
        KeyPersonnel.id == personnel_id,
        KeyPersonnel.company_id == company.id
    ).first()
    if not personnel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Personnel not found")
    return personnel


@router.put("/personnel/{personnel_id}", response_model=KeyPersonnelResponse)
def update_key_personnel(
    personnel_id: UUID,
    data: KeyPersonnelUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a key personnel."""
    company = get_user_company(db, current_user)
    personnel = db.query(KeyPersonnel).filter(
        KeyPersonnel.id == personnel_id,
        KeyPersonnel.company_id == company.id
    ).first()
    if not personnel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Personnel not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(personnel, field, value)

    db.commit()
    db.refresh(personnel)
    return personnel


@router.delete("/personnel/{personnel_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_key_personnel(
    personnel_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a key personnel."""
    company = get_user_company(db, current_user)
    personnel = db.query(KeyPersonnel).filter(
        KeyPersonnel.id == personnel_id,
        KeyPersonnel.company_id == company.id
    ).first()
    if not personnel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Personnel not found")

    db.delete(personnel)
    db.commit()


# ==================== Past Projects ====================

@router.get("/projects", response_model=list[PastProjectResponse])
def list_past_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all past projects for the user's company."""
    company = get_user_company(db, current_user)
    return company.past_projects


@router.post("/projects", response_model=PastProjectResponse, status_code=status.HTTP_201_CREATED)
def create_past_project(
    data: PastProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a past project to the company."""
    company = get_user_company(db, current_user)
    project = PastProject(**data.model_dump(), company_id=company.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects/{project_id}", response_model=PastProjectResponse)
def get_past_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific past project by ID."""
    company = get_user_company(db, current_user)
    project = db.query(PastProject).filter(
        PastProject.id == project_id,
        PastProject.company_id == company.id
    ).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.put("/projects/{project_id}", response_model=PastProjectResponse)
def update_past_project(
    project_id: UUID,
    data: PastProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a past project."""
    company = get_user_company(db, current_user)
    project = db.query(PastProject).filter(
        PastProject.id == project_id,
        PastProject.company_id == company.id
    ).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_past_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a past project."""
    company = get_user_company(db, current_user)
    project = db.query(PastProject).filter(
        PastProject.id == project_id,
        PastProject.company_id == company.id
    ).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    db.delete(project)
    db.commit()


# ==================== Case Studies ====================

@router.get("/case-studies", response_model=list[CaseStudyResponse])
def list_case_studies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all case studies for the user's company."""
    company = get_user_company(db, current_user)
    return company.case_studies


@router.post("/case-studies", response_model=CaseStudyResponse, status_code=status.HTTP_201_CREATED)
def create_case_study(
    data: CaseStudyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add a case study to the company."""
    company = get_user_company(db, current_user)
    case_study = CaseStudy(**data.model_dump(), company_id=company.id)
    db.add(case_study)
    db.commit()
    db.refresh(case_study)
    return case_study


@router.get("/case-studies/{case_study_id}", response_model=CaseStudyResponse)
def get_case_study(
    case_study_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific case study by ID."""
    company = get_user_company(db, current_user)
    case_study = db.query(CaseStudy).filter(
        CaseStudy.id == case_study_id,
        CaseStudy.company_id == company.id
    ).first()
    if not case_study:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case study not found")
    return case_study


@router.put("/case-studies/{case_study_id}", response_model=CaseStudyResponse)
def update_case_study(
    case_study_id: UUID,
    data: CaseStudyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a case study."""
    company = get_user_company(db, current_user)
    case_study = db.query(CaseStudy).filter(
        CaseStudy.id == case_study_id,
        CaseStudy.company_id == company.id
    ).first()
    if not case_study:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case study not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(case_study, field, value)

    db.commit()
    db.refresh(case_study)
    return case_study


@router.delete("/case-studies/{case_study_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_case_study(
    case_study_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a case study."""
    company = get_user_company(db, current_user)
    case_study = db.query(CaseStudy).filter(
        CaseStudy.id == case_study_id,
        CaseStudy.company_id == company.id
    ).first()
    if not case_study:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case study not found")

    db.delete(case_study)
    db.commit()


# ==================== Cost Structure ====================

@router.get("/cost-structure", response_model=CostStructureResponse)
def get_cost_structure(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the cost structure for the user's company."""
    company = get_user_company(db, current_user)
    if not company.cost_structure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cost structure not found. Create one first."
        )
    return company.cost_structure


@router.post("/cost-structure", response_model=CostStructureResponse, status_code=status.HTTP_201_CREATED)
def create_cost_structure(
    data: CostStructureCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create or replace cost structure for the company."""
    company = get_user_company(db, current_user)

    # Delete existing cost structure if exists
    if company.cost_structure:
        db.delete(company.cost_structure)
        db.flush()

    cost_structure = CostStructure(**data.model_dump(), company_id=company.id)
    db.add(cost_structure)
    db.commit()
    db.refresh(cost_structure)
    return cost_structure


@router.put("/cost-structure", response_model=CostStructureResponse)
def update_cost_structure(
    data: CostStructureUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update the cost structure for the user's company."""
    company = get_user_company(db, current_user)
    if not company.cost_structure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cost structure not found. Create one first."
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(company.cost_structure, field, value)

    db.commit()
    db.refresh(company.cost_structure)
    return company.cost_structure


@router.delete("/cost-structure", status_code=status.HTTP_204_NO_CONTENT)
def delete_cost_structure(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete the cost structure for the user's company."""
    company = get_user_company(db, current_user)
    if not company.cost_structure:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cost structure not found"
        )

    db.delete(company.cost_structure)
    db.commit()


# ==================== Bulk Operations ====================

@router.post("/demo-data", status_code=status.HTTP_201_CREATED)
def load_demo_enhanced_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Load demo data for enhanced profile (key personnel, past projects, case studies)."""
    company = get_user_company(db, current_user)

    # Clear existing data
    db.query(KeyPersonnel).filter(KeyPersonnel.company_id == company.id).delete()
    db.query(PastProject).filter(PastProject.company_id == company.id).delete()
    db.query(CaseStudy).filter(CaseStudy.company_id == company.id).delete()
    db.query(CostStructure).filter(CostStructure.company_id == company.id).delete()

    # Add demo key personnel
    personnel_data = [
        KeyPersonnel(
            company_id=company.id,
            name="Sarah Chen",
            role="Chief Executive Officer",
            years_experience=18,
            bio="Industry veteran with extensive experience in airport advertising and digital media transformation.",
            certifications=["MBA from IIM Ahmedabad", "Certified Digital Marketing Professional"],
            expertise_areas=["Strategic Planning", "Business Development", "Digital Transformation"],
            notable_projects="Led the digital transformation of Mumbai Airport advertising network"
        ),
        KeyPersonnel(
            company_id=company.id,
            name="Raj Patel",
            role="Chief Technology Officer",
            years_experience=15,
            bio="Technology leader specializing in digital signage systems and real-time analytics platforms.",
            certifications=["AWS Solutions Architect", "Google Cloud Professional"],
            expertise_areas=["Digital Signage", "IoT Systems", "Data Analytics", "Cloud Architecture"],
            notable_projects="Architected AdVision Analytics Platform serving 50+ airport locations"
        ),
        KeyPersonnel(
            company_id=company.id,
            name="Priya Sharma",
            role="Operations Director",
            years_experience=12,
            bio="Operations expert with track record of managing large-scale advertising installations.",
            certifications=["PMP Certified", "Six Sigma Black Belt"],
            expertise_areas=["Project Management", "Vendor Relations", "Quality Assurance"],
            notable_projects="Managed installation of 500+ digital displays across 4 major airports"
        ),
    ]

    # Add demo past projects
    projects_data = [
        PastProject(
            company_id=company.id,
            client_name="Mumbai International Airport",
            client_industry="Aviation",
            project_title="Digital Signage Network Upgrade",
            project_type="Digital Advertising Installation",
            description="Complete overhaul of the airport's advertising infrastructure with modern digital displays.",
            scope="Installation of 200 digital displays across terminals, including interactive wayfinding kiosks.",
            outcome="Successfully deployed India's largest airport digital advertising network.",
            results="40% increase in advertising revenue, 60% reduction in content update time.",
            year_completed=2023,
            project_value=5000000.0,
            team_size=25,
            duration_months=18,
            technologies_used=["Digital Signage", "Cloud CMS", "Real-time Analytics", "IoT Sensors"],
            relevance_tags=["airport", "digital", "large-scale", "analytics"]
        ),
        PastProject(
            company_id=company.id,
            client_name="Delhi Airport Authority",
            client_industry="Aviation",
            project_title="Interactive Advertising Kiosks",
            project_type="Interactive Display Systems",
            description="Deployment of touch-enabled advertising kiosks with passenger engagement features.",
            scope="50 interactive kiosks in high-traffic areas with multilingual support.",
            outcome="Created new revenue stream through interactive advertising experiences.",
            results="25% higher engagement rates compared to static displays, positive passenger feedback.",
            year_completed=2022,
            project_value=2000000.0,
            team_size=15,
            duration_months=12,
            technologies_used=["Touch Displays", "Multilingual UI", "Analytics Dashboard", "CMS"],
            relevance_tags=["interactive", "kiosk", "engagement", "multilingual"]
        ),
        PastProject(
            company_id=company.id,
            client_name="SpiceJet Airlines",
            client_industry="Aviation",
            project_title="Branded Gate Experience",
            project_type="Branded Environment",
            description="Complete branding solution for dedicated boarding gates.",
            scope="6 branded gates with coordinated digital and static advertising elements.",
            outcome="Enhanced brand visibility and passenger experience at key touchpoints.",
            results="35% increase in brand recall, successful pilot led to contract extension.",
            year_completed=2023,
            project_value=800000.0,
            team_size=8,
            duration_months=6,
            technologies_used=["LED Walls", "Static Displays", "Branded Environments"],
            relevance_tags=["branding", "gates", "airline", "visibility"]
        ),
    ]

    # Add demo case studies
    case_studies_data = [
        CaseStudy(
            company_id=company.id,
            title="Transforming Mumbai Airport's Advertising Ecosystem",
            client_name="Mumbai International Airport",
            industry="Aviation",
            challenge="The airport's aging advertising infrastructure was limiting revenue potential and advertiser interest. Static displays required manual updates, and there was no data on advertising effectiveness.",
            solution="Implemented a comprehensive digital signage network with 200+ displays, cloud-based content management, and real-time analytics. Deployed IoT sensors for foot traffic analysis and audience measurement.",
            results="Achieved 40% increase in advertising revenue within first year. Reduced content update time from days to minutes. Attracted premium advertisers with data-driven placement options.",
            key_metrics=["40% revenue increase", "200+ displays deployed", "Real-time analytics", "60% faster content updates"],
            technologies=["Digital Signage", "Cloud CMS", "IoT", "Analytics"],
            relevance_tags=["digital transformation", "airport", "analytics", "revenue growth"],
            testimonial="Acme Advertising Solutions transformed our approach to airport advertising. Their technology and expertise delivered measurable results.",
            testimonial_author="Vikram Desai",
            testimonial_role="Commercial Director, Mumbai International Airport"
        ),
        CaseStudy(
            company_id=company.id,
            title="Interactive Passenger Engagement at Delhi Airport",
            client_name="Delhi Airport Authority",
            industry="Aviation",
            challenge="Traditional advertising wasn't engaging passengers effectively. The airport wanted to create memorable advertising experiences while providing useful information to travelers.",
            solution="Deployed 50 interactive touch-screen kiosks combining advertising with wayfinding, flight information, and local recommendations. Implemented multilingual support for international travelers.",
            results="Achieved 25% higher engagement rates than static displays. Generated valuable passenger behavior data. Created new premium advertising inventory.",
            key_metrics=["25% higher engagement", "50 kiosks deployed", "8 languages supported", "New revenue stream"],
            technologies=["Interactive Displays", "Multilingual UI", "Data Analytics"],
            relevance_tags=["interactive", "engagement", "multilingual", "innovation"],
            testimonial="The interactive kiosks exceeded our expectations. Passengers love them, and advertisers are eager to participate.",
            testimonial_author="Meera Krishnan",
            testimonial_role="Head of Commercial, Delhi Airport Authority"
        ),
    ]

    # Add demo cost structure
    cost_structure_data = CostStructure(
        company_id=company.id,
        avg_hourly_rate=150.0,
        senior_hourly_rate=200.0,
        junior_hourly_rate=80.0,
        overhead_percentage=0.20,
        target_profit_margin=0.15,
        minimum_profit_margin=0.08,
        pricing_strategy="competitive",
        cost_benchmarks={
            "digital_signage": {"min_daily": 2500, "max_daily": 4500},
            "consulting": {"min_daily": 3000, "max_daily": 5000},
            "installation": {"min_daily": 2000, "max_daily": 3500}
        },
        typical_project_ranges={
            "small": [50000, 200000],
            "medium": [200000, 1000000],
            "large": [1000000, 5000000]
        }
    )

    for p in personnel_data:
        db.add(p)
    for proj in projects_data:
        db.add(proj)
    for cs in case_studies_data:
        db.add(cs)
    db.add(cost_structure_data)

    db.commit()

    return {
        "message": "Demo enhanced profile data loaded successfully",
        "key_personnel": len(personnel_data),
        "past_projects": len(projects_data),
        "case_studies": len(case_studies_data),
        "cost_structure": True
    }
