"""WhatsApp Cloud API sender and explicit simulator."""

import hmac
import hashlib

import requests

from backend.config import SETTINGS


class WhatsAppSender:
    def send(self, recipient: str, message: str) -> dict:
        token = SETTINGS.whatsapp_access_token
        phone_id = SETTINGS.whatsapp_phone_number_id
        if not token or not phone_id:
            return {
                "mode": "SIMULATED",
                "sent": False,
                "label": "SIMULATED - not sent through WhatsApp",
            }

        url = f"https://graph.facebook.com/v21.0/{phone_id}/messages"
        response = requests.post(
            url,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={
                "messaging_product": "whatsapp",
                "to": recipient,
                "type": "text",
                "text": {"body": message},
            },
            timeout=15,
        )
        response.raise_for_status()
        return {"mode": "REAL", "sent": True, "label": "Sent through WhatsApp"}


def verify_signature(raw_body: bytes, signature: str | None) -> bool:
    secret = SETTINGS.whatsapp_app_secret
    if not secret:
        return False
    if not signature or not signature.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature.split("=", 1)[1], expected)
