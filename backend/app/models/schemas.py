"""Core Pydantic models for research claims and reports."""

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl


ClaimConfidence = Literal["Verified", "Inferred", "Not found"]
CustomerType = Literal["B2B", "B2C", "Both", "Unknown"]


class Claim(BaseModel):
    """A fact supported by evidence and an optional source URL."""

    field: str
    value: str
    source_url: str | None = None
    evidence: str = ""
    confidence: ClaimConfidence = "Not found"


class CompanyResearch(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    company_name: str
    summary: Claim
    industry: Claim
    headquarters: Claim
    founded: Claim
    website: Claim
    customer_type: CustomerType = "Unknown"
    competitors: list[Claim] = Field(default_factory=list)
    decision_makers: list[Claim] = Field(default_factory=list)
    meeting_questions: list[str] = Field(default_factory=list)
    objections: list[str] = Field(default_factory=list)
    objection_responses: list[str] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def as_dict(self) -> dict:
        return self.model_dump(mode="json")
