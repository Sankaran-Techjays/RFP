import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_proposals.db"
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
        "email": "test@example.com",
        "password": "testpassword123",
        "name": "Test User"
    })
    login_response = client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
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


def test_create_proposal_without_company():
    """Test creating a proposal without a company should fail."""
    token = register_and_login()
    response = client.post(
        "/api/v1/proposals",
        json={"rfp_title": "Test RFP"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 400
    assert "company" in response.json()["detail"].lower()


def test_create_proposal():
    """Test creating a new proposal."""
    token = register_and_login()
    create_company(token)

    response = client.post(
        "/api/v1/proposals",
        json={
            "rfp_title": "Airport Advertising RFP",
            "rfp_issuer": "Mumbai Airport Authority",
            "industry_sector": "Aviation",
            "outcome": "pending",
            "bid_amount": 500000.00
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["rfp_title"] == "Airport Advertising RFP"
    assert data["rfp_issuer"] == "Mumbai Airport Authority"
    assert data["bid_amount"] == 500000.00
    assert "id" in data
    assert "company_id" in data


def test_list_proposals():
    """Test listing proposals."""
    token = register_and_login()
    create_company(token)

    # Create two proposals
    client.post(
        "/api/v1/proposals",
        json={"rfp_title": "First RFP"},
        headers={"Authorization": f"Bearer {token}"}
    )
    client.post(
        "/api/v1/proposals",
        json={"rfp_title": "Second RFP"},
        headers={"Authorization": f"Bearer {token}"}
    )

    response = client.get(
        "/api/v1/proposals",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_get_proposal():
    """Test getting a single proposal."""
    token = register_and_login()
    create_company(token)

    create_response = client.post(
        "/api/v1/proposals",
        json={"rfp_title": "Test RFP"},
        headers={"Authorization": f"Bearer {token}"}
    )
    proposal_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/proposals/{proposal_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["rfp_title"] == "Test RFP"


def test_get_nonexistent_proposal():
    """Test getting a proposal that doesn't exist."""
    token = register_and_login()
    create_company(token)

    response = client.get(
        "/api/v1/proposals/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


def test_update_proposal():
    """Test updating a proposal."""
    token = register_and_login()
    create_company(token)

    create_response = client.post(
        "/api/v1/proposals",
        json={"rfp_title": "Original Title", "outcome": "pending"},
        headers={"Authorization": f"Bearer {token}"}
    )
    proposal_id = create_response.json()["id"]

    response = client.put(
        f"/api/v1/proposals/{proposal_id}",
        json={
            "rfp_title": "Updated Title",
            "outcome": "won",
            "lessons_learned": "We won by focusing on value proposition"
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["rfp_title"] == "Updated Title"
    assert data["outcome"] == "won"
    assert data["lessons_learned"] == "We won by focusing on value proposition"


def test_delete_proposal():
    """Test deleting a proposal."""
    token = register_and_login()
    create_company(token)

    create_response = client.post(
        "/api/v1/proposals",
        json={"rfp_title": "To Be Deleted"},
        headers={"Authorization": f"Bearer {token}"}
    )
    proposal_id = create_response.json()["id"]

    # Delete the proposal
    response = client.delete(
        f"/api/v1/proposals/{proposal_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 204

    # Verify it's gone
    get_response = client.get(
        f"/api/v1/proposals/{proposal_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert get_response.status_code == 404


def test_delete_nonexistent_proposal():
    """Test deleting a proposal that doesn't exist."""
    token = register_and_login()
    create_company(token)

    response = client.delete(
        "/api/v1/proposals/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


def test_proposal_isolation():
    """Test that users can only see their own company's proposals."""
    # Create first user and proposal
    token1 = register_and_login()
    create_company(token1)
    create_response = client.post(
        "/api/v1/proposals",
        json={"rfp_title": "User 1 Proposal"},
        headers={"Authorization": f"Bearer {token1}"}
    )
    proposal_id = create_response.json()["id"]

    # Create second user
    client.post("/api/v1/auth/register", json={
        "email": "test2@example.com",
        "password": "testpassword123",
        "name": "Test User 2"
    })
    login2_response = client.post("/api/v1/auth/login", json={
        "email": "test2@example.com",
        "password": "testpassword123"
    })
    token2 = login2_response.json()["access_token"]

    # Create company for user 2
    client.post(
        "/api/v1/company",
        json={"name": "Company 2"},
        headers={"Authorization": f"Bearer {token2}"}
    )

    # User 2 should not see user 1's proposals
    list_response = client.get(
        "/api/v1/proposals",
        headers={"Authorization": f"Bearer {token2}"}
    )
    assert list_response.status_code == 200
    assert len(list_response.json()) == 0

    # User 2 should not be able to get user 1's proposal
    get_response = client.get(
        f"/api/v1/proposals/{proposal_id}",
        headers={"Authorization": f"Bearer {token2}"}
    )
    assert get_response.status_code == 404
