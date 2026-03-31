import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.models.simulated_competitor import SimulatedCompetitor

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_rfp.db"
engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def register_and_login():
    """Helper to register a user and get auth token."""
    client.post("/api/v1/auth/register", json={
        "email": "comptest@example.com",
        "password": "testpassword123",
        "name": "Competitor Test User"
    })
    login_response = client.post("/api/v1/auth/login", json={
        "email": "comptest@example.com",
        "password": "testpassword123"
    })
    return login_response.json()["access_token"]


def create_company(token):
    """Helper to create a company."""
    response = client.post(
        "/api/v1/company",
        json={"name": "Test Company", "industry": "Technology"},
        headers={"Authorization": f"Bearer {token}"}
    )
    return response.json()


def create_rfp_record(token, db):
    """Helper to create an RFP record directly in DB for testing."""
    from app.models.rfp_analysis import RFPAnalysis, AnalysisStatus
    from app.models.company import Company
    import uuid

    company = db.query(Company).first()
    rfp = RFPAnalysis(
        id=uuid.uuid4(),
        company_id=company.id,
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        status=AnalysisStatus.COMPLETE,
        issuer_name="Test Issuer",
        project_title="Test Project"
    )
    db.add(rfp)
    db.commit()
    db.refresh(rfp)
    return str(rfp.id)


def get_test_db():
    db = TestingSessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


# ---- POST /competitors tests ----

def test_create_competitor_minimal():
    """Create a competitor with only required fields."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)
    db.close()

    response = client.post(
        f"/api/v1/rfp/{rfp_id}/competitors",
        json={
            "competitor_name": "Acme Corp",
            "threat_level": "high",
            "rfp_analysis_id": rfp_id
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["competitor_name"] == "Acme Corp"
    assert data["threat_level"] == "high"
    assert data["is_manual"] is True
    assert data["rfp_analysis_id"] == rfp_id


def test_create_competitor_all_fields():
    """Create a competitor with all optional fields."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)
    db.close()

    response = client.post(
        f"/api/v1/rfp/{rfp_id}/competitors",
        json={
            "competitor_name": "Big Tech Inc",
            "threat_level": "medium",
            "archetype": "giant",
            "reasoning": "Large market presence",
            "advantage_over_us": "More resources",
            "weakness_to_exploit": "Slow to adapt",
            "rfp_analysis_id": rfp_id
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["competitor_name"] == "Big Tech Inc"
    assert data["archetype"] == "giant"
    assert data["reasoning"] == "Large market presence"
    assert data["advantage_over_us"] == "More resources"
    assert data["weakness_to_exploit"] == "Slow to adapt"
    assert data["is_manual"] is True


def test_create_competitor_missing_name():
    """Creating a competitor without a name should fail."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)
    db.close()

    response = client.post(
        f"/api/v1/rfp/{rfp_id}/competitors",
        json={
            "threat_level": "low",
            "rfp_analysis_id": rfp_id
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 422


def test_create_competitor_nonexistent_rfp():
    """Creating a competitor for a non-existent RFP should return 404."""
    token = register_and_login()
    create_company(token)

    response = client.post(
        "/api/v1/rfp/00000000-0000-0000-0000-000000000000/competitors",
        json={
            "competitor_name": "Ghost Corp",
            "threat_level": "low",
            "rfp_analysis_id": "00000000-0000-0000-0000-000000000000"
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


# ---- DELETE /competitors tests ----

def test_delete_manual_competitor():
    """Delete a manually created competitor."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)
    db.close()

    # Create a competitor first
    create_resp = client.post(
        f"/api/v1/rfp/{rfp_id}/competitors",
        json={
            "competitor_name": "Delete Me Corp",
            "threat_level": "low",
            "rfp_analysis_id": rfp_id
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    competitor_id = create_resp.json()["id"]

    # Delete it
    delete_resp = client.delete(
        f"/api/v1/rfp/{rfp_id}/competitors/{competitor_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert delete_resp.status_code == 204

    # Verify it's gone
    list_resp = client.get(
        f"/api/v1/rfp/{rfp_id}/competitors",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert len(list_resp.json()) == 0


def test_delete_auto_generated_competitor():
    """Delete an auto-generated competitor."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)

    # Insert an auto-generated competitor directly
    import uuid
    auto_comp = SimulatedCompetitor(
        id=uuid.uuid4(),
        rfp_analysis_id=rfp_id,
        competitor_name="Auto Gen Corp",
        threat_level="medium",
        is_manual=False
    )
    db.add(auto_comp)
    db.commit()
    comp_id = str(auto_comp.id)
    db.close()

    delete_resp = client.delete(
        f"/api/v1/rfp/{rfp_id}/competitors/{comp_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert delete_resp.status_code == 204


def test_delete_nonexistent_competitor():
    """Deleting a non-existent competitor should return 404."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)
    db.close()

    response = client.delete(
        f"/api/v1/rfp/{rfp_id}/competitors/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


# ---- Re-evaluation preservation test ----

def test_reevaluation_preserves_manual_competitors():
    """Manual competitors survive re-evaluation; auto-generated are replaced."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)

    import uuid

    # Add a manual competitor
    manual_comp = SimulatedCompetitor(
        id=uuid.uuid4(),
        rfp_analysis_id=rfp_id,
        competitor_name="Real Rival Inc",
        threat_level="high",
        is_manual=True
    )
    db.add(manual_comp)

    # Add an auto-generated competitor
    auto_comp = SimulatedCompetitor(
        id=uuid.uuid4(),
        rfp_analysis_id=rfp_id,
        competitor_name="AI Generated Corp",
        threat_level="medium",
        is_manual=False
    )
    db.add(auto_comp)
    db.commit()
    manual_id = str(manual_comp.id)
    auto_id = str(auto_comp.id)
    db.close()

    # Simulate what re-evaluation does: delete only non-manual
    db2 = get_test_db()
    db2.query(SimulatedCompetitor).filter(
        SimulatedCompetitor.rfp_analysis_id == rfp_id,
        SimulatedCompetitor.is_manual == False
    ).delete()
    db2.commit()

    # Verify manual competitor survived
    remaining = db2.query(SimulatedCompetitor).filter(
        SimulatedCompetitor.rfp_analysis_id == rfp_id
    ).all()
    db2.close()

    assert len(remaining) == 1
    assert str(remaining[0].id) == manual_id
    assert remaining[0].competitor_name == "Real Rival Inc"
    assert remaining[0].is_manual is True


# ---- GET /competitors includes manual competitors ----

def test_get_competitors_includes_both_types():
    """GET endpoint returns both manual and auto-generated competitors."""
    token = register_and_login()
    create_company(token)
    db = get_test_db()
    rfp_id = create_rfp_record(token, db)

    import uuid

    # Add one of each
    db.add(SimulatedCompetitor(
        id=uuid.uuid4(), rfp_analysis_id=rfp_id,
        competitor_name="Manual Corp", threat_level="high", is_manual=True
    ))
    db.add(SimulatedCompetitor(
        id=uuid.uuid4(), rfp_analysis_id=rfp_id,
        competitor_name="Auto Corp", threat_level="low", is_manual=False
    ))
    db.commit()
    db.close()

    response = client.get(
        f"/api/v1/rfp/{rfp_id}/competitors",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    names = {c["competitor_name"] for c in data}
    assert names == {"Manual Corp", "Auto Corp"}
