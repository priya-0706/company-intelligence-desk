from backend.app.api.whatsapp_webhook import app
from fastapi.testclient import TestClient
from backend.config import SETTINGS


def test_webhook_rejects_wrong_verify_token() -> None:
    client = TestClient(app)
    response = client.get(
        "/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong",
            "hub.challenge": "123",
        },
    )
    assert response.status_code == 403


def test_webhook_returns_challenge_for_valid_token(monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "whatsapp_verify_token", "expected-token")
    client = TestClient(app)
    response = client.get(
        "/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "expected-token",
            "hub.challenge": "challenge-123",
        },
    )
    assert response.status_code == 200
    assert response.text == "challenge-123"


def test_webhook_requires_signature_secret(monkeypatch) -> None:
    monkeypatch.setattr(SETTINGS, "whatsapp_app_secret", "")
    client = TestClient(app)
    response = client.post("/webhook", content=b'{"object":"whatsapp_business_account"}')
    assert response.status_code == 503
