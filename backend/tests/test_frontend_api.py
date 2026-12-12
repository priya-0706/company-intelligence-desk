import pytest
from fastapi.testclient import TestClient

from backend.app.api import main
from backend.app.api.auth import get_current_user
from backend.app.db.database import User


client = TestClient(main.app)


@pytest.fixture
def authenticated_client():
    user = User(
        id="test-user",
        full_name="Test User",
        email="test@example.com",
        password_hash="unused",
    )
    main.app.dependency_overrides[get_current_user] = lambda: user
    try:
        yield client
    finally:
        main.app.dependency_overrides.pop(get_current_user, None)


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_auth_setup_status_exposes_readiness_without_secrets() -> None:
    response = client.get("/api/auth/status")
    assert response.status_code == 200
    status_payload = response.json()
    assert set(status_payload) == {
        "ready",
        "database_configured",
        "postgres_configured",
        "jwt_secret_configured",
    }
    assert all(isinstance(value, bool) for value in status_payload.values())


def test_batch_endpoint_rejects_more_than_five_companies(authenticated_client) -> None:
    response = authenticated_client.post(
        "/api/batch",
        json={"csv_text": "company_name\nA\nB\nC\nD\nE\nF\n"},
    )
    assert response.status_code == 422
    assert "5" in response.json()["detail"]


def test_research_endpoint_saves_returned_report(
    authenticated_client, monkeypatch
) -> None:
    saved = []

    class FakeReport:
        id = "test-report"

        def as_dict(self):
            return {"id": self.id, "company_name": "Example Co"}

    def fake_research(name: str) -> FakeReport:
        assert name == "Example Co"
        return FakeReport()

    monkeypatch.setattr(main.researcher, "research", fake_research)
    monkeypatch.setattr(
        main.repository,
        "save",
        lambda report, owner_id=None: saved.append((report.id, owner_id)),
    )

    response = authenticated_client.post(
        "/api/research", json={"company_name": " Example Co "}
    )

    assert response.status_code == 200
    assert response.json()["company_name"] == "Example Co"
    assert saved == [("test-report", "test-user")]


def test_history_query_is_scoped_to_authenticated_user(
    authenticated_client, monkeypatch
) -> None:
    scopes = []
    monkeypatch.setattr(
        main.repository,
        "search",
        lambda query, limit, owner_id: scopes.append((query, limit, owner_id)) or [],
    )

    response = authenticated_client.get("/api/history?query=Example")

    assert response.status_code == 200
    assert response.json() == []
    assert scopes == [("Example", 100, "test-user")]


def test_protected_dashboard_requires_a_bearer_token() -> None:
    response = client.get("/api/dashboard")
    assert response.status_code == 401
