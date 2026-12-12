"""PostgreSQL database models and research repository."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from typing import Any

from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    Text,
    create_engine,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from backend.config import PROJECT_ROOT, SETTINGS


class Base(DeclarativeBase):
    pass


class ResearchRecord(Base):
    __tablename__ = "research_records"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    owner_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True, index=True
    )
    company_name: Mapped[str] = mapped_column(String, index=True)
    payload: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


database_url = make_url(SETTINGS.database_url)
if (
    database_url.get_backend_name() == "sqlite"
    and database_url.database not in {None, ":memory:"}
    and not Path(database_url.database).is_absolute()
):
    database_url = database_url.set(
        database=str((PROJECT_ROOT / database_url.database).resolve())
    )
engine = create_engine(database_url, future=True)

Base.metadata.create_all(engine, tables=[User.__table__])
if "research_records" in inspect(engine).get_table_names():
    existing_columns = {
        column["name"] for column in inspect(engine).get_columns("research_records")
    }
    if "owner_id" not in existing_columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE research_records "
                    "ADD COLUMN owner_id VARCHAR(36) REFERENCES users(id)"
                )
            )
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class ResearchRepository:
    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    def _db(self) -> Session:
        return self._session or SessionLocal()

    def save(self, record: Any, owner_id: str | None = None) -> str:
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
                owner_id=owner_id,
                company_name=payload["company_name"],
                payload=json.dumps(payload, ensure_ascii=False),
                created_at=datetime.fromisoformat(payload["created_at"].replace("Z", "+00:00"))
                if isinstance(payload.get("created_at"), str)
                else datetime.now(timezone.utc),
            )
            db.merge(row)
            db.commit()
            return payload["id"]
        finally:
            if own_session:
                db.close()

    def get(self, record_id: str, owner_id: str | None = None) -> dict | None:
        db = self._db()
        try:
            statement = select(ResearchRecord).where(ResearchRecord.id == record_id)
            if owner_id is not None:
                statement = statement.where(ResearchRecord.owner_id == owner_id)
            row = db.scalar(statement)
            return json.loads(row.payload) if row else None
        finally:
            if self._session is None:
                db.close()

    def list(self, limit: int = 100, owner_id: str | None = None) -> list[dict]:
        db = self._db()
        try:
            statement = select(ResearchRecord)
            if owner_id is not None:
                statement = statement.where(ResearchRecord.owner_id == owner_id)
            rows = db.scalars(
                statement.order_by(ResearchRecord.created_at.desc()).limit(limit)
            ).all()
            return [json.loads(row.payload) for row in rows]
        finally:
            if self._session is None:
                db.close()

    def search(
        self, query: str = "", limit: int = 100, owner_id: str | None = None
    ) -> list[dict]:
        db = self._db()
        try:
            statement = select(ResearchRecord)
            if owner_id is not None:
                statement = statement.where(ResearchRecord.owner_id == owner_id)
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

    def delete(self, record_id: str, owner_id: str | None = None) -> bool:
        db = self._db()
        try:
            statement = select(ResearchRecord).where(ResearchRecord.id == record_id)
            if owner_id is not None:
                statement = statement.where(ResearchRecord.owner_id == owner_id)
            row = db.scalar(statement)
            if not row:
                return False
            db.delete(row)
            db.commit()
            return True
        finally:
            if self._session is None:
                db.close()

    def stats(self, owner_id: str | None = None) -> dict[str, int]:
        db = self._db()
        try:
            statement = select(func.count()).select_from(ResearchRecord)
            unique_statement = select(
                func.count(func.distinct(ResearchRecord.company_name))
            ).select_from(ResearchRecord)
            if owner_id is not None:
                statement = statement.where(ResearchRecord.owner_id == owner_id)
                unique_statement = unique_statement.where(
                    ResearchRecord.owner_id == owner_id
                )
            count = db.scalar(statement) or 0
            unique = db.scalar(unique_statement) or 0
            return {"total": int(count), "unique_companies": int(unique)}
        finally:
            if self._session is None:
                db.close()
