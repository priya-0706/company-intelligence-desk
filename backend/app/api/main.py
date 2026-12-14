"""HTTP API used by the React frontend."""

from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.app.agents.batch_agent import BatchResearchAgent
from backend.app.agents.research_agent import ResearchOrchestrator
from backend.app.api.auth import get_current_user, router as auth_router
from backend.app.api.whatsapp_webhook import router as whatsapp_router
from backend.app.db.database import ResearchRepository, User
from backend.app.exports.report_exports import to_csv, to_json, to_pdf
from backend.app.services.whatsapp import WhatsAppSender
from backend.config import PROJECT_ROOT, SETTINGS

app = FastAPI(title="Company Intelligence API", version="1.0.0")
allowed_origins = [
    origin.strip()
    for origin in SETTINGS.cors_allowed_origins.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(whatsapp_router)
app.include_router(auth_router)

repository = ResearchRepository()
researcher = ResearchOrchestrator()
batch_researcher = BatchResearchAgent()


class ResearchRequest(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)


class BatchRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=100_000)


class WhatsAppRequest(BaseModel):
    recipient: str = Field(min_length=3, max_length=30)
    message: str = Field(min_length=1, max_length=4096)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/dashboard")
def dashboard(current_user: User = Depends(get_current_user)) -> dict:
    return {
        "stats": repository.stats(owner_id=current_user.id),
        "recent": repository.list(limit=8, owner_id=current_user.id),
    }


@app.post("/api/research")
def research_company(
    request: ResearchRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    company_name = request.company_name.strip()
    if not company_name:
        raise HTTPException(status_code=422, detail="Company name is required")
    report = researcher.research(company_name)
    repository.save(report, owner_id=current_user.id)
    return report.as_dict()


@app.post("/api/batch")
def research_batch(
    request: BatchRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    try:
        successful, failed = batch_researcher.run(request.csv_text, researcher)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    for report in successful:
        repository.save(report, owner_id=current_user.id)
    return {"successful": successful, "failed": failed}


@app.get("/api/history")
def history(
    query: str = "",
    limit: int = 100,
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    return repository.search(
        query=query,
        limit=min(max(limit, 1), 100),
        owner_id=current_user.id,
    )


@app.delete("/api/history/{record_id}")
def delete_history(
    record_id: str,
    current_user: User = Depends(get_current_user),
) -> dict:
    if not repository.delete(record_id, owner_id=current_user.id):
        raise HTTPException(status_code=404, detail="Research report not found")
    return {"deleted": True}


@app.get("/api/research/{record_id}/export")
def export_report(
    record_id: str,
    format: Literal["json", "csv", "pdf"] = "json",
    current_user: User = Depends(get_current_user),
) -> Response:
    report = repository.get(record_id, owner_id=current_user.id)
    if report is None:
        raise HTTPException(status_code=404, detail="Research report not found")

    exporters = {
        "json": ("application/json", to_json),
        "csv": ("text/csv; charset=utf-8", to_csv),
        "pdf": ("application/pdf", to_pdf),
    }
    media_type, exporter = exporters[format]
    safe_name = "".join(
        char if char.isalnum() or char in "-_" else "_"
        for char in report.get("company_name", "company")
    )
    return Response(
        content=exporter(report),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.{format}"'},
    )


@app.get("/api/config", dependencies=[Depends(get_current_user)])
def frontend_config() -> dict:
    return {
        "whatsapp_configured": bool(
            SETTINGS.whatsapp_access_token and SETTINGS.whatsapp_phone_number_id
        )
    }


@app.post("/api/whatsapp/send", dependencies=[Depends(get_current_user)])
def send_whatsapp(request: WhatsAppRequest) -> dict:
    return WhatsAppSender().send(request.recipient, request.message)


frontend_dist = PROJECT_ROOT / "frontend" / "dist"
if frontend_dist.is_dir():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
