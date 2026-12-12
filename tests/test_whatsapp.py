from app.api.whatsapp_webhook import app
from fastapi.testclient import TestClient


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
