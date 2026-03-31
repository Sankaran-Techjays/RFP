import pytest
import io
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock
from app.main import app
from app.database import Base, get_db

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
        "email": "rfptest@example.com",
        "password": "testpassword123",
        "name": "RFP Test User"
    })
    login_response = client.post("/api/v1/auth/login", json={
        "email": "rfptest@example.com",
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


def test_list_rfp_empty():
    """Test listing RFP analyses when none exist."""
    token = register_and_login()
    create_company(token)

    response = client.get(
        "/api/v1/rfp",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json() == []


def test_list_rfp_no_company():
    """Test listing RFP analyses without a company returns empty list."""
    token = register_and_login()

    response = client.get(
        "/api/v1/rfp",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json() == []


def test_upload_rfp_without_company():
    """Test uploading RFP without a company should fail."""
    token = register_and_login()

    # Create a fake PDF file
    file_content = b"%PDF-1.4\nTest PDF content"
    files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}

    response = client.post(
        "/api/v1/rfp/upload",
        files=files,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 400
    assert "company" in response.json()["detail"].lower()


def test_upload_rfp_invalid_file_type():
    """Test uploading an invalid file type."""
    token = register_and_login()
    create_company(token)

    # Create a text file (invalid type)
    file_content = b"This is just a text file"
    files = {"file": ("test.txt", io.BytesIO(file_content), "text/plain")}

    response = client.post(
        "/api/v1/rfp/upload",
        files=files,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail["code"] == "INVALID_FILE_TYPE"


def test_get_nonexistent_rfp():
    """Test getting an RFP that doesn't exist."""
    token = register_and_login()
    create_company(token)

    response = client.get(
        "/api/v1/rfp/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


def test_get_rfp_criteria_nonexistent():
    """Test getting criteria for an RFP that doesn't exist."""
    token = register_and_login()
    create_company(token)

    response = client.get(
        "/api/v1/rfp/00000000-0000-0000-0000-000000000000/criteria",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


def test_update_criterion_nonexistent():
    """Test updating a criterion that doesn't exist."""
    token = register_and_login()
    create_company(token)

    response = client.put(
        "/api/v1/rfp/00000000-0000-0000-0000-000000000000/criteria/00000000-0000-0000-0000-000000000000",
        json={"name": "Updated Name"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


def test_upload_rfp_success():
    """Test successful RFP upload with mocked file operations."""
    token = register_and_login()
    create_company(token)

    # Mock save_upload to avoid actual file operations
    with patch('app.routers.rfp.save_upload') as mock_save:
        mock_save.return_value = "/fake/path/test.pdf"

        file_content = b"%PDF-1.4\nTest PDF content"
        files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}

        response = client.post(
            "/api/v1/rfp/upload",
            files=files,
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["original_filename"] == "test.pdf"
        assert data["status"] == "parsing"
        assert "id" in data
        assert "message" in data


def test_list_rfp_after_upload():
    """Test listing RFP analyses after uploading."""
    token = register_and_login()
    create_company(token)

    # Mock save_upload to avoid actual file operations
    with patch('app.routers.rfp.save_upload') as mock_save:
        mock_save.return_value = "/fake/path/test.pdf"

        file_content = b"%PDF-1.4\nTest PDF content"
        files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}

        # Upload an RFP
        upload_response = client.post(
            "/api/v1/rfp/upload",
            files=files,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert upload_response.status_code == 201

    # List RFPs
    list_response = client.get(
        "/api/v1/rfp",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert list_response.status_code == 200
    data = list_response.json()
    assert len(data) == 1
    assert data[0]["original_filename"] == "test.pdf"


def test_get_rfp_after_upload():
    """Test getting a specific RFP after uploading."""
    token = register_and_login()
    create_company(token)

    # Mock save_upload to avoid actual file operations
    with patch('app.routers.rfp.save_upload') as mock_save:
        mock_save.return_value = "/fake/path/test.pdf"

        file_content = b"%PDF-1.4\nTest PDF content"
        files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}

        # Upload an RFP
        upload_response = client.post(
            "/api/v1/rfp/upload",
            files=files,
            headers={"Authorization": f"Bearer {token}"}
        )
        rfp_id = upload_response.json()["id"]

    # Get the RFP
    get_response = client.get(
        f"/api/v1/rfp/{rfp_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert get_response.status_code == 200
    data = get_response.json()
    assert data["id"] == rfp_id
    assert data["original_filename"] == "test.pdf"
    assert data["file_path"] == "/fake/path/test.pdf"


def test_rfp_isolation():
    """Test that users can only see their own company's RFPs."""
    # Create first user and upload RFP
    token1 = register_and_login()
    create_company(token1)

    with patch('app.routers.rfp.save_upload') as mock_save:
        mock_save.return_value = "/fake/path/test.pdf"

        file_content = b"%PDF-1.4\nTest PDF content"
        files = {"file": ("user1.pdf", io.BytesIO(file_content), "application/pdf")}

        upload_response = client.post(
            "/api/v1/rfp/upload",
            files=files,
            headers={"Authorization": f"Bearer {token1}"}
        )
        rfp_id = upload_response.json()["id"]

    # Create second user
    client.post("/api/v1/auth/register", json={
        "email": "rfptest2@example.com",
        "password": "testpassword123",
        "name": "RFP Test User 2"
    })
    login2_response = client.post("/api/v1/auth/login", json={
        "email": "rfptest2@example.com",
        "password": "testpassword123"
    })
    token2 = login2_response.json()["access_token"]

    # Create company for user 2
    client.post(
        "/api/v1/company",
        json={"name": "Company 2"},
        headers={"Authorization": f"Bearer {token2}"}
    )

    # User 2 should not see user 1's RFPs
    list_response = client.get(
        "/api/v1/rfp",
        headers={"Authorization": f"Bearer {token2}"}
    )
    assert list_response.status_code == 200
    assert len(list_response.json()) == 0

    # User 2 should not be able to get user 1's RFP
    get_response = client.get(
        f"/api/v1/rfp/{rfp_id}",
        headers={"Authorization": f"Bearer {token2}"}
    )
    assert get_response.status_code == 404
