"""FastAPI WhatsApp webhook."""

from fastapi import APIRouter, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from backend.app.services.whatsapp import verify_signature
from backend.config import SETTINGS

router = APIRouter()


@router.get("/webhook", response_class=PlainTextResponse)
async def verify_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == SETTINGS.whatsapp_verify_token:
        if hub_challenge is not None:
            return hub_challenge
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def receive_webhook(
    request: Request,
    x_hub_signature_256: str | None = Header(default=None),
):
    body = await request.body()
    if not SETTINGS.whatsapp_app_secret:
        raise HTTPException(status_code=503, detail="Webhook signature verification is not configured")
    if not verify_signature(body, x_hub_signature_256):
        raise HTTPException(status_code=403, detail="Invalid signature")
    return {"status": "received"}


app = FastAPI(title="Company Research WhatsApp Webhook")
app.include_router(router)
