"""SQLite database models and repository."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Integer, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from config import SETTINGS


class Base(DeclarativeBase):
    pass


class ResearchRecord(Base):
    __tablename__ = "research_records"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    company_name: Mapped[str] = mapped_column(String, index=True)
    payload: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


engine = create_engine(SETTINGS.database_url, future=True)
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class ResearchRepository:
    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    def _db(self) -> Session:
        return self._session or SessionLocal()

    def save(self, record: Any) -> str:
        db = self._db()
        own_session = self._session is None
        try:
            payload = (
                record.model_dump(mode="json")
                if hasattr(record, "model_dump")
                else dict(record)
            )
            row = ResearchRecord(
                id=payload["id"],
                company_name=payload["company_name"],
                payload=json.dumps(payload, ensure_ascii=False),
                created_at=datetime.fromisoformat(payload["created_at"].replace("Z", "+00:00"))
                if isinstance(payload.get("created_at"), str)
                else datetime.utcnow(),
            )
            db.merge(row)
            db.commit()
            return record.id
        finally:
            if own_session:
                db.close()

    def get(self, record_id: str) -> dict | None:
        db = self._db()
        try:
            row = db.get(ResearchRecord, record_id)
            return json.loads(row.payload) if row else None
        finally:
            if self._session is None:
                db.close()

    def list(self, limit: int = 100) -> list[dict]:
        db = self._db()
        try:
            rows = db.scalars(
                select(ResearchRecord).order_by(ResearchRecord.created_at.desc()).limit(limit)
            ).all()
            return [json.loads(row.payload) for row in rows]
        finally:
            if self._session is None:
                db.close()

    def search(self, query: str = "", limit: int = 100) -> list[dict]:
        db = self._db()
        try:
            statement = select(ResearchRecord)
            if query.strip():
                statement = statement.where(
                    ResearchRecord.company_name.ilike(f"%{query.strip()}%")
                )
            rows = db.scalars(
                statement.order_by(ResearchRecord.created_at.desc()).limit(limit)
            ).all()
            return [json.loads(row.payload) for row in rows]
        finally:
            if self._session is None:
                db.close()

    def delete(self, record_id: str) -> bool:
        db = self._db()
        try:
            row = db.get(ResearchRecord, record_id)
            if not row:
                return False
            db.delete(row)
            db.commit()
            return True
        finally:
            if self._session is None:
                db.close()

    def stats(self) -> dict[str, int]:
        db = self._db()
        try:
            count = db.scalar(select(func.count()).select_from(ResearchRecord)) or 0
            unique = db.scalar(
                select(func.count(func.distinct(ResearchRecord.company_name)))
            ) or 0
            return {"total": int(count), "unique_companies": int(unique)}
        finally:
            if self._session is None:
                db.close()
