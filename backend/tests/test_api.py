
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base, get_db
from backend.main import app
from backend import auth
from backend.models import User, Expense, Budget


# =====================================
# TEST DATABASE SETUP
# =====================================

@pytest.fixture
def client(monkeypatch):
    """Create a separate in-memory database for each test."""

    monkeypatch.setattr(
        auth,
        "SECRET_KEY",
        "test-only-secret-key-do-not-use-in-production"
    )

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


# =====================================
# HELPER - REGISTER AND LOGIN
# =====================================

def authenticated_headers(client):
    """Create a test user and return JWT headers."""

    client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


# =====================================
# TEST 1 - REGISTER
# =====================================

def test_register_user(client):

    response = client.post(
        "/register",
        json={
            "email": "newuser@example.com",
            "password": "SecurePassword123"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "newuser@example.com"
    assert "id" in data
    assert "password_hash" not in data


# =====================================
# TEST 2 - LOGIN
# =====================================

def test_login_user(client):

    client.post(
        "/register",
        json={
            "email": "student@example.com",
            "password": "TestPassword123"
        }
    )

    response = client.post(
        "/login",
        json={
            "email": "student@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


# =====================================
# TEST 3 - PROTECTED ENDPOINT
# =====================================

def test_unauthorized_user(client):

    response = client.get("/me")

    assert response.status_code in (401, 403)


# =====================================
# TEST 4 - CREATE AND READ EXPENSE
# =====================================

def test_create_expense(client):

    headers = authenticated_headers(client)

    response = client.post(
        "/expenses",
        json={
            "amount": "75.00",
            "category": "Food",
            "description": "Grocery shopping",
            "expense_date": "2026-12-22"
        },
        headers=headers
    )

    assert response.status_code == 201

    data = response.json()

    assert float(data["amount"]) == 75.00
    assert data["category"] == "Food"

    # Confirm expense is saved
    response = client.get(
        "/expenses",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


# =====================================
# TEST 5 - BUDGET SUMMARY
# =====================================

def test_budget_summary(client):

    headers = authenticated_headers(client)

    budget_response = client.post(
        "/budgets",
        json={
            "category": "Food",
            "monthly_limit": "500.00"
        },
        headers=headers
    )

    assert budget_response.status_code == 201

    expense_response = client.post(
        "/expenses",
        json={
            "amount": "75.00",
            "category": "Food",
            "description": "Groceries",
            "expense_date": "2026-12-22"
        },
        headers=headers
    )

    assert expense_response.status_code == 201

    response = client.get(
        "/budgets/summary",
        params={
            "year": 2026,
            "month": 12
        },
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()
    food = data["budgets"][0]

    assert food["category"] == "Food"
    assert float(food["monthly_limit"]) == 500.00
    assert float(food["spent"]) == 75.00
    assert float(food["remaining"]) == 425.00
    assert food["over_budget"] is False
