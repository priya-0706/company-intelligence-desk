from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.api.auth import auth_configuration_status, get_auth_db
from backend.app.api.main import app
from backend.app.db.database import Base
from backend.config import SETTINGS


@pytest.fixture
def auth_client(tmp_path, monkeypatch) -> Iterator[TestClient]:
    database_path = tmp_path / "auth-test.db"
    test_engine = create_engine(f"sqlite:///{database_path}")
    Base.metadata.create_all(test_engine)

    def override_auth_db():
        with Session(test_engine) as session:
            yield session

    monkeypatch.setattr(SETTINGS, "database_url", f"sqlite:///{database_path}")
    monkeypatch.setattr(SETTINGS, "jwt_secret_key", "test-jwt-secret-with-at-least-32-characters")
    app.dependency_overrides[get_auth_db] = override_auth_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_auth_db, None)
        test_engine.dispose()


def test_sqlite_and_jwt_configuration_is_ready(monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "database_url", "sqlite:///./data/company_research.db")
    monkeypatch.setattr(
        SETTINGS, "jwt_secret_key", "test-jwt-secret-with-at-least-32-characters"
    )

    assert auth_configuration_status() == {
        "ready": True,
        "database_configured": True,
        "postgres_configured": False,
        "jwt_secret_configured": True,
    }


def test_auth_configuration_rejects_missing_jwt_secret(monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "database_url", "sqlite:///./data/company_research.db")
    monkeypatch.setattr(SETTINGS, "jwt_secret_key", "")

    assert auth_configuration_status()["ready"] is False


def test_registration_login_and_profile(auth_client: TestClient) -> None:
    registration = auth_client.post(
        "/api/auth/register",
        json={
            "full_name": "Avery Brown",
            "email": "avery@example.com",
            "password": "a-secure-password-2026",
        },
    )
    assert registration.status_code == 201
    session = registration.json()
    assert session["user"]["email"] == "avery@example.com"
    assert session["user"]["full_name"] == "Avery Brown"
    assert "password" not in session["user"]

    headers = {"Authorization": f"Bearer {session['access_token']}"}
    profile = auth_client.get("/api/auth/me", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["id"] == session["user"]["id"]

    login = auth_client.post(
        "/api/auth/login",
        json={"email": "AVERY@example.com", "password": "a-secure-password-2026"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == session["user"]["id"]


def test_profile_update_and_password_change(auth_client: TestClient) -> None:
    registration = auth_client.post(
        "/api/auth/register",
        json={
            "full_name": "Taylor Green",
            "email": "taylor@example.com",
            "password": "old-password-secure-123",
        },
    )
    token = registration.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    updated = auth_client.patch(
        "/api/auth/me",
        json={"full_name": "Taylor Reed"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Taylor Reed"

    changed = auth_client.post(
        "/api/auth/change-password",
        json={
            "current_password": "old-password-secure-123",
            "new_password": "new-password-secure-456",
        },
        headers=headers,
    )
    assert changed.status_code == 200

    old_password_login = auth_client.post(
        "/api/auth/login",
        json={"email": "taylor@example.com", "password": "old-password-secure-123"},
    )
    new_password_login = auth_client.post(
        "/api/auth/login",
        json={"email": "taylor@example.com", "password": "new-password-secure-456"},
    )
    assert old_password_login.status_code == 401
    assert new_password_login.status_code == 200


def test_registration_requires_a_long_password(auth_client: TestClient) -> None:
    response = auth_client.post(
        "/api/auth/register",
        json={
            "full_name": "Short Password",
            "email": "short@example.com",
            "password": "too-short",
        },
    )
    assert response.status_code == 422


def test_invalid_jwt_is_rejected(auth_client: TestClient) -> None:
    response = auth_client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert response.status_code == 401
