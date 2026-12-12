"""FastAPI WhatsApp webhook."""

from fastapi import FastAPI, Header, HTTPException, Request

from app.services.whatsapp import verify_signature
from config import SETTINGS

app = FastAPI(title="Company Research WhatsApp Webhook")


@app.get("/webhook")
async def verify_webhook(
    hub_mode: str | None = None,
    hub_verify_token: str | None = None,
    hub_challenge: str | None = None,
):
    if hub_mode == "subscribe" and hub_verify_token == SETTINGS.whatsapp_verify_token:
        return int(hub_challenge or "0")
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook")
async def receive_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
):
    body = await request.body()
    if SETTINGS.whatsapp_app_secret and not verify_signature(body, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid signature")
    return {"status": "received"}
